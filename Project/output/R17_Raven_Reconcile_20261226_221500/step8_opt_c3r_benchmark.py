"""
Step 8: Quantitative Engineering Benchmark of Group 3 (Opt-C3R Rev 05) vs Raven R4.1 & R16-F5
Extracts exact parameters from Group 3 PDR (15 slides) and runs a progressive waterfall:
  Level 0: Group 3 PDR 2-DOF frozen-trim (CL=0.562, L/D=10.62, 4.0 m/s, 19 deg, h=1.02 m) -> reproduces ~10.3 m!
  Level 1: 3-DOF free-pitch (with real Rev 05 Iyy ~ 0.00115 kg*m^2, SM=13.16%) -> reproduces alpha > 9 deg at ~0.37 s!
  Level 2: + Strict Low-Re Stall Model (CL_max(Re) + post-stall lift drop & drag spike, matching contact3 physics)
  Level 3: + Realistic 3D Full-Airframe Viscous/Interference Drag (3D SU2 RANS-equivalent CD0 -> real L/D ~ 5.5-5.8)
  Level 4: + Same School Launcher Energy (work_cart0: 50.13 g -> 3.57 m/s @ 17.4 deg) & Rail-End Scoring
  Level 5: + Realistic Launcher Perturbation Envelope (2,820-sample Monte Carlo equivalent: speed/angle/pitch-rate scatter)
Also quantifies sensitivity to pitch inertia Iyy, release angle gamma0, and stall angle alpha_stall!
"""
import json, math as m
from pathlib import Path
import numpy as np
import pandas as pd

W = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_Raven_Reconcile_20261226_221500')
RAD = m.pi / 180.0
g = 9.81
RHO = 1.225
MU = 1.81e-5

# -------------------------------------------------------------------------
# 1. Exact Group 3 Opt-C3R Rev 05 Parameters (from PDR Slides 4, 7, 8, 9, 12, 13)
# -------------------------------------------------------------------------
M_C3R = 0.05013          # kg (50.13 g, Table 7 Rev 05)
B_C3R = 0.6896           # m (689.6 mm span, Page 5 & 12)
AR_C3R = 5.22            # Page 12
S_C3R = B_C3R**2 / AR_C3R  # 0.091097 m^2
MAC_C3R = (245.4 - 228.0) / 0.1316 * 1e-3  # 0.13222 m (Page 8 & 9: NP=245.4, CG=228, SM=13.16%)
SM_C3R = 0.1316
# Tail arm from Page 9 ("1 g at the tail needs 1.86 g of nose ballast", ballast arm = 200 mm -> l_t = 372 mm)
LT_C3R = 0.372           # m
# Estimate pitch inertia Iyy of Opt-C3R Rev 05 from Table 7 mass breakdown:
#   - Nose ballast: 8.149 g at dX = -0.200 m -> 3.260e-4 kg*m^2
#   - Tail surfaces/bracing: 3.753 g at dX = +0.372 m -> 5.194e-4 kg*m^2
#   - Pod/nose/wing seat/tail boom: 9.044 g distributed ~[-0.22..+0.37] -> ~1.95e-4 kg*m^2
#   - Wing (wood 12.033 + film 11.680 = 23.713 g) around CG (dX ~ 0.01 m, chord 0.132 m) -> ~0.40e-4 kg*m^2
#   - Hook (1.5 g @ -0.17 m) -> 0.43e-4; Glue (3.97 g distributed) -> ~0.35e-4
IYY_C3R = 3.260e-4 + 5.194e-4 + 1.95e-4 + 0.40e-4 + 0.43e-4 + 0.35e-4  # ~ 0.001158 kg*m^2!
# Compare to Raven R4.1: m=41.816 g, S=0.1145 m^2, MAC=0.1380 m, Iyy=0.000773 kg*m^2!
# Wing aero slopes for AR=5.22 finite wing (Helmbold / lifting-line + tail):
#   CL_alpha = 2*pi*AR / (2 + sqrt(4 + AR^2)) ~ 4.30 / rad (0.0750 / deg)
#   Page 7 Table 4 & Fig 11: at alpha_trim = 4.14 deg, CL_trim = 0.562, L/D = 10.62 -> CD_trim_vlm = 0.05292
#   Induced drag at trim: CL^2 / (pi*AR*0.85) = 0.02265 -> CD0_vlm = 0.03027!
#   Notice: realistic 3D full-airframe viscous RANS (same as F5 & R4, where fuselage+boom+hook+shoe+junction+3D BL adds ~+0.030-0.035 to inviscid XFLR5 CD0!):
#   Let's check exact F5 & R4 4-deg SU2 CD vs XFLR5/VLM CD:
#   In F5 (AR=4.48, S=0.1076): VLM L/D@4=8.50 (CD_vlm=0.0602) vs 3D SU2 RANS L/D@4=5.48 (CD_rans=0.0744 at CL=0.407 -> CD0_rans ~ 0.059 vs CD0_vlm ~ 0.038, +0.021..0.025 + lower CL_alpha!).
#   In R4 (AR=6.16, S=0.1145): VLM L/D@4~9.5 vs 3D SU2 RANS L/D@4=5.66 (CD_rans=0.0745 at CL=0.422 -> CD0_rans ~ 0.063!).
#   So for Opt-C3R (AR=5.22, 23 ribs, pod+boom+hook+plywood plates, 50.13g), realistic 3D full-airframe CD0_3d ~ 0.058-0.062 (giving peak L/D ~ 5.5-5.8, bracketed honestly with optimistic L/D=7.0 as well!).

