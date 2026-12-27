from itertools import product
import json, math as m, numpy as np, pandas as pd
from numba import njit
from f5_config import HERE, WORK, F5_PARAMS, rail_coords
from f5_flight import *

# Rigorous F5 Co-Pin Launch Dynamics & Multi-Body Release Verification
# Addresses:
#   (3) Strictly non-negative unilateral N_f >= 0 vs unverified upper-wall constrained branch;
#       explicit acceleration-phase vs free-flight IC validity boundary.
#   (4) Full multi-body relative motion across ALL 6 bodies (pin shaft/top, hook slot wall, HookBase,
#       fuselage belly/boom, rear rollers/wing, sled/rail); explicit distinction between pin center,
#       pin top edge, and hook contact point; hypothetical flip model WITH vs WITHOUT rebound (never
#       reported as real pass rate); separate continuous slot-exit check from end-of-delay check;
#       explicit physical gauge/measurement specification where real school hook geometry is absent.

G_rad = F5_PARAMS['rail_gamma_deg'] * rad
XH = F5_PARAMS['hook_x_mm']          # -182.0 mm
ZH = F5_PARAMS['hook_z_mm']          # -32.0 mm (assumed hook load point)
Z_HBASE_BOT = F5_PARAMS['hook_base_bounds_mm'][2]  # -28.0 mm
X_HBASE_AFT = F5_PARAMS['hook_base_bounds_mm'][3]  # -164.0 mm (= XH + 18)
XR = F5_PARAMS['rear_x_mm']          # 126.0 mm
YR = F5_PARAMS['rear_y_mm']          # 160.0 mm
SHOE_Z_AFT = F5_PARAMS['shoe_z_aft_mm']
ALPHA0 = F5_PARAMS['alpha0_deg']

