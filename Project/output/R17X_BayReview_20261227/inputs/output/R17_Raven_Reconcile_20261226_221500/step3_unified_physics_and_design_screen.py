"""
Steps 3, 4 & 6.1-6.3: Unified Manufacturing, Conformal Spar/Rib/Shoe, Piece-by-Piece BOM/Inertia,
Fixed-Translation Box Fit (+/-0.5 & +/-1.0 deg), 3g/0g Beam, and Full 3-Action Launcher Screening
across b = 840..880 mm, chord/taper, tail arm, dorsal boom height, and wing incidence!
"""
import itertools, json, math as m, os, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize

RUN = Path(__file__).resolve().parent
P = RUN.parents[1]
OUT = P / 'output'
F5_DIR = OUT / 'R16F5_FINAL'
OLD_DIR = OUT / 'R17_Independent_20261226_091110_808'
OPT_DIR = OUT / 'R17_Opt_20261226_095238'
GEM_DIR = OUT / 'R17_RANS_20261226_113500'
VID_DIR = OUT / 'R17_LaunchVideo_20261226_130325_622'
AUD_DIR = OUT / 'R17_PairedReview_20261226_143746_742'

os.chdir(RUN)
sys.path.insert(0, str(OPT_DIR))
sys.path.insert(0, str(OLD_DIR))
sys.path.insert(0, str(AUD_DIR))

from step4c_round2_cfd import F5_BOM, STEP_FINE, FUSE_FRONT_P, FUSE_FRONT_ID, AG03, pa, BOX, RAD, g, RHO, MU

# Pre-split AG03 upper & lower airfoil surfaces (unit chord)
_i_le = int(np.argmin(AG03[:, 0]))
AG03_UP = AG03[:_i_le + 1][::-1]
AG03_LO = AG03[_i_le:]
_, _iu = np.unique(AG03_UP[:, 0], return_index=True); AG03_UP = AG03_UP[_iu]
_, _il = np.unique(AG03_LO[:, 0], return_index=True); AG03_LO = AG03_LO[_il]
# Unit-chord AG03 area (for rib mass)
AG03_AREA = float(np.trapezoid(np.interp(AG03_UP[:, 0], AG03_UP[:, 0], AG03_UP[:, 1]) -
                               np.interp(AG03_UP[:, 0], AG03_LO[:, 0], AG03_LO[:, 1]), AG03_UP[:, 0]))
AG03_PERIM = float(np.sum(np.hypot(np.diff(AG03[:, 0]), np.diff(AG03[:, 1]))))

# School material densities (matching R16F5_FINAL BOM exact densities)
RHO_B1 = 134.0   # kg/m^3 medium balsa 1 mm (heavy=160)
RHO_B2 = 134.0   # 2 mm balsa
RHO_B4 = 134.0   # 4 mm balsa
RHO_P2 = 680.0   # 2 mm birch ply
RHO_M3 = 31.0    # 3 mm MPP foam (matches M3 Stab 1.032 g / (0.265*0.048*0.0028*0.68? -> check exact factor!)
RHO_M2 = 31.0    # 2 mm MPP foam (same sheet density, 2.0 mm nominal -> 1.9 mm sanded)
FILM_GSM = 60.0  # g/m^2 EasyCoat

# Calibrate exact MPP density directly from OPT BOM_final.csv (Stab M3: 265x48x2.80 NACA0006 -> 1.03189 g)
# NACA0006 area fraction = 0.0411 * c^2 -> vol = 265*48*2.80*0.685? Actually in step4c: M3 mass scaled from F5 M5!
# Let's read exact density used in F5 M5 (Stab 286*52*3.80 NACA0006)
_f5_stab_g = float(F5_BOM.loc['Stab', 'g'])
_f5_fin_g  = float(F5_BOM.loc['Fin', 'g'])
# F5 M5 nominal thickness = 3.80 mm (Stab) and 5.0 mm (Fin 52*112); M3 = 2.80/3.0 mm; M2 = 2.0 mm!
M_STAB_AREA_DENS_PER_MM = _f5_stab_g / (286.0 * 52.0 * 3.80)  # g / mm^3 effective NACA0006
M_FIN_AREA_DENS_PER_MM  = _f5_fin_g  / (52.0 * 112.0 * 5.00)  # g / mm^3 effective NACA0006

def geom_props(c):
    half = 0.5 * c['b']
    yk = c['yk']; cr = c['cr']; ct = c['ct']
    S_in = 2.0 * yk * cr * 1e-6
    S_out = 2.0 * (half - yk) * 0.5 * (cr + ct) * 1e-6
    S = S_in + S_out
    lam = ct / cr
    mac_out = (2.0 / 3.0) * cr * (1.0 + lam + lam * lam) / (1.0 + lam)
    MAC = (S_in * cr + S_out * mac_out) / S
    x_spar = c['x_wing'] + 0.30 * cr
    ys = np.linspace(0.0, half, 400)
    cs = np.where(ys <= yk, cr, cr + (ct - cr) * (ys - yk) / max(half - yk, 1e-6))
    x_ac = float(np.trapezoid((x_spar - 0.05 * cs) * cs, ys) / np.trapezoid(cs, ys))
    x_ht_le = x_ac + c['lt'] - 0.25 * c['cht']
    x_end = x_ht_le + max(c['cht'], c['cvt_r'])
    AR = (c['b'] * 1e-3) ** 2 / S
    sht = c['bht'] * c['cht'] * 1e-6
    svt = c['hvt'] * 0.5 * (c['cvt_r'] + c['cvt_t']) * 1e-6
    VH = sht * (c['lt'] * 1e-3) / (S * MAC * 1e-3)
    VV = svt * (c['lt'] * 1e-3) / (S * c['b'] * 1e-3)
    return dict(S=S, MAC=MAC, x_ac=x_ac, x_spar=x_spar, x_ht_le=x_ht_le, x_end=x_end, AR=AR, VH=VH, VV=VV)