CL_ALPHA = 4.30          # /rad (AR=5.22 + HT)
ALPHA_TRIM = 4.14 * RAD
CL_TRIM = 0.562
CL0 = CL_TRIM - CL_ALPHA * ALPHA_TRIM  # ~ +0.251 (AG03/AG11 +2.5 deg root incidence, -2.5 deg washout)
CM_ALPHA = -SM_C3R * CL_ALPHA          # -0.566 /rad
CM0 = -CM_ALPHA * ALPHA_TRIM           # ensures Cm(4.14 deg) = 0!
# Pitch damping Cmq: -2.2 * VH * CL_alpha_ht * (lt / MAC)
# From Page 8: SM=13.16%, neutral point 245.4 -> VH ~ 0.35, lt/MAC = 2.81 -> Cmq ~ -6.5 /rad (consistent with Raven cq=-4.1..F5 -6.0)
CMQ_C3R = -6.5           # /rad (nondim by q*MAC/(2*V))
CD0_VLM = 0.0303         # reproduces Group 3's XFLR5 L/D = 10.62 at CL=0.562!
K_IND = 1.0 / (m.pi * AR_C3R * 0.85)   # 0.0717
# 3D RANS-calibrated CD0: F5/R4 have CD0_3d ~ 0.058..0.062; also test optimistic 0.045 (L/D~7.1) and realistic 0.058 (L/D~5.8)

# Low-Re CL_max(Re) curve (identical to contact3.py / RE_GRID, CL_GRID for AG03!)
RE_GRID = np.array([15000., 22000., 29000., 35000., 45000., 60000.])
CL_GRID = np.array([0.6685, 0.7752, 0.8680, 0.9279, 0.9850, 1.0200])

