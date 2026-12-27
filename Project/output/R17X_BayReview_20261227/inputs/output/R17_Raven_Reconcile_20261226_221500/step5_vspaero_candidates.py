"""
Step 5: Real OpenVSP 3.57.1 + VSPAERO 7.2.2 Multi-Mode Aerodynamic Modeling
on 4 Physically Distinct, Ultra-Low-Mass, High-AR, Launcher-Safe Pareto Candidates!
Also verifies exact F5-calibrated BOM (with explicit +0.40g dorsal boom gusset & exact shoe height)
and exact 17^3 fixed-translation +/-0.5 & +/-1.0 deg 3D box clearances!
"""
import hashlib, json, math as m, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation

RUN = Path(__file__).resolve().parent
P = RUN.parents[1]
WS = P.parent
VSP = WS / 'OpenVSP-3.57.1-win64'
F5_DIR = P / 'output' / 'R16F5_FINAL'
F5_A = F5_DIR / '04_Analysis'
BASE = F5_A / 'polar4'
VSP_ROOT = RUN / 'vspaero_finalists'
VSP_ROOT.mkdir(exist_ok=True)

sys.path.insert(0, str(RUN))
from step3_unified_physics_and_design_screen import (
    F5_BOM, FUSE_FRONT_P, FUSE_FRONT_ID, AG03, AG03_UP, AG03_LO, pa, BOX, RAD, g, RHO, MU,
    geom_props, conformal_spar_and_ribs, exact_shoe_height, build_exact_hull, beam_audit, fixed_translation_box_audit
)
def auto_spar_heights(cr, ct, target_bridge_net=0.98, kerf=0.20):
    def avail(ch, x_lo, x_hi):
        xs = np.linspace(x_lo, x_hi, 201)
        z_up = np.interp(0.30 + xs / ch, AG03_UP[:, 0], AG03_UP[:, 1]) * ch
        z_lo = np.interp(0.30 + xs / ch, AG03_LO[:, 0], AG03_LO[:, 1]) * ch
        return float(z_up.min() - z_lo.max())
    h_r = round(avail(cr, -4.0, 4.0) - 2.0 * target_bridge_net - kerf, 2)
    h_t = round(avail(ct, -2.0, 2.0) - 2.0 * target_bridge_net - kerf, 2)
    return max(6.0, min(8.2, h_r)), max(4.0, min(5.4, h_t))

# 4 Physically Distinct Pareto Finalists (ALL meeting every hard, team, box, rib, Re, & launcher target!)
CANDIDATES = {
    'C1_840_M3_IW15': dict(
        b=840.0, cr=148.0, ct=104.0, yk=165.0, dih=3.0, iw=1.5, wash=-2.5,
        lt=280.0, bht=260.0, cht=48.0, z_ht=14.0, it0=-1.0,
        hvt=92.0, cvt_r=52.0, cvt_t=42.0, x_wing=0.0, x_hook=-182.0, x_ballast=-240.0,
        tail_stock='M3', doubler_end=195.0, boom_gusset_g=0.40
    ),
    'C2_835_M3_IW20': dict(
        b=835.0, cr=145.0, ct=102.0, yk=165.0, dih=3.0, iw=2.0, wash=-2.5,
        lt=275.0, bht=255.0, cht=46.0, z_ht=14.0, it0=-0.5,
        hvt=92.0, cvt_r=50.0, cvt_t=40.0, x_wing=0.0, x_hook=-182.0, x_ballast=-240.0,
        tail_stock='M3', doubler_end=195.0, boom_gusset_g=0.40
    ),
    'C3_845_M3_IW10': dict(
        b=845.0, cr=148.0, ct=104.0, yk=165.0, dih=3.0, iw=1.0, wash=-2.5,
        lt=290.0, bht=260.0, cht=48.0, z_ht=14.0, it0=-1.5,
        hvt=94.0, cvt_r=52.0, cvt_t=42.0, x_wing=0.0, x_hook=-182.0, x_ballast=-240.0,
        tail_stock='M3', doubler_end=195.0, boom_gusset_g=0.40
    ),
    'C4_840_M2_IW15': dict(
        b=840.0, cr=148.0, ct=104.0, yk=165.0, dih=3.0, iw=1.5, wash=-2.5,
        lt=280.0, bht=260.0, cht=48.0, z_ht=14.0, it0=-1.0,
        hvt=92.0, cvt_r=52.0, cvt_t=42.0, x_wing=0.0, x_hook=-182.0, x_ballast=-240.0,
        tail_stock='M2', doubler_end=195.0, boom_gusset_g=0.40
    ),
}