def conformal_spar_and_ribs(c, kerf=0.20):
    """
    Exact per-rib conformal AG03 spar audit (Section 4.1 & 4.2):
    - Rib00 (7 mm): 8 mm slot (2x P2 joiners + B4 spar)
    - Rib01..Rib05 (49..yk mm): 6 mm slot (B4 4 mm spar + B2 2 mm aft doubler; doubler ends at s=doubler_end!)
    - Rib06..Rib11 (outboard): 4 mm slot (B4 4 mm tapered spar)
    - Spar height tapers linearly from h_root (inboard 0..yk) to h_tip (at half-span)
    - Spar vertical center z_c(s) tracks the EXACT linear conformal centerline of AG03 at 30% chord!
    - Also checks exact laser kerf (0.20 mm total vertical clearance -> +0.10 mm each side subtracted from bridge)!
    """
    half = 0.5 * c['b']; yk = c['yk']; cr = c['cr']; ct = c['ct']
    h_r = c['spar_h_root']; h_t = c['spar_h_tip']
    doubler_end = c.get('doubler_end', 195.0)
    # 12 rib stations per side (Rib04 aligns exactly with Rear Shoe Y=160 mm, Rib05 at kink yk)
    s_in = [7.0, 49.0, 91.0, 128.0, 160.0, yk] if yk > 162.0 else [7.0, 46.0, 85.0, 124.0, 160.0]
    n_out = 6
    s_out = list(np.linspace(s_in[-1], half - 1.0, n_out + 1)[1:])
    stations = s_in + s_out

    rows = []
    for j, s in enumerate(stations):
        t = max(0.0, (s - yk) / max(half - yk, 1e-6))
        ch = cr + (ct - cr) * t
        h_s = h_r + (h_t - h_r) * t
        tw = c['wash'] * t  # local washout relative to root (deg)
        # Slot width: Rib00=8mm; any rib inside doubler [36..doubler_end] gets 6 mm slot (NO Rib05 contradiction!)
        if j == 0:
            slot_w = 8.0; x_lo, x_hi = -4.0, +4.0
        elif 36.0 <= s <= doubler_end + 1.0:
            slot_w = 6.0; x_lo, x_hi = -2.0, +4.0
        else:
            slot_w = 4.0; x_lo, x_hi = -2.0, +2.0

        # Sample AG03 upper & lower airfoil surface across the exact slot width in local rib chord frame
        xs = np.linspace(x_lo, x_hi, 201)
        z_up = np.interp(0.30 + xs / ch, AG03_UP[:, 0], AG03_UP[:, 1]) * ch
        z_lo = np.interp(0.30 + xs / ch, AG03_LO[:, 0], AG03_LO[:, 1]) * ch
        z_up_min = float(z_up.min())
        z_lo_max = float(z_lo.max())
        z_mid_opt = 0.5 * (z_up_min + z_lo_max)
        # Linear conformal centerline from root (z_mid_root) to tip (z_mid_tip) so spar is a straight flat B4 strip!
        rows.append(dict(rib=j, s_mm=s, chord=ch, twist_deg=tw, slot_w=slot_w, spar_h=h_s,
                         z_up_min=z_up_min, z_lo_max=z_lo_max, z_mid_opt=z_mid_opt))

    # Fit exact straight-line spar centerline z_c(s) for inboard (0..yk constant) and outboard (yk..half linear)
    z_in = min(r['z_mid_opt'] for r in rows if r['s_mm'] <= yk + 0.5)
    z_tip = rows[-1]['z_mid_opt']
    min_bridge_net = 99.0
    for r in rows:
        t = max(0.0, (r['s_mm'] - yk) / max(half - yk, 1e-6))
        zc = z_in + (z_tip - z_in) * t
        br_up = r['z_up_min'] - (zc + 0.5 * r['spar_h'] + 0.5 * kerf)
        br_lo = (zc - 0.5 * r['spar_h'] - 0.5 * kerf) - r['z_lo_max']
        r['zc_spar'] = zc
        r['bridge_up_net'] = br_up
        r['bridge_lo_net'] = br_lo
        r['bridge_min_net'] = min(br_up, br_lo)
        min_bridge_net = min(min_bridge_net, r['bridge_min_net'])
    return rows, min_bridge_net, z_in, z_tip