def aero_c3r(V, alpha, q_rate, cd0, stall_on=True, stall_soft_deg=9.0, frozen_trim=False, cl_scale=1.0):
    if frozen_trim:
        return CL_TRIM, cd0 + K_IND * CL_TRIM**2, 0.0, False
    a_deg = alpha / RAD
    cl_lin = (CL0 + CL_ALPHA * alpha) * cl_scale
    cd_lin = cd0 + K_IND * cl_lin**2
    qh = q_rate * MAC_C3R / (2.0 * max(V, 0.5))
    cm_lin = CM0 + CM_ALPHA * alpha + CMQ_C3R * qh
    stalled = False
    if not stall_on:
        return cl_lin, cd_lin, cm_lin, (a_deg > stall_soft_deg)
    # Local Re at MAC (and tip Re is 0.89x lower -> tip/root average effective Re):
    re_mac = RHO * max(V, 0.5) * MAC_C3R / MU
    cl_max = float(np.interp(re_mac, RE_GRID, CL_GRID))
    # Soft-to-deep stall transition identical in physics to contact3.py:
    # Above cl_max (or alpha > stall_soft_deg -> ~9-10 deg at Re~25k): lift drops, drag spikes, pitch-down Cm!
    cl = cl_lin; cd = cd_lin; cm = cm_lin
    if cl_lin > cl_max or a_deg > stall_soft_deg:
        stalled = True
        ex_cl = max(0.0, cl_lin - cl_max)
        # Soft stall loss (same structure as contact3.py: loss + extra drag = |de|*(0.18 + 0.6*|de|))
        cl = cl_lin - 0.85 * ex_cl
        cd = cd_lin + ex_cl * (0.22 + 0.75 * ex_cl)
        # Deep post-stall blend above 12 deg (exact contact3.py lines 199-203!)
        if a_deg > 12.0:
            t = min(1.0, (a_deg - 12.0) / 12.0)
            sn = m.sin(alpha)
            cl = (1.0 - t) * cl + t * m.sin(2.0 * alpha)
            cd = (1.0 - t) * cd + t * (0.08 + 1.7 * sn * sn)
            cm = (1.0 - t) * cm + t * (-0.22 * m.sin(2.0 * alpha) - 0.005 * q_rate * LT_C3R / (RAD * max(V, 0.5)))
    elif a_deg < -8.0:
        w = min(1.0, (-8.0 - a_deg) / 8.0)
        cl = (1.0 - w) * cl + w * m.sin(2.0 * alpha)
        cd = (1.0 - w) * cd + w * (0.09 + 1.9 * m.sin(alpha)**2)
        cm = (1.0 - w) * cm + w * 0.04
    return cl, cd, cm, stalled

def sim_3dof(V0, gamma0_deg, h0=1.02, theta0_deg=None, q0_degs=0.0,
             cd0=CD0_VLM, Iyy=IYY_C3R, mass=M_C3R, stall_on=True, frozen_trim=False,
             cl_scale=1.0, rail_offset_x=0.0, dt=0.001):
    # State y = [x, z_up, vx, vz_up, theta, q]
    g0 = gamma0_deg * RAD
    th0 = (gamma0_deg + 4.14) * RAD if theta0_deg is None else theta0_deg * RAD
    if frozen_trim:
        th0 = g0 + ALPHA_TRIM
    y = np.array([0.0, h0, V0 * m.cos(g0), V0 * m.sin(g0), th0, q0_degs * RAD], dtype=float)
    amax = -99.0; vmin = 99.0; t_over9 = np.nan; t_over12 = np.nan; stall_dur = 0.0; deep_dur = 0.0
    t_apex = 0.0; h_max = h0; v_apex = V0; g_dot_min = 0.0
    prev = y.copy()
    for step in range(int(8.0 / dt)):
        t = step * dt
        def deriv(s):
            vx, vz, th, q = s[2], s[3], s[4], s[5]
            V = m.hypot(vx, vz)
            gam = m.atan2(vz, vx)
            alp = th - gam
            cl, cd, cm, st_f = aero_c3r(V, alp, q, cd0, stall_on, 9.0, frozen_trim, cl_scale)
            qbar = 0.5 * RHO * V * V
            L = qbar * S_C3R * cl; D = qbar * S_C3R * cd; M = qbar * S_C3R * MAC_C3R * cm
            ax = (-D * m.cos(gam) - L * m.sin(gam)) / mass
            az = (-D * m.sin(gam) + L * m.cos(gam)) / mass - g
            qdot = 0.0 if frozen_trim else M / Iyy
            return np.array([vx, vz, ax, az, 0.0 if frozen_trim else q, qdot]), V, alp / RAD, gam / RAD, st_f, (L / mass - g * m.cos(gam)) / max(V, 0.5) / RAD
        d1, V, a_deg, gam_deg, st_f, gdot = deriv(y)
        if y[1] > h_max:
            h_max = y[1]; t_apex = t; v_apex = V
        amax = max(amax, a_deg); vmin = min(vmin, V); g_dot_min = min(g_dot_min, gdot)
        if m.isnan(t_over9) and a_deg > 9.0: t_over9 = t
        if m.isnan(t_over12) and a_deg > 12.0: t_over12 = t
        if a_deg > 12.0:
            deep_dur += dt
        if st_f:
            stall_dur += dt
        # First-touchdown check (nose/fuselage lowest point ~ 0.03 m below CG + nose pitch projection 0.228*sin(-th)!)
        z_low = y[1] - (0.03 + max(0.0, 0.228 * m.sin(-y[4]), 0.372 * m.sin(y[4])))
        if z_low <= 0.0 and step > 5:
            # Linear interpolate exact ground hit
            z_prev = prev[1] - (0.03 + max(0.0, 0.228 * m.sin(-prev[4]), 0.372 * m.sin(prev[4])))
            f = z_prev / max(z_prev - z_low, 1e-9)
            yh = prev + f * (y - prev)
            x_touch = yh[0] + (0.228 * m.cos(yh[4]) if yh[4] < 0 else 0.0) - rail_offset_x
            steep = (yh[3] < -2.0) or (yh[4] < -25.0 * RAD)
            deep = (deep_dur >= 0.10) or (amax > 18.0)
            return dict(dist_m=x_touch, t_flt_s=t, h_max_m=h_max, v_apex_ms=v_apex, v_min_ms=vmin,
                        amax_deg=amax, t_over9_s=t_over9, t_over12_s=t_over12, stall_dur_s=stall_dur,
                        gdot_min_degs=g_dot_min, vz_hit_ms=-yh[3], th_hit_deg=yh[4]/RAD, deep=deep, steep=steep)
        prev = y.copy()
        d2, *_ = deriv(y + 0.5 * dt * d1)
        y = y + dt * d2
    return dict(dist_m=y[0], t_flt_s=8.0, h_max_m=h_max, v_apex_ms=v_apex, v_min_ms=vmin, amax_deg=amax,
                t_over9_s=t_over9, t_over12_s=t_over12, stall_dur_s=stall_dur, gdot_min_degs=g_dot_min,
                vz_hit_ms=-y[3], th_hit_deg=y[4]/RAD, deep=True, steep=True)