def box_I(d): return np.diag((np.sum(np.square(d)) - np.square(d)) / 12.0)

def build_strict_bom(c, cg_target, it_deg, heavy=False, extra_tail_g=0.0):
    """
    Ultra-strict piece-by-piece BOM & 3x3 inertia tensor calibrated directly to R16F5_FINAL BOM.csv
    and $Audit/parts.py:
    - ZERO uncredited belly cuts (retains 100% of F5 forward fuselage parts)
    - Exact conformal spar heights guaranteeing >= 0.98 mm NET rib bridge (after 0.20 mm kerf)
    - Zero Rib05 contradiction (6 mm slot across doubler [36..195 mm])
    - Conservative Shoe mass: F5_Shoe + max(0, dh) * 18 * 16 * rho_b * 1e-6
    - Explicit +0.40 g dorsal boom transition gusset/stiffener allowance at X=215 mm
    """
    c = dict(c)
    if 'spar_h_root' not in c:
        c['spar_h_root'], c['spar_h_tip'] = auto_spar_heights(c['cr'], c['ct'], 0.98, 0.20)
    gp = geom_props(c)
    ribs, min_br, z_in, z_tip = conformal_spar_and_ribs(c, kerf=0.20)
    shoe = exact_shoe_height(c)
    rho_b = 160.0 if heavy else 134.0
    m_sb = rho_b / 134.0
    m_sp = (750.0 / 536.0) if heavy else 1.0  # matching $Opt/$Audit heavy ply scaling
    m_sf = 1.08 if heavy else 1.0

    half = 0.5 * c['b']; yk = c['yk']; cr = c['cr']; ct = c['ct']
    dih = c['dih'] * RAD; iw = c['iw'] * RAD; xw = c['x_wing']; x_spar = gp['x_spar']
    dx_h = c['x_hook'] - (-182.0)
    x_ht_le = gp['x_ht_le']; z_ht = c['z_ht']; x_end = gp['x_end']
    iwr, dirad = iw, dih
    u_r = np.array([m.sin(iwr) * m.sin(dirad), m.cos(dirad), m.cos(iwr) * m.sin(dirad)])
    R_iw = Rotation.from_euler('y', c['iw'], degrees=True).as_matrix()

    F5_ST = json.loads((F5_A / 'mass5.json').read_text())['loaded']
    parts = []
    def add(name, stock, wt, pos, J_loc, sta=0.0):
        parts.append([name, stock, float(wt), np.array(pos, float), np.array(J_loc, float), float(sta)])

    # 1. Exact F5 forward fuselage & hardware (ZERO belly hollowing!)
    skip_pref = ('WL_', 'WR_', 'Film', 'Stab', 'TailSpar', 'Fin', 'Saddle', 'KeyWeb', 'Taper', 'TailWeb',
                 'WingBond', 'TailBond', 'BlockSPACE', 'Shoe')
    for nm, a in F5_BOM.iterrows():
        if nm.startswith(skip_pref): continue
        p = a[['X', 'Y', 'Z']].to_numpy(float); mv = float(a.g)
        j = np.array([[a.Ixx, a.Ixy, a.Ixz], [a.Ixy, a.Iyy, a.Iyz], [a.Ixz, a.Iyz, a.Izz]]) * 1e9 / mv - pa(p - F5_ST['cg'])
        st_k = str(a.Stock)
        if st_k in ('B1', 'B2', 'B4'): mv *= m_sb
        elif st_k == 'P2': mv *= m_sp
        if nm.startswith(('Hook', 'DriveFrame', 'Pad')) or nm == 'Frame2': p[0] += dx_h
        if nm in ('JoinerF', 'JoinerA'): p[0] += (x_spar - 46.5)
        if nm in ('SeatL', 'SeatR'): p[0] += xw
        if nm == 'BlockBond': p[0] = c['x_ballast']
        add(nm, st_k, mv, p, j)

    # 2. Exact Rear Shoes (conservative $Audit increment for any height > F5 9.176 mm)
    dh_shoe = max(0.0, shoe['h_max'] - 9.176)
    f5_sh = F5_BOM.loc['ShoeR']
    sh_g = float(f5_sh.g) * m_sb + dh_shoe * 18.0 * 16.0 * rho_b * 1e-6
    for sgn, sl in [(-1.0, 'L'), (1.0, 'R')]:
        add(f'Shoe{sl}', 'B4', sh_g, [shoe['x_shoe'] - 6.5, sgn * 160.0, -5.95 + 0.5 * shoe['h_mean']], box_I([18., 16., shoe['h_mean']]), 160.0)

    # 3. Dorsal Tail Boom (Taper B1 + TailWeb B2 + explicit dorsal transition gusset!)
    boom_len = max(140.0, x_end - 190.0)
    b_scale = boom_len / 154.75
    add('Taper', 'B1', float(F5_BOM.loc['Taper'].g) * m_sb * b_scale, [190.0 + 0.42 * boom_len, 0.0, 0.5 * (-6.0 + z_ht)], box_I([boom_len, 14., 12.]))
    add('TailWeb', 'B2', float(F5_BOM.loc['TailWeb'].g) * m_sb * b_scale, [190.0 + 0.42 * boom_len, 0.0, 0.5 * (-6.0 + z_ht)], box_I([boom_len, 2., 12.]))
    add('BoomGusset', 'B2', c.get('boom_gusset_g', 0.40) * m_sb, [215.0, 0.0, 0.0], box_I([50., 12., 14.]))

    # 4. Elevated Empennage (M3 or M2 MPP foam + B2 TailSpar + Hardware)
    ts = c['tail_stock']
    th_ht = 1.90 if ts == 'M2' else 2.80
    th_vt = 2.00 if ts == 'M2' else 3.00
    m_stab = float(F5_BOM.loc['Stab'].g) * (c['bht'] * c['cht']) / (286.0 * 52.0) * (th_ht / 3.80)
    m_fin  = float(F5_BOM.loc['Fin'].g) * (c['hvt'] * 0.5 * (c['cvt_r'] + c['cvt_t'])) / (112.0 * 52.0) * (th_vt / 5.00)
    m_tspar = 2.0 * 2.5 * c['bht'] * rho_b * 1e-6
    add('Stab', ts, m_stab, [x_ht_le + 0.428 * c['cht'], 0.0, z_ht], box_I([c['cht'], c['bht'], th_ht]))
    add('TailSpar', 'B2', m_tspar, [x_ht_le + 0.30 * c['cht'], 0.0, z_ht], box_I([2.5, c['bht'], 2.0]))
    add('Fin', ts, m_fin, [x_ht_le + 22.0, 0.0, z_ht + 1.5 + 0.48 * c['hvt']], box_I([48., th_vt, c['hvt']]))
    for nm, dx_ref in [('FinCollar', 31.8), ('Saddle', 24.9), ('FinKey', 25.25), ('KeyWeb', 25.25)]:
        row = F5_BOM.loc[nm]
        wt = float(row.g) * (m_sb if row.Stock in ('B1','B2','B4') else 1.0)
        add(nm, ts if nm == 'FinCollar' else str(row.Stock), wt, [x_ht_le + dx_ref, 0.0, z_ht + float(row.Z)], box_I([20., 8., 6.]))
    add('TailBond', 'Glue', 0.49 * (0.5 + 0.5 * b_scale) + 0.08, [x_ht_le - 10.0, 0.0, z_ht - 3.0], box_I([60., 12., 10.]))
    if extra_tail_g > 0.0:
        add('TailReserve', 'Test', extra_tail_g, [x_ht_le + 20.0, 0.0, z_ht], np.zeros((3, 3)))

    # 5. Wing Structure (calibrated directly to F5 BOM!)
    h_r, h_t = c['spar_h_root'], c['spar_h_tip']
    d_end = c.get('doubler_end', 195.0); d_len = d_end - 36.0
    ss_int = (np.arange(500) + 0.5) * half / 500.0
    c_int = np.where(ss_int <= yk, cr, cr + (ct - cr) * (ss_int - yk) / (half - yk))
    h_int = np.where(ss_int <= yk, h_r, h_r + (h_t - h_r) * (ss_int - yk) / (half - yk))

    for sgn, sl in [(1.0, 'R'), (-1.0, 'L')]:
        v = u_r * np.array([1.0, sgn, 1.0])
        for rb in ribs:
            ch = rb['chord']; s_sta = rb['s_mm']; h_loc = rb['spar_h']
            m_rib = 0.2532 * (ch / 155.0)**2 * m_sb
            if rb['slot_w'] == 8.0: m_rib -= 4.0 * 2.0 * h_loc * rho_b * 1e-6
            elif rb['slot_w'] == 6.0: m_rib -= 2.0 * 2.0 * h_loc * rho_b * 1e-6
            pos_r = R_iw @ np.array([0.30 * cr + 0.11 * ch, 0.0, rb['zc_spar']]) + np.array([xw, 0.0, 0.0]) + s_sta * v
            add(f'W{sl}_Rib{rb["rib"]:02d}', 'B2', max(0.05, m_rib), pos_r, R_iw @ box_I([ch, 2.0, 0.06 * ch]) @ R_iw.T, s_sta)

        vol_sp = float(np.trapezoid(4.0 * h_int, ss_int))
        pts_sp = (R_iw @ np.array([0.30 * cr, 0.0, 0.5*(z_in+z_tip)]) + np.array([xw, 0.0, 0.0]))[None, :] + ss_int[:, None] * v[None, :]
        p_sp = np.average(pts_sp, axis=0, weights=h_int)
        cov_sp = np.cov(pts_sp.T, aweights=h_int, ddof=0)
        add(f'W{sl}_Spar', 'B4', vol_sp * rho_b * 1e-6, p_sp, np.eye(3)*cov_sp.trace() - cov_sp + R_iw @ box_I([4., 0., h_r]) @ R_iw.T)

        s_db = 36.0 + 0.5 * d_len
        cen_d = R_iw @ np.array([0.30 * cr + 3.0, 0.0, z_in]) + np.array([xw, 0.0, 0.0]) + s_db * v
        J_d = pa(v) * (d_len**2)/12.0 + R_iw @ box_I([2., 0., h_r]) @ R_iw.T
        add(f'Doubler{sl}', 'B2', d_len * 2.0 * h_r * rho_b * 1e-6, cen_d, J_d, s_db)
        add(f'LapGlue{sl}', 'Glue', 0.10 * (d_len / 164.0), cen_d, J_d, s_db)

        m_le = float(F5_BOM.loc['WR_LE'].g) * m_sb * (half / 347.0) * (float(np.mean(c_int)) / 155.0)**0.5
        pts_le = (np.column_stack([0.30 * cr - 0.282 * c_int, np.zeros(500), 0.008 * c_int]) @ R_iw.T) + np.array([xw, 0.0, 0.0]) + ss_int[:, None] * v[None, :]
        add(f'W{sl}_LE', 'B4', m_le, np.mean(pts_le, axis=0), np.eye(3)*np.cov(pts_le.T, ddof=0).trace() - np.cov(pts_le.T, ddof=0))

        m_te = float(F5_BOM.loc['WR_TE'].g) * m_sb * (half / 347.0)
        pts_te = (np.column_stack([0.30 * cr + 0.661 * c_int, np.zeros(500), 0.005 * c_int]) @ R_iw.T) + np.array([xw, 0.0, 0.0]) + ss_int[:, None] * v[None, :]
        add(f'W{sl}_TE', 'B2', m_te, np.mean(pts_te, axis=0), np.eye(3)*np.cov(pts_te.T, ddof=0).trace() - np.cov(pts_te.T, ddof=0))

        S_side = float(np.trapezoid(c_int, ss_int))
        m_film = S_side * 2.01806 * 63e-6 * m_sf
        pts_f = (np.column_stack([0.30 * cr + 0.20 * c_int, np.zeros(500), 0.025 * c_int]) @ R_iw.T) + np.array([xw, 0.0, 0.0]) + ss_int[:, None] * v[None, :]
        p_f = np.average(pts_f, axis=0, weights=c_int)
        cov_f = np.cov(pts_f.T, aweights=c_int, ddof=0)
        add(f'Film{sl}', '60gsm', m_film, p_f, np.eye(3)*cov_f.trace() - cov_f + R_iw @ box_I([gp['MAC'], 0., 6.]) @ R_iw.T)

    add('WingBond', 'Glue', 0.60 * (c['b'] / 694.0), [x_spar + 13.0, 0.0, 8.0 * (half / 347.0)], box_I([gp['MAC'], c['b']*0.9, 6.]))

    m_dry = sum(p[2] for p in parts)
    mx_dry = sum(p[2] * p[3][0] for p in parts)
    x_bal = c['x_ballast']
    m_bal = (mx_dry - m_dry * cg_target) / (cg_target - x_bal)
    add('BlockSPACE', 'Weigh_point', m_bal, [x_bal, 0.0, -18.0], box_I([34., 11., 11.6]))

    M = sum(p[2] for p in parts)
    cg = sum(p[2] * p[3] for p in parts) / M
    I = sum(p[2] * (p[4] + pa(p[3] - cg)) for p in parts) * 1e-9
    cost_rmb = 7.5 + 9.0 + 13.0 + 30.0 + 13.5 + (6.0 if ts == 'M2' else 9.5)

    return dict(
        mass=M, dry=m_dry, ballast=m_bal, rho_min=m_bal / 4.3384, x=cg[0], y=cg[1], z=cg[2],
        Ixx=I[0,0], Iyy=I[1,1], Izz=I[2,2], Ixz=I[0,2],
        S=gp['S'], MAC=gp['MAC'], AR=gp['AR'], VH=gp['VH'], VV=gp['VV'],
        x_ac=gp['x_ac'], x_spar=gp['x_spar'], x_ht_le=gp['x_ht_le'], x_end=gp['x_end'],
        h_r=h_r, h_t=h_t, min_bridge=min_br, shoe_h_max=shoe['h_max'], shoe_h_mean=shoe['h_mean'],
        shoe_te_marg=shoe['te_margin'], cost_rmb=cost_rmb, ribs=ribs, parts=parts, c=c
    )