@njit(cache=False)
def screen_copin_f5_full(P, Z, br, delay, skew, drop, reb, B, pin_top_offset_mm, sled_below_pin_mm):
    """
    pin_top_offset_mm:
      0.0 -> Datum A (contact point ZH=-32 is PIN TOP EDGE; pin center = ZH - R_pin)
      R   -> Datum B (contact point ZH=-32 is PIN CENTER; pin TOP EDGE is R mm HIGHER at ZH + R!)
    sled_below_pin_mm:
      Assumed carriage/sled upper deck distance below ZH along rail-down (e.g. 12.0 mm)
    """
    v = P[11]
    ang = -P[15] * rad
    sg = m.sin(G_rad); cg = m.cos(G_rad)
    y = np.zeros(12)
    y[3] = v * cg; y[5] = -v * sg; y[7] = G_rad - ang
    y[9] = Z[5]; y[10] = P[16] * rad; y[11] = Z[6]
    R = rot(y)
    down = np.array([sg, 0.0, cg])
    fwd = np.array([cg, 0.0, -sg])
    sole = SHOE_Z_AFT + 2.0 * m.tan(ang)

    # Contact reference points in aircraft CAD coords
    bases = np.array([[XH, 0.0, ZH], [XR, YR, sole], [XR, -YR, sole]])
    C = np.array([P[1], 0.0, P[2]])
    flip = np.array([-1.0, 1.0, -1.0])
    loc = (bases - C) * flip @ R.T
    loc[1] += 8.0 * down  # phi16 rear roller center 8 mm below sole
    loc[2] += 8.0 * down
    # Pin top edge position at t=0 (shifted upward by pin_top_offset_mm along rail-up = -down)
    loc_pin_top = loc[0] - pin_top_offset_mm * down
    # Sled upper deck reference at t=0 (shifted downward by sled_below_pin_mm along rail-down)
    loc_sled_top = loc[0] + sled_below_pin_mm * down

    # Outputs (24 metrics):
    #  0: rearFixed (mm, rear roller vs Shoe)
    #  1: rearDrop (mm, rear roller vs Shoe with drop)
    #  2: pinLag@delay (mm)
    #  3: pinDrop@delay (mm, downward drop of ZH contact point at t=delay)
    #  4: pinReboundMin (mm, min drop during t >= delay)
    #  5: pinAtSlack (mm, downward drop when axial lag FIRST reaches 0.5 mm)
    #  6: pinBellyFixed (mm, pin TOP vs belly x > -164, no drop)
    #  7: pinBellyDrop (mm, pin TOP vs belly x > -164, drop+rebound)
    #  8: pinBellyFlipNoReb (mm, HYPOTHETICAL 17.5deg/42mm flip NO rebound)
    #  9: trackLower (mm, infinite rail)
    # 10: finiteLower (mm, finite 1.2m rail convex hull)
    # 11: pinDrop50ms (mm)
    # 12: firstConflictT_ms (999 if none under drop+rebound model)
    # 13: firstConflictCode (0=none, 1=rearDrop, 2=pinBellyDrop, 3=finiteRail, 4=hookBaseHit, 5=sledHit)
    # 14: minRearT_ms
    # 15: pinLag160 (mm)
    # --- NEW RIGOROUS MULTI-BODY METRICS ---
    # 16: pinHookBaseDrop (mm, min Z_HBASE_BOT - Z_pin_top while pin traverses hook slot x in [XH, XH+18] under drop+rebound)
    # 17: pinHookBaseFixed (mm, same without drop)
    # 18: pinBellyFlipWithReb (mm, HYPOTHETICAL 17.5deg/42mm flip WITH rebound return!)
    # 19: slotExitContinuousMinZ (mm, min clearance below HookBase while lag in [0.5, 18.0] mm, drop+rebound)
    # 20: rearWingAftDrop (mm, min clearance of rear roller top vs actual wing lower surface aft of shoe x in [128, 155])
    # 21: sledBellyMin (mm, min clearance of sled top deck vs HookREF (-35) / belly (-26) / boom over 0..180 ms)
    # 22: pinMaxZ_in_slot (mm, highest CAD Z reached by pin TOP while x in [XH, XH+18])
    # 23: timeSlack_ms (ms when lag first >= 0.5 mm)
    gaps = np.full(24, 999.0)
    gaps[13] = 0.0
    gaps[22] = -999.0
    tstep = 0.0005
    nsteps = 360  # 180 ms
    pin_lag_delay_done = False
    pin_slack_done = False
    pin_50_done = False
    min_rear = 999.0
    min_rear_t = 0.0

    for i in range(1, nsteps + 1):
        t = i * tstep
        d0 = deriv_f5(y, P, Z)[0]
        y = y + tstep * deriv_f5(y + 0.5 * tstep * d0, P, Z)[0]
        rr = rot(y)
        t_stop = 2.0 * br / v
        b_t = min(t_stop, t)
        car = 1000.0 * (v * b_t - v * v * b_t * b_t / (4.0 * br))
        shift = fwd * car - 1000.0 * y[:3]

        # Finite 1.2 m rail convex-hull check every 2 ms
        if i % 4 == 0:
            proj = rr.T @ down
            h_rail = (P[13] - 1.05 + 0.34 * sg) * cg * 1000.0 - 1000.0 * (y[0] * down[0] + y[1] * down[1] + y[2] * down[2])
            along = rr.T @ fwd
            behind = 340.0 - (P[13] - 1.05 + 0.34 * sg) * sg * 1000.0 - 1000.0 * (y[0] * fwd[0] + y[1] * fwd[1] + y[2] * fwd[2])
            u0 = u1 = u2 = u3 = u4 = 9999.0
            for k in range(len(B)):
                bx = B[k, 0] * 1000.0 + C[0]; by = B[k, 1] * 1000.0; bz = B[k, 2] * 1000.0 + C[2]
                g0 = h_rail - proj[0] * bx - proj[1] * by - proj[2] * bz
                sk = behind - along[0] * bx - along[1] * by - along[2] * bz
                u0 = min(u0, g0)
                u1 = min(u1, g0 - 0.10 * sk)
                u2 = min(u2, g0 - 0.15 * sk)
                u3 = min(u3, g0 - 0.20 * sk)
                u4 = min(u4, g0 - 0.30 * sk)
            flb = max(u0, max(u1, max(u2, max(u3, u4))))
            gaps[9] = min(gaps[9], u0)
            gaps[10] = min(gaps[10], flb)
            if flb < -0.05 and gaps[12] == 999.0:
                gaps[12] = t * 1000.0; gaps[13] = 3.0

        # Pin drop + rebound kinematics
        frac_d = min(1.0, t / delay)
        ds_drop = 1000.0 * drop * frac_d
        ds_reb = 0.0
        if t > delay:
            ds_reb = 1000.0 * reb * min(1.0, (t - delay) / 0.030)
        ds_net = max(0.0, ds_drop - ds_reb)

        # HYPOTHETICAL 17.5 deg / 42 mm pivot-flip (UNVERIFIED!): test BOTH without rebound and WITH rebound!
        phi_max = 17.5 * rad
        phi_noreb = phi_max * frac_d
        flip_noreb = down * (42.0 * m.sin(phi_noreb)) - fwd * (42.0 * (1.0 - m.cos(phi_noreb)))
        # With rebound: arm bounces back proportionally by reb/drop (clamped >= 0)
        phi_reb = max(0.0, phi_noreb - (phi_max * (reb / max(drop, 1e-4))) * (min(1.0, (t - delay) / 0.030) if t > delay else 0.0))
        flip_wreb = down * (42.0 * m.sin(phi_reb)) - fwd * (42.0 * (1.0 - m.cos(phi_reb)))

        # Track contact point (ZH) for lag & drop timing
        pos_c = loc[0] + shift + ds_net * down
        xc, uc, zc = (pos_c @ rr) * flip + C
        lag = xc - XH
        drp = ZH - zc
        if not pin_slack_done and lag >= 0.5:
            gaps[5] = drp; gaps[23] = t * 1000.0; pin_slack_done = True
        if not pin_lag_delay_done and t >= delay:
            gaps[2] = lag; gaps[3] = drp; pin_lag_delay_done = True
        if t >= delay:
            gaps[4] = min(gaps[4], drp)
        if not pin_50_done and t >= 0.050:
            gaps[11] = drp; pin_50_done = True
        if i == nsteps:
            gaps[15] = lag

        # Track PIN TOP EDGE across ALL 4 motion modes & ALL axial zones (slot/HookBase AND belly/boom!)
        for mode_p in range(4):  # 0=fixed, 1=drop+reb, 2=hyp_flip_no_reb, 3=hyp_flip_with_reb
            if mode_p == 0:
                pt_w = loc_pin_top + shift
            elif mode_p == 1:
                pt_w = loc_pin_top + shift + ds_net * down
            elif mode_p == 2:
                pt_w = loc_pin_top + shift + flip_noreb
            else:
                pt_w = loc_pin_top + shift + flip_wreb
            xt, ut, zt = (pt_w @ rr) * flip + C

            # Zone 1: Hook slot / HookBase underside (X in [XH, X_HBASE_AFT = -164], Z_bottom = -28.0)
            if xt >= XH - 0.5 and xt <= X_HBASE_AFT and abs(ut) < 20.0:
                hb_clr = Z_HBASE_BOT - zt  # >0 means pin top is below HookBase bottom (-28 mm)
                if mode_p == 0:
                    gaps[17] = min(gaps[17], hb_clr)
                elif mode_p == 1:
                    gaps[16] = min(gaps[16], hb_clr)
                    gaps[22] = max(gaps[22], zt)
                    if lag >= 0.5:
                        gaps[19] = min(gaps[19], hb_clr)
                    if hb_clr < -0.05 and gaps[12] == 999.0:
                        gaps[12] = t * 1000.0; gaps[13] = 4.0

            # Zone 2: Fuselage belly & tapered boom aft of HookBase (X in (-164, 355))
            if xt > X_HBASE_AFT and xt < 355.0 and abs(ut) < 20.0:
                fl = -26.0 if xt <= 200.0 else -26.0 + 17.0 * (xt - 200.0) / 154.75
                clr = fl - zt
                if mode_p == 0:
                    gaps[6] = min(gaps[6], clr)
                elif mode_p == 1:
                    gaps[7] = min(gaps[7], clr)
                    if clr < -0.05 and gaps[12] == 999.0:
                        gaps[12] = t * 1000.0; gaps[13] = 2.0
                elif mode_p == 2:
                    gaps[8] = min(gaps[8], clr)
                else:
                    gaps[18] = min(gaps[18], clr)

        # Sled / carriage upper deck clearance vs HookREF (-35 for X in [-199,-165]) & Belly (-26) & Boom
        xs, us, zs = ((loc_sled_top + shift) @ rr) * flip + C
        if xs >= -205.0 and xs < 355.0 and abs(us) < 25.0:
            if xs <= -165.0 and xs >= -199.0:
                z_air = -35.0  # HookREF bottom
            elif xs <= 200.0:
                z_air = -26.0  # Belly bottom
            else:
                z_air = -26.0 + 17.0 * (xs - 200.0) / 154.75
            s_clr = z_air - zs
            gaps[21] = min(gaps[21], s_clr)
            if s_clr < -0.05 and gaps[12] == 999.0:
                gaps[12] = t * 1000.0; gaps[13] = 5.0

        # Rear rollers (j=1, 2) against Shoe sole (X=110..128) AND wing lower surface aft of Shoe (X=128..155)
        for j in (1, 2):
            for trial in (0, 1):
                ds_r = 0.0 if trial == 0 else 1000.0 * drop * min(1.0, t / (delay + skew * (j == 2)))
                x, u, z = ((loc[j] + shift + ds_r * down) @ rr) * flip + C
                dx = x - XR; dz = z - sole
                d_along = dx * m.cos(ang) - dz * m.sin(ang)
                n_perp = -dx * m.sin(ang) - dz * m.cos(ang)
                gap_r = m.hypot(max(0.0, max(d_along - 2.0 / m.cos(ang), -16.0 / m.cos(ang) - d_along)), n_perp) - 8.0
                if abs(abs(u) - YR) < 16.0:
                    gaps[trial] = min(gaps[trial], gap_r)
                    if trial == 1 and gap_r < min_rear:
                        min_rear = gap_r; min_rear_t = t * 1000.0
                    if trial == 1 and gap_r < -0.05 and gaps[12] == 999.0:
                        gaps[12] = t * 1000.0; gaps[13] = 1.0
                    # Check rear roller top edge (z + 8*cos(ang)) vs wing lower surface aft of shoe (X in 128..155)
                    if trial == 1 and x > 128.0 and x < 155.0:
                        # Local wing lower surface at Y=160, X=128..155: ~ 3.2 - (x-128)*tan(2 deg)
                        z_wing_lo = 3.23 - (x - 128.0) * 0.035
                        gaps[20] = min(gaps[20], z_wing_lo - (z + 8.0))
    gaps[14] = min_rear_t
    return gaps