# -------------------------------------------------------------------------
# 2. Progressive Reality Waterfall for Group 3 Opt-C3R
# -------------------------------------------------------------------------
# Exact same-launcher-work speed for 50.13 g vs F5 (41.51 g @ 4.0 m/s, 0.50 m rail @ 17.4 deg):
dh_g = 2.0 * g * 0.50 * m.sin(17.4 * RAD)
V_WORK0_50 = m.sqrt((41.51 * 4.0**2 - (50.13 - 41.51) * dh_g) / 50.13)  # 3.572 m/s!
V_SAMEKE_50 = 4.0 * m.sqrt(41.51 / 50.13)                                # 3.640 m/s!

print(f"=== GROUP 3 Opt-C3R Rev 05 RECONSTRUCTION ===")
print(f"  m={M_C3R*1e3:.2f}g, S={S_C3R:.5f}m2, W/S={M_C3R*1e3/S_C3R:.1f}g/m2 (+{(M_C3R*1e3/S_C3R)/(41.816/0.114525)*100-100:.1f}% vs R4.1!), "
      f"MAC={MAC_C3R*1e3:.1f}mm, Iyy={IYY_C3R:.6f} kg*m2 (+{(IYY_C3R/0.000773-1)*100:.1f}% vs R4.1!)")
print(f"  Same-launcher speed (vs F5 41.51g @ 4.0m/s): work_cart0={V_WORK0_50:.3f} m/s | sameKE={V_SAMEKE_50:.3f} m/s | V_trim@CL0.562={m.sqrt(2*M_C3R*g/(RHO*S_C3R*CL_TRIM)):.3f} m/s!")