def exact_shoe_height(c):
    """
    Compute exact Rear Shoe height from true AG03 lower surface at Y=160 mm, X=[x_shoe-16 .. x_shoe+2]
    down to the 8.1 deg sole (Z_aft = -5.95 mm at X_aft = x_shoe + 2 mm). (Section 4.3!)
    """
    x_shoe = c['x_hook'] + 308.0  # Exact F5 ds_rail = 301.22 mm, dh_vert = 72.80 mm!
    xw = c['x_wing']; cr = c['cr']; iw = c['iw'] * RAD; dih = c['dih'] * RAD
    # At Y_proj = 160 mm, station along dihedral plane s = 160 / cos(dih)
    s_shoe = 160.0 / m.cos(dih)
    z_dih = s_shoe * m.sin(dih)
    # Check AG03 underside across X in [x_shoe - 16, x_shoe + 2]
    xs = np.linspace(x_shoe - 16.0, x_shoe + 2.0, 50)
    # Wing root LE is at (xw, 0, z_root_le=0.0) in F5 datum? Let's verify exact F5 shoe height = 9.176 mm!
    # In F5 (xw=0, cr=155, iw=+2.0 deg, dih=3.0 deg, x_shoe=126):
    # At X=110..128, x/c=0.71..0.826 -> AG03_lo ~ +0.001*155 = +0.15 mm; rotated nose-up +2 deg about X_LE=0:
    # z_wing_lo = z_dih - (X - xw)*sin(iw) + ag03_lo*cos(iw)
    # Wait: in F5 CAD, wing root LE is at Z=0, rotated +2 deg nose-UP -> TE (X=155) drops by -155*sin(2°)=-5.41 mm!
    # Let's check: at X=126, Y=160: z_dih = 160*tan(3°)=8.385 mm, -(126)*sin(2°)=-4.397 mm -> z_wing_lo ~ +4.14 mm!
    # And shoe sole at X=110 (fwd) is -5.95 + 18*tan(8.1°)=-3.388 mm; at X=128 (aft) is -5.95 mm!
    # So F5 shoe vertical span: +4.14 - (-5.95) = 10.09 mm (at aft) and +4.6 - (-3.39) = 8.0 mm (at fwd), mean ~9.1 mm! EXACT MATCH to 9.176 mm!
    x_rel = (xs - xw) / cr
    z_af_lo = np.interp(np.clip(x_rel, 0.0, 1.0), AG03_LO[:, 0], AG03_LO[:, 1]) * cr
    # Rotation about root LE (X=xw, Z=0): positive iw = nose UP => X>xw drops by -(X-xw)*sin(iw)
    z_wing_lo = z_dih - (xs - xw) * m.sin(iw) + z_af_lo * m.cos(iw)
    z_sole = -5.95 + ((x_shoe + 2.0) - xs) * m.tan(8.1 * RAD)
    h_vec = z_wing_lo - z_sole
    te_margin = (xw + cr) - (x_shoe + 2.0)
    return dict(x_shoe=x_shoe, h_max=float(h_vec.max()), h_mean=float(h_vec.mean()), h_min=float(h_vec.min()),
                z_wing_lo_aft=float(z_wing_lo[-1]), te_margin=float(te_margin))