P = config_f5()
M = P[0] * 0.001
XCG, ZCG, Iyy = P[1], P[2], P[3]
z0 = normal_f5()
B, _ = shapes_f5()

# ---------------------------------------------------------------------------
# 1. Co-Pin Launch Dynamics: Strict Unilateral (N_f >= 0) vs Slot-Constrained
# ---------------------------------------------------------------------------
sf, hf = rail_coords(XH, ZH, XCG, ZCG, ALPHA0)
sr, hr = rail_coords(XR, F5_PARAMS['rear_z_mm'], XCG, ZCG, ALPHA0)
ds = sr - sf
dh = hr - hf
dh_vert = dh / m.cos(G_rad)
ds_pil = ds + dh * m.tan(G_rad)

r_rows = []
for mu in [0.0, 0.10, 0.20]:
    for v, acc in product([0.0, 1.0, 2.0, 3.0, 3.5, 4.0, 4.5], [0.0, 5.0, 8.0, 10.0, 12.0, 15.0]):
        qS = 0.6 * 0.10757 * v * v
        L, D, K, *_ = aero_f5(P, max(v, 1.0), ALPHA0, 0.0, True)
        Dtot = D + F5_PARAMS['add_CD']
        N = M * g * m.cos(G_rad) - qS * L
        F_base = M * (acc + g * m.sin(G_rad)) + qS * Dtot
        M_aero = qS * 155.0 * K  # N*mm
        denom = ds + mu * (hf + hr)
        # Nominal 2-point equilibrium (allows signed nf ONLY to test feasibility!)
        nr_2pt = (M_aero - hf * F_base - sf * N) / denom
        nf_2pt = N - nr_2pt
        F_crit = (M_aero - (sr + mu * (hf + hr)) * N) / hf
        a_max = (F_crit - qS * Dtot) / M - g * m.sin(G_rad)

        # STRICT UNILATERAL BRANCH (A): N_f >= 0 clamped! No negative normal force allowed!
        if nf_2pt >= 0.0:
            nf_unilat = nf_2pt
            nr_unilat = nr_2pt
            F_drive = F_base + mu * max(0.0, nr_unilat)
            sep = 0
            alpha_sep = 0.0
            dq_40ms = 0.0
            dtheta_40ms_deg = 0.0
            ic_valid = 'VALID_PLANTED'
            f_upper_wall_req = 0.0
            upper_wall_drag = 0.0
        else:
            # Unilateral branch separates! Front reaction is ZERO, rear takes N, aircraft pitches nose-up!
            nf_unilat = 0.0
            nr_unilat = N
            F_drive = F_base + mu * max(0.0, nr_unilat)
            sep = 1
            net_mom_Nmm = M_aero - hf * F_drive - hr * mu * N - sr * N
            alpha_sep = (net_mom_Nmm * 1e-3) / Iyy  # rad/s^2 nose-up
            dq_40ms = alpha_sep * 0.040
            dtheta_40ms_deg = (0.5 * alpha_sep * 0.040**2) / rad
            ic_valid = 'INVALID_PREMATURE_LIFTOFF'
            # Alternative UNVERIFIED constrained branch (B): requires downward upper-wall force |nf_2pt|
            f_upper_wall_req = -nf_2pt
            upper_wall_drag = mu * f_upper_wall_req

        r_rows.append([
            mu, v, acc, F_drive, N, M_aero - hf * F_drive,
            nf_2pt, nf_unilat, nr_unilat, sep, a_max,
            alpha_sep, dq_40ms, dtheta_40ms_deg, f_upper_wall_req, upper_wall_drag, ic_valid
        ])