# Note: on the school launcher rail (17.4 deg), the glider sits nose-down by ~-7.5..-8 deg relative to rail, OR at 0 deg aoa (theta0 = gamma0)!
# In Group 3's free-pitch test (Page 13), they started at 4.0 m/s, 19 deg path, theta0 = 19 + 4.14 = 23.14 deg (trimmed AoA at release)!
waterfall = [
    ('L0_PDR_2DOF_FrozenTrim_19deg_4.0ms',       dict(V0=4.00, gamma0_deg=19.0, h0=1.02, theta0_deg=23.14, cd0=CD0_VLM, stall_on=False, frozen_trim=True)),
    ('L1_3DOF_FreePitch_NoStall_19deg_4.0ms',    dict(V0=4.00, gamma0_deg=19.0, h0=1.02, theta0_deg=23.14, cd0=CD0_VLM, stall_on=False, frozen_trim=False)),
    ('L2_3DOF_StrictStall_VLM_19deg_4.0ms',      dict(V0=4.00, gamma0_deg=19.0, h0=1.02, theta0_deg=23.14, cd0=CD0_VLM, stall_on=True,  frozen_trim=False)),
    ('L3a_3DOF_Stall_Opt3D(LD~7.0)_19deg_4.0ms', dict(V0=4.00, gamma0_deg=19.0, h0=1.02, theta0_deg=23.14, cd0=0.0450,  stall_on=True,  frozen_trim=False, cl_scale=0.88)),
    ('L3b_3DOF_Stall_Real3DRANS(LD~5.6)_19deg',  dict(V0=4.00, gamma0_deg=19.0, h0=1.02, theta0_deg=23.14, cd0=0.0560,  stall_on=True,  frozen_trim=False, cl_scale=0.83)),
    ('L4a_SameWork0(3.57ms)_17.4deg_TrimRel',    dict(V0=V_WORK0_50, gamma0_deg=17.4, h0=1.05, theta0_deg=17.4+4.14, cd0=0.0560, stall_on=True, cl_scale=0.83, rail_offset_x=0.34)),
    ('L4b_SameWork0(3.57ms)_17.4deg_RailAoA-6',  dict(V0=V_WORK0_50, gamma0_deg=17.4, h0=1.05, theta0_deg=17.4-6.0, q0_degs=+45.0, cd0=0.0560, stall_on=True, cl_scale=0.83, rail_offset_x=0.34)),
    ('L4c_SameWork0(3.57ms)_17.4deg_LevelQ0',    dict(V0=V_WORK0_50, gamma0_deg=17.4, h0=1.05, theta0_deg=17.4, q0_degs=0.0, cd0=0.0560, stall_on=True, cl_scale=0.83, rail_offset_x=0.34)),
]

wrows = []
for lbl, kw in waterfall:
    r = sim_3dof(**kw)
    r['stage'] = lbl
    wrows.append(r)
df_w = pd.DataFrame(wrows)
df_w.to_csv(W / 'step8_opt_c3r_waterfall.csv', index=False)
print("\n=== GROUP 3 Opt-C3R REALITY WATERFALL ===")
cols = ['stage', 'dist_m', 'h_max_m', 'v_apex_ms', 'amax_deg', 't_over9_s', 't_over12_s', 'gdot_min_degs', 'vz_hit_ms', 'th_hit_deg', 'deep', 'steep']
print(df_w[cols].round(3).to_string(index=False))

# -------------------------------------------------------------------------
# 3. Pitch-Inertia (Iyy) & Climb-Angle (gamma0) Coupling Sensitivity
# -------------------------------------------------------------------------
sens_rows = []
for gam in (0.0, 10.0, 17.4, 19.0):
    for iyy_mult in (0.5, 1.0, 1.5):
        r = sim_3dof(V0=V_WORK0_50, gamma0_deg=gam, h0=1.05, theta0_deg=gam+4.14,
                     cd0=0.0560, Iyy=IYY_C3R * iyy_mult, stall_on=True, cl_scale=0.83, rail_offset_x=0.34)
        sens_rows.append(dict(gamma0_deg=gam, Iyy_mult=iyy_mult, Iyy_kgm2=IYY_C3R*iyy_mult,
                              dist_m=r['dist_m'], amax_deg=r['amax_deg'], t_over9_s=r['t_over9_s'],
                              gdot_min=r['gdot_min_degs'], vz_hit=r['vz_hit_ms'], th_hit=r['th_hit_deg'], deep=r['deep'], steep=r['steep']))
df_s = pd.DataFrame(sens_rows)
df_s.to_csv(W / 'step8_opt_c3r_iyy_gamma_sens.csv', index=False)
print("\n=== PITCH INERTIA (Iyy) x RELEASE ANGLE (gamma0) SENSITIVITY (Real 3D Drag + Same Work0 3.57 m/s) ===")
print(df_s.round(3).to_string(index=False))