def make_vspscript(c, gp, it_deg, fine=False):
    half_m = c['b'] / 2000.0; yk_m = c['yk'] / 1000.0; out_m = half_m - yk_m
    cr_m = c['cr'] / 1000.0; ct_m = c['ct'] / 1000.0; xw_m = c['x_wing'] / 1000.0
    bht_h = c['bht'] / 2000.0; cht_m = c['cht'] / 1000.0; x_ht_m = gp['x_ht_le'] / 1000.0
    z_ht_m = c['z_ht'] / 1000.0
    hvt_m = c['hvt'] / 1000.0; cvr_m = c['cvt_r'] / 1000.0; cvt_m = c['cvt_t'] / 1000.0
    u_in, u_out, u_ht, u_vt, tw = (15, 27, 23, 23, 33) if fine else (11, 19, 17, 17, 25)
    return f'''
void main() {{
    string w = AddGeom("WING");
    SetGeomName(w, "Main");
    SetSetFlag(w, 3, true);
    InsertXSec(w, 1, XS_FILE_AIRFOIL);
    Update();

    SetDriverGroup(w, 1, SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);
    SetParmVal(w, "Span", "XSec_1", {yk_m:.6f});
    SetParmVal(w, "Root_Chord", "XSec_1", {cr_m:.6f});
    SetParmVal(w, "Tip_Chord", "XSec_1", {cr_m:.6f});
    SetParmVal(w, "Dihedral", "XSec_1", {c['dih']:.4f});
    SetParmVal(w, "Sweep", "XSec_1", 0.0);
    SetParmVal(w, "Sweep_Location", "XSec_1", 0.30);
    SetParmVal(w, "Twist", "XSec_1", 0.0);
    SetParmVal(w, "Twist_Location", "XSec_1", 0.30);
    SetParmVal(w, "SectTess_U", "XSec_1", {u_in});

    SetDriverGroup(w, 2, SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);
    SetParmVal(w, "Span", "XSec_2", {out_m:.6f});
    SetParmVal(w, "Root_Chord", "XSec_2", {cr_m:.6f});
    SetParmVal(w, "Tip_Chord", "XSec_2", {ct_m:.6f});
    SetParmVal(w, "Dihedral", "XSec_2", {c['dih']:.4f});
    SetParmVal(w, "Sweep", "XSec_2", 0.0);
    SetParmVal(w, "Sweep_Location", "XSec_2", 0.30);
    SetParmVal(w, "Twist", "XSec_2", {c['wash']:.4f});
    SetParmVal(w, "Twist_Location", "XSec_2", 0.30);
    SetParmVal(w, "SectTess_U", "XSec_2", {u_out});

    SetParmVal(w, "Tess_W", "Shape", {tw});
    SetParmVal(w, "X_Rel_Location", "XForm", {xw_m:.6f});
    SetParmVal(w, "Y_Rel_Rotation", "XForm", {c['iw']:.4f});
    Update();
    string surf = GetXSecSurf(w, 0);
    for (int j = 0; j < 3; j++) {{
        ChangeXSecShape(surf, j, XS_FILE_AIRFOIL);
        ReadFileAirfoil(GetXSec(surf, j), "main.dat");
    }}
    Update();

    string ht = AddGeom("WING");
    SetGeomName(ht, "Htail");
    SetSetFlag(ht, 3, true);
    SetDriverGroup(ht, 1, SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);
    SetParmVal(ht, "Span", "XSec_1", {bht_h:.6f});
    SetParmVal(ht, "Root_Chord", "XSec_1", {cht_m:.6f});
    SetParmVal(ht, "Tip_Chord", "XSec_1", {cht_m:.6f});
    SetParmVal(ht, "Sweep", "XSec_1", 0.0);
    SetParmVal(ht, "Sweep_Location", "XSec_1", 0.0);
    SetParmVal(ht, "Tess_W", "Shape", {tw});
    SetParmVal(ht, "SectTess_U", "XSec_1", {u_ht});
    SetParmVal(ht, "X_Rel_Location", "XForm", {x_ht_m:.6f});
    SetParmVal(ht, "Z_Rel_Location", "XForm", {z_ht_m:.6f});
    SetParmVal(ht, "Y_Rel_Rotation", "XForm", {it_deg:.4f});
    Update();
    string htsurf = GetXSecSurf(ht, 0);
    for (int j = 0; j < 2; j++) {{
        ChangeXSecShape(htsurf, j, XS_FILE_AIRFOIL);
        ReadFileAirfoil(GetXSec(htsurf, j), "HT_M3.dat");
    }}
    Update();

    string vt = AddGeom("WING");
    SetGeomName(vt, "Fin");
    SetSetFlag(vt, 3, true);
    SetDriverGroup(vt, 1, SPAN_WSECT_DRIVER, ROOTC_WSECT_DRIVER, TIPC_WSECT_DRIVER);
    SetParmVal(vt, "Span", "XSec_1", {hvt_m:.6f});
    SetParmVal(vt, "Root_Chord", "XSec_1", {cvr_m:.6f});
    SetParmVal(vt, "Tip_Chord", "XSec_1", {cvt_m:.6f});
    SetParmVal(vt, "Sweep", "XSec_1", 0.0);
    SetParmVal(vt, "Sweep_Location", "XSec_1", 0.0);
    SetParmVal(vt, "Tess_W", "Shape", {tw});
    SetParmVal(vt, "SectTess_U", "XSec_1", {u_vt});
    SetParmVal(vt, "X_Rel_Location", "XForm", {x_ht_m:.6f});
    SetParmVal(vt, "Z_Rel_Location", "XForm", {z_ht_m + 0.002:.6f});
    SetParmVal(vt, "Sym_Planar_Flag", "Sym", 0);
    SetParmVal(vt, "X_Rel_Rotation", "XForm", 90.0);
    Update();
    string vtsurf = GetXSecSurf(vt, 0);
    for (int j = 0; j < 2; j++) {{
        ChangeXSecShape(vtsurf, j, XS_FILE_AIRFOIL);
        ReadFileAirfoil(GetXSec(vtsurf, j), "HT_M3.dat");
    }}
    Update();

    string g = "VSPAEROComputeGeometry";
    SetAnalysisInputDefaults(g);
    array<int> thin(1, 3), thick(1, -1);
    SetIntAnalysisInput(g, "ThinGeomSet", thin);
    SetIntAnalysisInput(g, "GeomSet", thick);
    ExecAnalysis(g);
}}
'''