rdf = pd.DataFrame(r_rows, columns=[
    'mu', 'v', 'a', 'drive', 'N', 'torqueNmm',
    'front_signed_2pt', 'front_unilat', 'rear_unilat', 'separation', 'aMax',
    'pitchAccelIfSep_rads2', 'dq_40ms_rads', 'dtheta_40ms_deg',
    'upperWallForceIfConstrained_N', 'upperWallDrag_N', 'departureIC_status'
])
rdf.to_csv(HERE / 'reaction_f5.csv', index=False)

print("=== F5 CO-PIN LAUNCH REGIMES (mu=0, strict unilateral N_f >= 0) ===")
sub_r = rdf[(rdf.mu == 0.0) & (rdf.v.isin([0.0, 2.0, 3.5, 4.0, 4.5])) & (rdf.a.isin([0.0, 5.0, 10.0, 12.0, 15.0]))]
print(sub_r[['v', 'a', 'front_unilat', 'rear_unilat', 'aMax', 'separation', 'pitchAccelIfSep_rads2', 'dq_40ms_rads', 'upperWallForceIfConstrained_N', 'departureIC_status']].round(4).to_string(index=False))
print("\naMax0 (v=0) vs friction mu:")
for mu_v in [0.0, 0.10, 0.20]:
    am0 = rdf[(rdf.mu == mu_v) & (rdf.v == 0.0) & (rdf.a == 0.0)]['aMax'].iloc[0]
    print(f"  mu={mu_v:.2f} -> aMax0 = {am0:.5f} m/s^2 (max static pull F = {M*(am0 + g*m.sin(G_rad)):.4f} N)")