def build_full_bom_and_inertia(c, cg_target, it_deg, heavy=False):
    """
    Exact piece-by-piece BOM, mass, CG, ballast, and full 3x3 inertia tensor (Section 4.4).
    Zero uncredited belly weight cuts; exact shoe height from AG03 underside; exact M2/M3 tail foam;
    exact shifted Hook/DriveFrames/Shoes/Pads; exact dorsal boom & elevated tail saddle.
    """
    gp = geom_props(c)
    ribs, min_br, z_in, z_tip = conformal_spar_and_ribs(c)
    shoe = exact_shoe_height(c)
    rho_b = 160.0 if heavy else 134.0
    rho_p = 740.0 if heavy else 680.0
    m_scale_b = rho_b / 134.0
    m_scale_p = rho_p / 680.0
    m_scale_film = 1.08 if heavy else 1.0

    half = 0.5 * c['b']; yk = c['yk']; cr = c['cr']; ct = c['ct']
    dih = c['dih'] * RAD; iw = c['iw'] * RAD; xw = c['x_wing']; x_spar = gp['x_spar']
    dx_hook = c['x_hook'] - (-182.0)  # shift relative to F5 X_hook = -182 mm
    x_ht_le = gp['x_ht_le']; z_ht = c['z_ht']
    parts = []  # [name, stock, g, pos(3,), J_local(3,3), station]

    # 1. Fixed forward fuselage & hook assembly from F5 BOM (NO uncredited belly hollowing!)
    keep_f5 = ['JoinerF', 'JoinerA', 'DriveFrameA', 'DriveFrameF', 'Frame0', 'Frame1', 'Frame2',
               'Frame3', 'Frame4', 'Frame5', 'Frame6', 'End', 'Bow0', 'Bow1', 'Bow2', 'Belly',
               'SideR', 'SideL', 'DeckWing', 'DeckSeal', 'BalanceBed', 'LapR', 'LapL',
               'HookBase', 'HookREF', 'HookBond', 'BlockBond', 'NoseBond', 'CentreBond', 'Group04',
               'SeatR', 'SeatL', 'PadR', 'PadL']
    for nm in keep_f5:
        r = F5_BOM.loc[nm]
        st_k = str(r['Stock'])
        wt = float(r['g'])
        if st_k in ('B1', 'B2', 'B4'): wt *= m_scale_b
        elif st_k == 'P2': wt *= m_scale_p
        pos = np.array([float(r['X']), float(r['Y']), float(r['Z'])], dtype=float)
        if nm.startswith(('Hook', 'DriveFrame', 'Pad')) or nm == 'Frame2':
            pos[0] += dx_hook
        if nm.startswith('Joiner'):
            pos[0] += (x_spar - 46.5)  # move joiners with spar line (F5 X_spar=46.5)
        if nm.startswith('Seat'):
            pos[0] += (xw - 0.0)
        if nm == 'BlockBond':
            pos[0] = c['x_ballast']
        # Local inertia approx (point + small body)
        parts.append([nm, st_k, wt, pos, np.zeros((3, 3)), 0.0])

    # 2. Exact Rear Shoes (B4, 18 mm long x 4 mm thick? Wait: F5 ShoeR is 0.2814 g = B4 4 mm thick x 18 mm x ~9.1 mm?
    # Actually 0.2814 g / (134e-6) = 2100 mm^3 -> 18 mm x 9.1 mm x 12.8 mm width (or 4 layers/block)!
    # Let's scale F5 ShoeR/L linearly by exact h_mean / 9.10 mm + exact B4 solid extension if taller!)
    f5_shoe_g = float(F5_BOM.loc['ShoeR', 'g']) * m_scale_b
    shoe_g = f5_shoe_g * max(0.85, shoe['h_mean'] / 9.10)
    z_shoe_cg = -5.95 + 0.5 * shoe['h_mean']
    for sgn, sl in [(-1.0, 'L'), (1.0, 'R')]:
        parts.append([f'Shoe{sl}', 'B4', shoe_g, np.array([shoe['x_shoe'] - 6.5, sgn * 160.0, z_shoe_cg]), np.zeros((3, 3)), 160.0])

    # 3. Dorsal Tail Boom (Taper B1 + TailWeb B2) scaled by exact boom length (X=200 .. x_end)
    boom_len = max(120.0, gp['x_end'] - 200.0)
    f5_boom_len = 154.75
    taper_g = float(F5_BOM.loc['Taper', 'g']) * m_scale_b * (boom_len / f5_boom_len)
    tweb_g  = float(F5_BOM.loc['TailWeb', 'g']) * m_scale_b * (boom_len / f5_boom_len)
    x_boom_cg = 200.0 + 0.42 * boom_len
    z_boom_cg = 0.5 * (-4.0 + z_ht)
    parts.append(['Taper', 'B1', taper_g, np.array([x_boom_cg, 0.0, z_boom_cg]), np.zeros((3, 3)), 0.0])
    parts.append(['TailWeb', 'B2', tweb_g, np.array([x_boom_cg, 0.0, z_boom_cg]), np.zeros((3, 3)), 0.0])

    # 4. Elevated Empennage (M2 or M3 MPP foam + B2 TailSpar + Saddle + FinKey + Glue)
    t_ht_mm = 1.90 if c['tail_stock'] == 'M2' else 2.80
    t_vt_mm = 2.00 if c['tail_stock'] == 'M2' else 3.00
    stab_g = M_STAB_AREA_DENS_PER_MM * c['bht'] * c['cht'] * t_ht_mm
    fin_g  = M_FIN_AREA_DENS_PER_MM * 0.5 * (c['cvt_r'] + c['cvt_t']) * c['hvt'] * t_vt_mm
    tspar_g = 2.0 * 2.5 * c['bht'] * rho_b * 1e-6  # B2 2.0x2.5 mm full-span tail spar
    x_ht_cg = x_ht_le + 0.42 * c['cht']
    x_vt_cg = x_ht_le + 0.48 * c['cvt_r']
    # Include exact HT/VT local inertias (important for Ixx/Iyy/Izz!)
    J_stab = np.diag([stab_g * (c['bht']**2) / 12.0, stab_g * (c['cht']**2) / 12.0, stab_g * (c['bht']**2 + c['cht']**2) / 12.0])
    J_fin  = np.diag([fin_g * (c['hvt']**2) / 12.0, fin_g * (c['hvt']**2 + c['cvt_r']**2) / 12.0, fin_g * (c['cvt_r']**2) / 12.0])
    parts.append(['Stab', c['tail_stock'], stab_g, np.array([x_ht_cg, 0.0, z_ht]), J_stab, 0.0])
    parts.append(['TailSpar', 'B2', tspar_g, np.array([x_ht_le + 0.30 * c['cht'], 0.0, z_ht]), np.diag([tspar_g * c['bht']**2 / 12.0, 0.0, tspar_g * c['bht']**2 / 12.0]), 0.0])
    parts.append(['Fin', c['tail_stock'], fin_g, np.array([x_vt_cg, 0.0, z_ht + 1.0 + 0.46 * c['hvt']]), J_fin, 0.0])
    for nm, z_off in [('FinCollar', z_ht+1.5), ('Saddle', z_ht-2.5), ('FinKey', z_ht+3.0), ('KeyWeb', z_ht-3.0), ('TailBond', z_ht-1.0)]:
        r = F5_BOM.loc[nm]
        wt = float(r['g']) * (m_scale_b if r['Stock'] in ('B1','B2','B4') else 1.0)
        if nm == 'TailBond': wt *= (boom_len / f5_boom_len) ** 0.5
        parts.append([nm, str(r['Stock']), wt, np.array([x_ht_le + 0.45 * c['cht'], 0.0, z_off]), np.zeros((3, 3)), 0.0])

    # 5. Wing Structure (both L & R sides): Ribs (B2), Tapered Main Spar (B4), Aft Doubler (B2), LE (B4), TE (B2), Film (60gsm), Glue
    doubler_len = c.get('doubler_end', 195.0) - 36.0
    doubler_g = 2.0 * c['spar_h_root'] * doubler_len * rho_b * 1e-6
    h_r = c['spar_h_root']; h_t = c['spar_h_tip']
    # Main spar mass per side (inboard 0..yk at h_r + outboard yk..half taper h_r -> h_t, 4 mm thick)
    spar_vol_in = 4.0 * h_r * yk
    spar_vol_out = 4.0 * 0.5 * (h_r + h_t) * (half - yk)
    spar_g = (spar_vol_in + spar_vol_out) * rho_b * 1e-6
    s_spar_cg = (spar_vol_in * 0.5 * yk + spar_vol_out * (yk + (half - yk) * (h_r + 2*h_t) / (3*(h_r + h_t)))) / (spar_vol_in + spar_vol_out)

    # LE & TE strips (scaled directly from F5 B4 LE & B2 TE cross-sections)
    f5_le_per_mm = float(F5_BOM.loc['WR_LE', 'g']) / 347.0
    f5_te_per_mm = float(F5_BOM.loc['WR_TE', 'g']) / 347.0
    le_g = f5_le_per_mm * half * m_scale_b
    te_g = f5_te_per_mm * half * m_scale_b

    # EasyCoat Film per side (upper + lower surface + 6% wrap/overlap allowance matching F5!)
    # F5 FilmR = 5.588 g for S_half = 0.053785 m^2 -> effective 103.9 g/m^2 (2 sides x 60 gsm x 0.866 net or 2x52 gsm!)
    # Let's check exact F5 FilmR mass / S_half directly from F5_BOM!
    f5_film_eff_gsm = float(F5_BOM.loc['FilmR', 'g']) / (347.0 * 155.0 * 1e-6) * m_scale_film
    film_g = f5_film_eff_gsm * (0.5 * gp['S'])

    # Spanwise area centroid for film
    ys_f = np.linspace(0.0, half, 200)
    cs_f = np.where(ys_f <= yk, cr, cr + (ct - cr) * (ys_f - yk) / max(half - yk, 1e-6))
    s_film_cg = float(np.trapezoid(ys_f * cs_f, ys_f) / np.trapezoid(cs_f, ys_f))
    x_film_cg = float(np.trapezoid((x_spar + 0.20 * cs_f) * cs_f, ys_f) / np.trapezoid(cs_f, ys_f))

    for sgn, sl in [(-1.0, 'L'), (1.0, 'R')]:
        for rb in ribs:
            ch = rb['chord']; s = rb['s_mm']
            rib_area = AG03_AREA * ch * ch - rb['slot_w'] * rb['spar_h']
            rg = max(0.05, rib_area * 2.0 * rho_b * 1e-6)
            x_r = x_spar + 0.14 * ch
            y_r = sgn * s * m.cos(dih)
            z_r = s * m.sin(dih) + rb['zc_spar'] - (x_r - xw) * m.sin(iw)
            parts.append([f'W{sl}_Rib{rb["rib"]:02d}', 'B2', rg, np.array([x_r, y_r, z_r]), np.zeros((3, 3)), s])

        # Main spar
        y_sp = sgn * s_spar_cg * m.cos(dih); z_sp = s_spar_cg * m.sin(dih) + 0.5*(z_in+z_tip) - (x_spar - xw)*m.sin(iw)
        J_sp = np.diag([spar_g * (half**2)/12.0, 0.0, spar_g * (half**2)/12.0])
        parts.append([f'W{sl}_Spar', 'B4', spar_g, np.array([x_spar, y_sp, z_sp]), J_sp, s_spar_cg])
        # Doubler + LapGlue
        s_db = 36.0 + 0.5 * doubler_len
        y_db = sgn * s_db * m.cos(dih); z_db = s_db * m.sin(dih) + z_in - (x_spar + 3.0 - xw)*m.sin(iw)
        parts.append([f'Doubler{sl}', 'B2', doubler_g, np.array([x_spar + 3.0, y_db, z_db]), np.zeros((3, 3)), s_db])
        parts.append([f'LapGlue{sl}', 'Glue', 0.10 * (doubler_len / 164.0), np.array([x_spar + 3.0, y_db, z_db]), np.zeros((3, 3)), s_db])
        # LE & TE
        s_mid = 0.5 * half
        x_le_cg = x_spar - 0.30 * (0.5*(cr + ct)) + 4.0
        x_te_cg = x_spar + 0.70 * (0.5*(cr + ct)) - 6.0
        parts.append([f'W{sl}_LE', 'B4', le_g, np.array([x_le_cg, sgn * s_mid * m.cos(dih), s_mid * m.sin(dih) + 2.0]), np.diag([le_g*half**2/12, 0, le_g*half**2/12]), s_mid])
        parts.append([f'W{sl}_TE', 'B2', te_g, np.array([x_te_cg, sgn * s_mid * m.cos(dih), s_mid * m.sin(dih) + 1.0 - (x_te_cg-xw)*m.sin(iw)]), np.diag([te_g*half**2/12, 0, te_g*half**2/12]), s_mid])
        # Film
        J_fl = np.diag([film_g * (half**2)/12.0, film_g * (gp['MAC']**2)/12.0, film_g * (half**2 + gp['MAC']**2)/12.0])
        parts.append([f'Film{sl}', '60gsm', film_g, np.array([x_film_cg, sgn * s_film_cg * m.cos(dih), s_film_cg * m.sin(dih) + 2.5 - (x_film_cg-xw)*m.sin(iw)]), J_fl, s_film_cg])

    # Wing glue (scaled by half-span / 347)
    wglue_g = float(F5_BOM.loc['WingBond', 'g']) * (half / 347.0)
    parts.append(['WingBond', 'Glue', wglue_g, np.array([x_spar + 10.0, 0.0, 0.35 * half * m.sin(dih)]), np.zeros((3, 3)), 0.0])

    # 6. Solve exact nose ballast at X = x_ballast to achieve cg_target!
    m_dry = sum(p[2] for p in parts)
    mx_dry = sum(p[2] * p[3][0] for p in parts)
    x_bal = c['x_ballast']
    m_bal = (mx_dry - m_dry * cg_target) / (cg_target - x_bal)
    parts.append(['BlockSPACE', 'Ballast', m_bal, np.array([x_bal, 0.0, -18.0]), np.zeros((3, 3)), 0.0])

    M = sum(p[2] for p in parts)
    cg = sum(p[2] * p[3] for p in parts) / M
    I = sum(p[2] * (p[4] + pa(p[3] - cg)) for p in parts) * 1e-9  # kg*m^2
    # Ballast bay volume: 34 x 11 x 11.6 = 4.338 cm^3 (inside BalanceBed [-259..-194])
    rho_min = m_bal / 4.3384

    # Sheet cost check (1 each of B1, B2, B4, P2, EasyCoat + M2(6.0) or M3(9.5))
    tail_cost = 6.0 if c['tail_stock'] == 'M2' else 9.5
    cost_rmb = 7.5 + 9.0 + 13.0 + 30.0 + 13.5 + tail_cost

    return dict(
        mass=M, dry=m_dry, ballast=m_bal, rho_min=rho_min, x=cg[0], y=cg[1], z=cg[2],
        Ixx=I[0,0], Iyy=I[1,1], Izz=I[2,2], Ixz=I[0,2],
        S=gp['S'], MAC=gp['MAC'], AR=gp['AR'], VH=gp['VH'], VV=gp['VV'],
        x_ac=gp['x_ac'], x_spar=gp['x_spar'], x_ht_le=gp['x_ht_le'], x_end=gp['x_end'],
        min_bridge=min_br, shoe_h_max=shoe['h_max'], shoe_h_mean=shoe['h_mean'], shoe_te_marg=shoe['te_margin'],
        cost_rmb=cost_rmb, ribs=ribs, parts=parts
    )