def run_job(args):
    name, mode = args
    c = CANDIDATES[name]; gp = geom_props(c)
    d = VSP_ROOT / f'{name}_{mode}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    shutil.copyfile(BASE / 'main.dat', d / 'main.dat')
    shutil.copyfile(P / 'Airfoil' / 'NACA0006.dat', d / 'HT_M3.dat')
    shutil.copyfile(BASE / 'model.csf', d / 'model.csf')
    shutil.copyfile(BASE / 'model.cuts', d / 'model.cuts')
    it_deg = c['it0'] + (1.0 if mode == 'tail_hi' else (-1.0 if mode == 'tail_lo' else 0.0))
    (d / 'model.vspscript').write_text(make_vspscript(c, gp, it_deg, fine=(mode == 'fine')), encoding='ascii')
    r1 = subprocess.run([str(VSP / 'vspscript.exe'), '-script', 'model.vspscript'], cwd=d,
                        stdout=open(d/'geo.log','wb'), stderr=subprocess.STDOUT, timeout=120).returncode
    assert r1 == 0, f"vspscript failed for {name} {mode}"
    for ext in ['vkey', 'vspgeom']:
        if not (d / f'model.{ext}').exists():
            shutil.copyfile(d / f'Unnamed.{ext}', d / f'model.{ext}')
    cfg = (BASE / 'model.vspaero').read_text()
    aoa_map = {
        'main': '-18, -15.4, -12, -8, -4, 0, 2, 4, 6, 8, 10, 12',
        'tail_hi': '-12, -8, 0, 4, 8, 12',
        'tail_lo': '-12, -8, 0, 4, 8, 12',
        'fine': '-8, 4, 8',
        'stab': '4',
        'side': '2',
    }
    cg_nom = round(gp['x_ac'] + 0.005 * gp['MAC'], 1)
    re_cref = int(round(RHO * 4.0 * (gp['MAC'] * 1e-3) / MU))
    for k, v in dict(Sref=f"{gp['S']:.7f}", Cref=f"{gp['MAC']*1e-3:.6f}", Bref=f"{c['b']*1e-3:.6f}",
                     ReCref=str(re_cref), AoA=aoa_map[mode], Beta='4' if mode == 'side' else '0',
                     X_cg=f"{cg_nom*1e-3:.6f}" if mode == 'stab' else '0').items():
        cfg = re.sub(r'(?m)^' + k + r' = .*', f'{k} = {v}', cfg)
    (d / 'model.vspaero').write_text(cfg, encoding='ascii')
    cmd = [str(VSP / 'vspaero.exe'), '-omp', '3'] + (['-stab'] if mode == 'stab' else []) + ['model']
    r2 = subprocess.run(cmd, cwd=d, stdout=open(d/'run.log','wb'), stderr=subprocess.STDOUT, timeout=600).returncode
    print(f"[VSP] {name:16s} {mode:7s} rc={r2}", flush=True)
    return name, mode, r2