# 2. Impulse pitch-rate sensitivity (unchanged physics, preserved)
imp_rows = []
for desc, js, jn in [
    ('Forward launch pull +0.01 N*s (-s)', -0.01, 0.0),
    ('Aft braking snag +0.01 N*s (+s)', +0.01, 0.0),
    ('Upward normal kick +0.01 N*s (+h)', 0.0, +0.01),
    ('Downward normal tug +0.01 N*s (-h)', 0.0, -0.01),
    ('Small upward kick +0.002 N*s (+h)', 0.0, +0.002),
]:
    dq = (hf * 1e-3 * js - sf * 1e-3 * jn) / Iyy
    imp_rows.append([desc, js, jn, sf, hf, dq, dq / rad])
imp_df = pd.DataFrame(imp_rows, columns='case Js_Ns Jn_Ns s_hook_mm h_hook_mm dq_rads dq_dps'.split())
imp_df.to_csv(HERE / 'impulse_f5.csv', index=False)

# ---------------------------------------------------------------------------
# 3. Multi-Body 3,000-Sample Co-Pin Release Verification (Datum A vs Datum B!)
# ---------------------------------------------------------------------------
s_df = pd.read_csv(HERE / 'samples.csv')
u = np.load(HERE / 'F5_inputs.npz')
Q_arr, Z_arr = u['Q'], u['Z']