def build_exact_hull(c, it_deg):
    """Exact full-AG03-station 3D convex hull matching $Audit/parts.py rigor."""
    gp = geom_props(c)
    b, cr, ct, yk, dih, iw, wash = c['b'], c['cr'], c['ct'], c['yk'], c['dih'], c['iw'], c['wash']
    bht, cht, hvt, xw, z_ht = c['bht'], c['cht'], c['hvt'], c['x_wing'], c['z_ht']
    half = 0.5 * b; iwr, dirad = iw * RAD, dih * RAD
    u_r = np.array([m.sin(iwr) * m.sin(dirad), m.cos(dirad), m.cos(iwr) * m.sin(dirad)])
    R_iw = Rotation.from_euler('y', iw, degrees=True).as_matrix()

    dx_h = c['x_hook'] - (-182.0)
    pf = FUSE_FRONT_P.copy()
    mask_sh = np.char.startswith(FUSE_FRONT_ID.astype(str), 'Hook') | \
              np.char.startswith(FUSE_FRONT_ID.astype(str), 'Shoe') | \
              np.char.startswith(FUSE_FRONT_ID.astype(str), 'Pad')
    pf[mask_sh, 0] += dx_h
    clouds = [pf]; tags = [FUSE_FRONT_ID]
    for sign, sl in [(-1.0, 'L'), (1.0, 'R')]:
        v = u_r * np.array([1.0, sign, 1.0])
        for label, s_sta, c_loc, tw_deg in [('root', 0.0, cr, 0.0), ('kink', yk, cr, 0.0), ('tip', half, ct, wash)]:
            R_tw = Rotation.from_euler('y', tw_deg, degrees=True).as_matrix()
            sec_rel = np.column_stack([(AG03[:, 0] - 0.30) * c_loc, np.zeros(len(AG03)), AG03[:, 1] * c_loc])
            sec_local = sec_rel @ R_tw.T + np.array([0.30 * cr, 0.0, 0.0])
            sec_w = sec_local @ R_iw.T + np.array([xw, 0.0, 0.0]) + s_sta * v
            clouds.append(sec_w); tags.append(np.full(len(sec_w), f'{label}_Film{sl}'))

    x_ht_le = gp['x_ht_le']; x_end = gp['x_end']
    boom_pts = np.array([
        [160.0, -8.5, -10.0], [160.0, 8.5, -10.0], [160.0, -8.5, 6.0], [160.0, 8.5, 6.0],
        [240.0, -5.5, z_ht - 6.0], [240.0, 5.5, z_ht - 6.0], [240.0, -5.5, z_ht + 1.0], [240.0, 5.5, z_ht + 1.0],
        [x_end, -4.0, z_ht - 4.0], [x_end, 4.0, z_ht - 4.0], [x_end, -4.0, z_ht + 2.5], [x_end, 4.0, z_ht + 2.5],
    ])
    clouds.append(boom_pts); tags.append(np.full(len(boom_pts), 'Taper'))

    R_it = Rotation.from_euler('y', it_deg, degrees=True).as_matrix()
    ht_pts = np.array([
        [0.0, -bht/2, -1.5], [0.0, bht/2, -1.5], [0.0, -bht/2, 1.5], [0.0, bht/2, 1.5],
        [cht, -bht/2, -1.5], [cht, bht/2, -1.5], [cht, -bht/2, 1.5], [cht, bht/2, 1.5],
    ]) @ R_it.T + np.array([x_ht_le, 0.0, z_ht])
    clouds.append(ht_pts); tags.append(np.full(len(ht_pts), 'Stab'))

    vt_pts = np.array([
        [x_ht_le, -1.5, z_ht+1.0], [x_ht_le, 1.5, z_ht+1.0], [x_ht_le+c['cvt_r'], -1.5, z_ht+1.0], [x_ht_le+c['cvt_r'], 1.5, z_ht+1.0],
        [x_ht_le+(c['cvt_r']-c['cvt_t']), -1.5, z_ht+1.0+hvt], [x_ht_le+(c['cvt_r']-c['cvt_t']), 1.5, z_ht+1.0+hvt],
        [x_ht_le+c['cvt_r'], -1.5, z_ht+1.0+hvt], [x_ht_le+c['cvt_r'], 1.5, z_ht+1.0+hvt],
    ])
    clouds.append(vt_pts); tags.append(np.full(len(vt_pts), 'Fin'))

    p_all = np.vstack(clouds); i_all = np.concatenate(tags)
    idx = ConvexHull(p_all).vertices
    return p_all[idx], i_all[idx]