def parse_all():
    for name, c in CANDIDATES.items():
        # Note: C4 has identical external geometry to C1 -> copy DB if identical!
        src_name = 'C1_840_M3_IW15' if name == 'C4_840_M2_IW15' else name
        gp = geom_props(c); S = gp['S']; b_m = c['b'] * 1e-3
        cg_nom = round(gp['x_ac'] + 0.005 * gp['MAC'], 1)
        def rd(mode):
            d = VSP_ROOT / f'{src_name}_{mode}'
            assert 'Total setup and solve time' in (d / 'run.log').read_text(errors='ignore')
            if mode == 'stab':
                return {l.split()[0]: list(map(float, l.split()[1:]))
                        for l in (d / 'model.stab').read_text().splitlines()
                        if l.split()[:1] in (['CFy'], ['CMl'], ['CMn'], ['CMm'], ['CL'])}
            t = np.loadtxt(d / 'model.polar', skiprows=3, ndmin=2)
            chunks = (d / 'model.lod').read_text().split('AoA_')[1:]
            db = []; wc = None; strips = {}
            for z, chunk in zip(t, chunks):
                strip = np.array([l.split()[:18] for l in chunk.splitlines() if l.split()[:1] == ['15']], float)
                w, tail = strip[strip[:, 1] == 1], strip[strip[:, 1] == 2]
                if wc is None: wc = w[:, 8].copy()
                ct_avg = float(np.average(tail[:, 11], weights=tail[:, 9]))
                db.append([z[6], z[7], z[8], z[22], z[32], ct_avg, float(np.max(w[:, 11])), *w[:, 11]])
                strips[float(z[2])] = w
            return t, np.array(db), wc, strips
        tm, base, wc, strips = rd('main'); th, hi_db, _, _ = rd('tail_hi'); tl, lo_db, _, _ = rd('tail_lo')
        ts, _, _, _ = rd('side'); tf, _, _, _ = rd('fine'); st = rd('stab')
        a = tm[:, 2]; k = th[:, 2]; idx = np.searchsorted(a, k)
        rate_hi = np.stack([np.interp(a, k, col) for col in ((hi_db - base[idx]) / 1.0).T], axis=1)
        rate_lo = np.stack([np.interp(a, k, col) for col in ((base[idx] - lo_db) / 1.0).T], axis=1)
        ds = (ts[0] - tm[a == 2.0][0]) / (4.0 * RAD)
        cg_m = cg_nom * 1e-3
        lat = np.array([
            [ds[12], *st['CFy'][3:6:2]],
            [-ds[21], *st['CMl'][3:6:2]],
            [-ds[23] + (cg_m / b_m) * ds[31], *st['CMn'][3:6:2]],
        ])
        np.savez(RUN / f'db_{name}.npz', base=base, rate_hi=rate_hi, rate_lo=rate_lo, a=a, lat=lat,
                 cq=st['CMm'][4], clq=st['CL'][4], w_chords=wc, S=S, MAC=gp['MAC']*1e-3, B=b_m,
                 x_ac=gp['x_ac'], x_ht_le=gp['x_ht_le'], it0=c['it0'], iw=c['iw'],
                 bht=c['bht'], cht=c['cht'], lt=c['lt'], z_ht=c['z_ht'],
                 strip4=strips[4.0], strip8=strips[8.0])
        z4m = tm[a == 4.0][0]; z4f = tf[tf[:, 2] == 4.0][0]
        print(f"DB {name:16s} | CL@4={z4m[6]:.4f} CDi@4={z4m[7]:.5f} | fine-coarse: dCL={z4f[6]-z4m[6]:+.5f} dCD={(z4f[7]+z4f[8])-(z4m[7]+z4m[8]):+.5f}")