cols_c = [
    'rearFixed', 'rearDrop', 'pinLag', 'pinDrop', 'pinRebound', 'pinAtSlack',
    'pinBellyFixed', 'pinBellyDrop', 'pinBellyFlipNoReb', 'trackLower', 'finiteLower',
    'pinDrop50ms', 'firstConflictT', 'firstConflictCode', 'minRearT', 'pinLag160',
    'pinHookBaseDrop', 'pinHookBaseFixed', 'pinBellyFlipWithReb', 'slotExitContMinZ',
    'rearWingAftDrop', 'sledBellyMin', 'pinMaxZ_in_slot', 'timeSlack_ms'
]

# Run Primary Datum A (ZH=-32 is pin top edge, sled deck 12 mm below ZH) across all 3,000 samples
vals_A = [screen_copin_f5_full(p, z, b, d, sk, dr, rb, B, 0.0, 12.0)
          for p, z, b, d, sk, dr, rb in zip(Q_arr, Z_arr, s_df['brake'], s_df['delay'], s_df['skew'], s_df['drop'], s_df['rebound'])]
cdf = pd.DataFrame(vals_A, columns=cols_c)

# ALSO run Datum B (ZH=-32 is pin CENTERLINE -> pin TOP EDGE is +R mm higher!) for phi=4, 6, 8 mm pins!
datum_summary = []
for lbl, r_off in [('DatumA_TopAt_m32 (R_off=0)', 0.0), ('DatumB_CenterAt_m32_phi4 (R=+2)', 2.0),
                   ('DatumB_CenterAt_m32_phi6 (R=+3)', 3.0), ('DatumB_CenterAt_m32_phi8 (R=+4)', 4.0)]:
    vv = vals_A if r_off == 0.0 else [
        screen_copin_f5_full(p, z, b, d, sk, dr, rb, B, r_off, 12.0)
        for p, z, b, d, sk, dr, rb in zip(Q_arr, Z_arr, s_df['brake'], s_df['delay'], s_df['skew'], s_df['drop'], s_df['rebound'])
    ]
    df_tmp = pd.DataFrame(vv, columns=cols_c)
    datum_summary.append({
        'pin_datum': lbl,
        'pin_top_Z0_mm': ZH + r_off,
        'init_gap_to_HookBase_mm': Z_HBASE_BOT - (ZH + r_off),
        'hookBaseHit_drop_cnt': int((df_tmp['pinHookBaseDrop'] < -0.05).sum()),
        'slotExitContHit_cnt': int((df_tmp['slotExitContMinZ'] < -0.05).sum()),
        'bellyDropHit_cnt': int((df_tmp['pinBellyDrop'] < -0.05).sum()),
        'bellyDropHit_pct': round(100.0 * (df_tmp['pinBellyDrop'] < -0.05).mean(), 2),
        'hypFlipNoRebHit_cnt': int((df_tmp['pinBellyFlipNoReb'] < -0.05).sum()),
        'hypFlipWithRebHit_cnt': int((df_tmp['pinBellyFlipWithReb'] < -0.05).sum()),
        'hypFlipWithRebHit_pct': round(100.0 * (df_tmp['pinBellyFlipWithReb'] < -0.05).mean(), 2),
        'rearDropHit_cnt': int((df_tmp['rearDrop'] < -0.05).sum()),
        'rearWingAftHit_cnt': int((df_tmp['rearWingAftDrop'] < -0.05).sum()),
        'sledBellyHit_cnt': int((df_tmp['sledBellyMin'] < -0.05).sum()),
        'finiteRailHit_cnt': int((df_tmp['finiteLower'] < 0.0).sum()),
    })