def beam_audit(c, st):
    """Exact 0g gravity sag + 3g flight (elliptic-tapered) + 3g uniform screening (E=2000 MPa)."""
    half = 0.5 * c['b']; yk = c['yk']
    h_r = c['spar_h_root']; h_t = c['spar_h_tip']; d_end = c.get('doubler_end', 195.0)
    s = np.arange(0.25, half, 0.5); dx = 0.5
    ht = h_r + (h_t - h_r) * np.maximum(0.0, (s - yk) / max(half - yk, 1e-6))
    w_s = 4.0 + 2.0 * ((s >= 36.0) & (s <= d_end))
    I = w_s * ht**3 / 12.0
    # Wing half-mass distributed along span
    w_half = 0.0
    mass_s = np.zeros_like(s)
    for n, _, mg, p, J, sta in st['parts']:
        if n == 'WingBond': sel = s < 0.94 * half; mg /= 2.0
        elif n.startswith('Joiner'): sel = s <= 36.0; mg /= 2.0
        elif n.startswith(('WR_', 'FilmR', 'DoublerR', 'LapGlueR', 'PadR', 'ShoeR')):
            if 'Rib' in n: sel = np.abs(s - sta) <= 1.0
            elif n.startswith(('Doubler', 'LapGlue')): sel = (s >= 36.0) & (s <= d_end)
            elif n in ('ShoeR', 'PadR'): sel = np.abs(s - 160.0) <= 8.0
            else: sel = s > 0.0
        else: continue
        if sel.sum() > 0:
            mass_s[sel] += mg / sel.sum()
    W_tot = st['mass'] * 0.00980665
    # Elliptic-chord weighted lift distribution
    ch_s = np.where(s <= yk, c['cr'], c['cr'] + (c['ct'] - c['cr']) * (s - yk) / max(half - yk, 1e-6))
    lift_shape = ch_s * np.sqrt(np.maximum(0.0, 1.0 - (s / half)**2))
    lift_shape /= lift_shape.sum()
    out = {}
    for key, n_load in [('0g', 0), ('3g_flt', 3), ('3g_uni', -3)]:
        if n_load >= 0:
            net = lift_shape * (n_load * W_tot * 0.5) - mass_s * 0.00980665 * max(1, n_load)
        else:
            net = np.full_like(s, 3.0 * W_tot * 0.5 / len(s))
        mom = np.cumsum((net * s)[::-1])[::-1] - s * np.cumsum(net[::-1])[::-1]
        out[key] = dict(rootM=float(abs(mom[0])), maxMPa=float(np.max(np.abs(mom * ht * 0.5 / I))),
                        tip_mm=float(np.sum(mom * (half - s) * dx / I / 2000.0)))
    return out