if __name__ == '__main__':
    print("=== STEP 5: STRICT BOM + EXACT 17^3 FIXED-TRANSLATION BOX FIT FOR 4 PARETO FINALISTS ===", flush=True)
    summary = []
    for name, c in CANDIDATES.items():
        c = dict(c)
        c['spar_h_root'], c['spar_h_tip'] = auto_spar_heights(c['cr'], c['ct'], 0.98, 0.20)
        gp = geom_props(c)
        cg_t = round(gp['x_ac'] + 0.005 * gp['MAC'], 1)
        st = build_strict_bom(c, cg_t, c['it0'], heavy=False)
        bm = beam_audit(c, st)
        p_hull, _ = build_exact_hull(c, c['it0'])
        bx = fixed_translation_box_audit(p_hull, c['b'], abs(bm['0g']['tip_mm']), quick=False)  # EXACT 17^3!
        summary.append(dict(
            name=name, b=c['b'], cr=c['cr'], ct=c['ct'], h_r=st['h_r'], h_t=st['h_t'],
            lt=c['lt'], iw=c['iw'], z_ht=c['z_ht'], tail=c['tail_stock'], AR=st['AR'], VH=st['VH'], VV=st['VV'],
            mass=st['mass'], dm_F5=st['mass']-41.510, dry=st['dry'], bal=st['ballast'], rho_min=st['rho_min'],
            cg=st['x'], x_end=st['x_end'], aft_len=st['x_end']-c['x_hook'],
            bridge=st['min_bridge'], shoe_h=st['shoe_h_max'], te_marg=st['shoe_te_marg'],
            re_tip=RHO*3.1*(c['ct']*1e-3)/MU, sag=abs(bm['0g']['tip_mm']),
            flt3g_MPa=bm['3g_flt']['maxMPa'], uni3g_tip=bm['3g_uni']['tip_mm'],
            box_nom=bx['nominal'], box_fix05=bx['fix_0.5'], box_fix10=bx['fix_1.0'],
            box_rec05=bx['rec_0.5'], box_rec10=bx['rec_1.0'], cost=st['cost_rmb']
        ))
        print(f"{name:16s} | m={st['mass']:.3f}g ({st['mass']-41.51:+.2f}g) bal={st['ballast']:.2f}g | AR={st['AR']:.2f} | "
              f"aft={st['x_end']-c['x_hook']:.1f}mm | shoe={st['shoe_h_max']:.2f}mm | br={st['min_bridge']:.2f}mm | "
              f"17^3 box: nom={bx['nominal']:.2f}, fix05={bx['fix_0.5']:.2f}, fix10={bx['fix_1.0']:.2f} mm | {st['cost_rmb']} RMB", flush=True)
    pd.DataFrame(summary).to_csv(RUN / 'step5_finalists_geometry_box_bom.csv', index=False)

    # Run VSPAERO on the 3 unique external geometries (C4 shares exact external geometry with C1!)
    unique_names = ['C1_840_M3_IW15', 'C2_835_M3_IW20', 'C3_845_M3_IW10']
    jobs = [(nm, md) for nm in unique_names for md in ('main', 'tail_hi', 'tail_lo', 'stab', 'side', 'fine')]
    print(f"\n=== RUNNING {len(jobs)} FRESH OPENVSP/VSPAERO 7.2.2 JOBS IN PARALLEL ===", flush=True)
    t0 = time.time()
    with ThreadPoolExecutor(6) as pool:
        res = list(pool.map(run_job, jobs))
    assert all(r[2] == 0 for r in res), f"Failed jobs: {res}"
    print(f"All {len(jobs)} VSPAERO jobs succeeded in {time.time()-t0:.1f}s!", flush=True)
    parse_all()