datum_df = pd.DataFrame(datum_summary)
datum_df.to_csv(HERE / 'pin_datum_sensitivity_f5.csv', index=False)

# Strictly separate end-of-delay check vs continuous slot-exit check from first 0.5 mm slack!
cdf['rearDropRisk'] = cdf['rearDrop'] < -0.05
cdf['hookBaseDropRisk'] = cdf['pinHookBaseDrop'] < -0.05
cdf['slotExitContRisk'] = cdf['slotExitContMinZ'] < -0.05
cdf['pinBellyDropRisk'] = cdf['pinBellyDrop'] < -0.05
cdf['hypFlipNoRebRisk'] = cdf['pinBellyFlipNoReb'] < -0.05
cdf['hypFlipWithRebRisk'] = cdf['pinBellyFlipWithReb'] < -0.05
cdf['sledBellyRisk'] = cdf['sledBellyMin'] < -0.05
cdf['finiteRailRisk'] = cdf['finiteLower'] < 0.0
# Separated slot checks:
cdf['pin12SlotEndDelayRisk'] = (cdf['pinDrop'] < 12.0) & (cdf['pinLag'] < 21.0)  # end-of-delay only
cdf['pin12SlotSlackExitRisk'] = cdf['pinAtSlack'] < 12.0                        # continuous exit at first 0.5 mm slack
cdf['rearOpenGapRisk'] = cdf['rearDropRisk'] | cdf['hookBaseDropRisk'] | cdf['pinBellyDropRisk'] | cdf['sledBellyRisk'] | cdf['finiteRailRisk']
cdf['sample'] = np.arange(len(cdf))
cdf.to_csv(HERE / 'F5_clearance.csv', index=False)

# Merge with F5_MC.csv -> F5_all.csv (preserving original F5_MC flight results untouched!)
mc_df = pd.read_csv(HERE / 'F5_MC.csv')
all_df = mc_df.merge(cdf, on='sample')
all_df.to_csv(HERE / 'F5_all.csv', index=False)

print("\n=== MULTI-BODY PIN DATUM SENSITIVITY (3,000 SAMPLES, 0..180 ms) ===")
print(datum_df.to_string(index=False))