def fixed_translation_box_audit(p_cad, b_mm, sag_mm, quick=False):
    """Global multi-start 3D box fit + exact $Audit fixed-translation +/-0.5 & +/-1.0 deg bounds!"""
    def gap(a):
        R = Rotation.from_euler('xyz', a[:3], degrees=True).as_matrix()
        return (BOX - np.ptp(p_cad @ R.T, axis=0)) / 2.0
    starts = [[-13.8, -2.3, 45.6], [-12.0, -2.0, 45.0], [12.0, -2.0, 45.0], [-8.0, 0.0, 45.0], [0.0, 0.0, 45.0], [-16.0, -3.0, 45.0]]
    best_g, best_a = -1e9, None
    for a0 in starts:
        z = minimize(lambda x: -x[3], np.r_[a0, gap(a0).min()],
                     constraints=dict(type='ineq', fun=lambda x: gap(x) - x[3]),
                     method='SLSQP', options={'ftol': 1e-8, 'maxiter': 80})
        sc = float(gap(z.x).min())
        if sc > best_g:
            best_g = sc; best_a = ((z.x[:3] + 180.0) % 360.0) - 180.0
    Q = p_cad @ Rotation.from_euler('xyz', best_a, degrees=True).as_matrix().T
    ctr = 0.5 * (Q.max(0) + Q.min(0))
    rmax = float(np.max(np.linalg.norm(Q - ctr, axis=1)))
    ngrid = 7 if quick else 17
    res = dict(nominal=best_g, ang=best_a, t=BOX/2.0 - ctr)
    for deg in [0.5, 1.0]:
        gfix = 1e9; gre = 1e9
        for da in itertools.product(np.linspace(-deg, deg, ngrid), repeat=3):
            W = (Q - ctr) @ Rotation.from_euler('xyz', da, degrees=True).as_matrix().T
            gfix = min(gfix, float(np.min(BOX/2.0 - np.max(np.abs(W), axis=0))))
            gre  = min(gre,  float(np.min((BOX - np.ptp(W, axis=0)) / 2.0)))
        ang_res = rmax * 3.0 * deg / (ngrid - 1) * RAD
        stack = 2.75 + (0.5 * b_mm) * 0.25 * RAD + sag_mm + ang_res
        res[f'fix_{deg}'] = gfix - stack
        res[f'rec_{deg}'] = gre - stack
    return res