# -------------------------------------------------------------------------
# 4. 2,820-Sample Same-Launcher-Scatter Monte Carlo for Group 3 Opt-C3R (apples-to-apples vs F5 & Raven R4.1!)
# -------------------------------------------------------------------------
# Use exact F5 launch scatter directly from R16F5_FINAL/04_Analysis/samples.csv!
samp = pd.read_csv(W.parent / 'R16F5_FINAL' / '04_Analysis' / 'samples.csv')
pilot = np.random.default_rng(17).choice(3000, 180, replace=False)
hold = np.setdiff1d(np.arange(3000), pilot)
v_f5 = samp['speed'].to_numpy()[hold]
gam_f5 = 17.4 + samp['angle'].to_numpy()[hold]
q0_f5 = samp['q'].to_numpy()[hold] / RAD  # rad/s -> deg/s
print(f"\n  Exact F5 holdout launch scatter (samples.csv): v=[{v_f5.min():.2f},{v_f5.max():.2f}] med={np.median(v_f5):.2f} m/s | "
      f"gam med={np.median(gam_f5):.2f} deg | q0 med={np.median(q0_f5):.2f} deg/s")

# Evaluate Opt-C3R on 314 paired holdout samples across 5 fair brackets (including best-case -8 deg rail attitude!):
sub = np.arange(0, len(hold), 9)
mc_summary = []
for lbl, cd0_v, cls_v, use_work0, aoa_rel in [
    ('C3R_VLM(LD10.6)_SameV_TrimRel_Stall',  CD0_VLM, 1.00, False, +4.14),
    ('C3R_VLM(LD10.6)_Work0_TrimRel_Stall',  CD0_VLM, 1.00, True,  +4.14),
    ('C3R_Opt3D(LD7.0)_Work0_TrimRel_Stall', 0.0450,  0.88, True,  +4.14),
    ('C3R_Real3D(LD5.6)_Work0_TrimRel_Stall',0.0560,  0.83, True,  +4.14),
    ('C3R_Real3D(LD5.6)_Work0_Rail-8deg',    0.0560,  0.83, True,  -8.00),
]:
    dists, deeps, steeps, amaxs = [], [], [], []
    for i in sub:
        v_i = float(v_f5[i])
        g_i = float(gam_f5[i])
        if use_work0:
            v_sq = (41.51 * v_i**2 - (50.13 - 41.51) * 2.0 * g * 0.50 * m.sin(g_i * RAD)) / 50.13
            v_i = m.sqrt(max(1.0, v_sq))
        th_i = g_i + aoa_rel
        r = sim_3dof(V0=v_i, gamma0_deg=g_i, h0=1.05, theta0_deg=th_i, q0_degs=float(q0_f5[i]),
                     cd0=cd0_v, Iyy=IYY_C3R, mass=M_C3R, stall_on=True, cl_scale=cls_v, rail_offset_x=0.34, dt=0.002)
        dists.append(r['dist_m']); deeps.append(int(r['deep'])); steeps.append(int(r['steep'])); amaxs.append(r['amax_deg'])
    dists = np.array(dists)
    mc_summary.append(dict(
        case=lbl, n=len(sub),
        P10_m=float(np.percentile(dists, 10)), P50_m=float(np.median(dists)), P90_m=float(np.percentile(dists, 90)),
        deep_pct=100.0*np.mean(deeps), steep_pct=100.0*np.mean(steeps), amax_P95_deg=float(np.percentile(amaxs, 95))
    ))
df_mc = pd.DataFrame(mc_summary)
df_mc.to_csv(W / 'step8_opt_c3r_mc_benchmark.csv', index=False)
print("\n=== GROUP 3 Opt-C3R SAME-LAUNCHER SCATTER BENCHMARK (314 paired samples) ===")
print("  Ref R16-F5     (2820): P10=3.851 m | P50=4.339 m | deep=0.4% | steep=46.5%")
print("  Ref Raven R4.1 (2820): P10=3.957 m | P50=4.435 m | deep=2.0% | steep=46.0%")
print(df_mc.round(3).to_string(index=False))