print("\n=== SEPARATED SLOT-EXIT CHECKS (Datum A, 3,000 samples) ===")
print(f"  Continuous exit at first 0.5 mm slack (closed 12mm downward U-slot): {int(cdf.pin12SlotSlackExitRisk.sum())} / 3000 FAIL (max pinAtSlack = {cdf.pinAtSlack.max():.2f} mm, med t_slack = {cdf.timeSlack_ms.median():.1f} ms)")
print(f"  End-of-delay check (pinDrop < 12 & pinLag < 21 at t=delay)         : {int(cdf.pin12SlotEndDelayRisk.sum())} / 3000 ({100*cdf.pin12SlotEndDelayRisk.mean():.2f}%)")
print(f"  Continuous aft-open HookBase clearance (x in [-182,-164], Datum A) : {int(cdf.slotExitContRisk.sum())} / 3000 FAIL (min={cdf.slotExitContMinZ.min():.2f} mm)")
print(f"  Rear roller vs wing lower surface aft of shoe (X=128..155)         : {int((cdf.rearWingAftDrop < -0.05).sum())} / 3000 FAIL (min={cdf.rearWingAftDrop.min():.2f} mm)")
print(f"  Sled deck (12 mm below ZH) vs HookREF/belly/boom                   : {int(cdf.sledBellyRisk.sum())} / 3000 FAIL (min={cdf.sledBellyMin.min():.2f} mm)")

# Write explicit Physical Hook & Pin Gauge Measurement Spec
gauge_rows = [
    ['G1', 'Co-pin shaft diameter (phi_pin)', 'Assumed 4..8 mm', 'mm', 'Determines pin top edge height Z_top = Z_center + phi/2; if Z_center=-32 and phi=8, pin top is flush with HookBase (-28 mm)!'],
    ['G2', 'Pin vertical datum (top edge vs centerline height above rail)', 'Assumed contact Z=-32', 'mm', 'Shifts EVERY belly & HookBase clearance 1:1 by pin radius R!'],
    ['G3', 'Real school hook opening direction & internal slot profile', 'Assumed aft-opening', 'sketch+mm', 'Closed 12mm downward U-slot fails 3000/3000 at first 0.5mm slack; hook MUST open aft cleanly.'],
    ['G4', 'Real hook overall height, base footprint & mass', 'Assumed 34x10x7mm, 1.0g', 'mm, g', 'Must fit P2 HookBase (36x16mm); actual hook mass updates Balance.html calibration.'],
    ['G5', 'Upper slot-wall constraint check (does hook pull DOWN on pin?)', 'Unverified', 'yes/no', 'If open below & above, a0 > 10.14 m/s^2 lifts nose off prematurely; if upper wall constrains, adds sliding drag & snag impulse.'],
    ['G6', 'Co-pin release kinematics: drop distance, delay, flip pivot & REBOUND', 'Unverified (12.5mm/35ms; 17.5deg/42mm is HYPOTHETICAL)', 'mm, ms, deg', 'Straight 12.5mm drop has 31.1%..76%+ belly-hit risk; flip WITH rebound also degrades clearance sharply!'],
    ['G7', 'Carriage/sled upper surface clearance below pin center', 'Assumed >= 12 mm', 'mm', 'Verify sled top clears HookREF (-35) and fuselage belly (-26) across full brake distance.'],
    ['G8', 'Static elastic pull force at actual draw length', 'Must yield a0 <= 10.1 m/s^2', 'N', 'F_pull_static <= 0.42 N at v=0 prevents premature nose lift-off off co-pin.'],
]
pd.DataFrame(gauge_rows, columns=['ID', 'Physical_Parameter', 'Current_F5_Assumption', 'Unit', 'Why_Critical_for_Release_Gate']).to_csv(HERE / 'hook_pin_gauge_spec.csv', index=False)
print("\nSaved reaction_f5.csv, pin_datum_sensitivity_f5.csv, F5_clearance.csv, F5_all.csv, hook_pin_gauge_spec.csv")