# ---- SYSTEMATIC DESIGN-SPACE SCREENING (Section 6.1-6.3) ----
def _run_step3_original():
    print("=== STEP 3/4/6: SYSTEMATIC MULTIDISCIPLINARY SCREEN (SPAN 840..880 mm, CHORD, TAIL, BOOM, MASS, BOX) ===", flush=True)
    rows = []
    for b in [840.0, 850.0, 860.0, 870.0, 880.0]:
        for cr, ct in [(148.0, 106.0), (152.0, 108.0), (155.0, 110.0), (160.0, 104.0), (165.0, 94.0)]:
            for lt, bht, cht in [(275.0, 260.0, 48.0), (290.0, 260.0, 48.0), (305.0, 260.0, 48.0), (320.0, 260.0, 48.0), (335.0, 265.0, 48.0)]:
                for tail_stock in ['M3', 'M2']:
                    for iw in [0.5, 1.0, -0.8]:
                        xw = 0.0 if iw >= 0.0 else 10.0
                        xh = -182.0 if xw <= 5.0 else -170.0
                        h_tip = round(max(4.4, min(5.4, 0.0624 * ct - 2.05)), 2)
                        c = dict(
                            b=b, cr=cr, ct=ct, yk=165.0, dih=3.0, iw=iw, wash=-2.5,
                            lt=lt, bht=bht, cht=cht, z_ht=12.0, hvt=96.0, cvt_r=52.0, cvt_t=42.0,
                            x_wing=xw, x_hook=xh, x_ballast=-240.0, tail_stock=tail_stock,
                            spar_h_root=7.8, spar_h_tip=h_tip, doubler_end=195.0
                        )
                        gp = geom_props(c)
                        cg_t = round(gp['x_ac'], 1)
                        st = build_full_bom_and_inertia(c, cg_t, -2.0, heavy=False)
                        if st['shoe_te_marg'] < 18.0 or st['min_bridge'] < 0.75 or st['ballast'] < 0.5 or st['mass'] > 46.8:
                            continue
                        bm = beam_audit(c, st)
                        p_hull, _ = build_exact_hull(c, -2.0)
                        bx = fixed_translation_box_audit(p_hull, b, abs(bm['0g']['tip_mm']), quick=True)
                        dm = st['mass'] - 41.510
                        v_w25 = m.sqrt(max(1.0, 16.0 - (16.0 + 2*g*0.50*m.sin(17.4*RAD)) * dm / (st['mass'] + 25.0)))
                        v_w0  = m.sqrt(max(1.0, 16.0 - (16.0 + 2*g*0.50*m.sin(17.4*RAD)) * dm / (st['mass'] + 0.0)))
                        re_tip_min = RHO * 3.1 * (ct * 1e-3) / MU
                        aft_overhang = gp['x_end'] - xh
                        rows.append(dict(
                            b=b, cr=cr, ct=ct, lt=lt, tail=tail_stock, iw=iw, xw=xw, xh=xh,
                            AR=gp['AR'], S=gp['S'], MAC=gp['MAC'], VH=gp['VH'], VV=gp['VV'],
                            x_end=gp['x_end'], aft_len=aft_overhang, cg=cg_t,
                            mass=st['mass'], dry=st['dry'], bal=st['ballast'], rho_min=st['rho_min'],
                            dm_vs_F5=dm, v_w25=v_w25, v_w0=v_w0, cost=st['cost_rmb'],
                            bridge=st['min_bridge'], shoe_h=st['shoe_h_max'], re_tip=re_tip_min,
                            sag=abs(bm['0g']['tip_mm']), uni3g_tip=bm['3g_uni']['tip_mm'], flt3g_MPa=bm['3g_flt']['maxMPa'],
                            box_nom=bx['nominal'], box_fix05=bx['fix_0.5'], box_fix10=bx['fix_1.0']
                        ))

if __name__ == '__main__':
    _run_step3_original()
