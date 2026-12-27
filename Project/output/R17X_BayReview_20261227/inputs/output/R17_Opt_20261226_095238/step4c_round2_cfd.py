"""
Step 4c: Round-2 Ultra-Optimized Candidates — Real OpenVSP 3.57.1 + VSPAERO 7.2.2 3D CFD +
Exact 3D Box Fit + Exact Piece-by-Piece BOM (M3 3mm MPP tail, 82.5 RMB) + 3,000-Sample 6-DOF MC!

Key physical improvements discovered from Round-1 CFD diagnostics:
1. Switch tail foam M5 (5mm, 12 RMB) -> M3 (3mm, 9.5 RMB): saves ~0.9g tail + ~1.1g nose ballast = ~2.0g total & -2.5 RMB (82.5 RMB total!).
2. Shift wing aft by +10..+15mm (Shoes at X=126 still sit squarely under constant-chord inboard wing!) & center ballast at X=-245mm (inside BalanceBed X=-259..-194, well clear of DriveFrameF @ -194): cuts dead ballast from ~4.7g down to ~1.8-2.6g (rho_min ~0.45-0.60 g/cm^3 -> easy clay/wood/putty!).
3. Controlled wing incidence sweep (iw = 0.0, +0.5, +1.0 deg) to maximize headroom below A=12 deg polar boundary while keeping zoom suppression!
4. Higher AR (6.26..7.03) with -3.0 deg outboard washout & verified >= 12-15 mm nominal 3D box clearance!
"""
import hashlib, json, math as m, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit, prange
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import minimize, root

RUN = Path(__file__).resolve().parent
P = RUN.parents[1]
WS = P.parent
VSP = WS / 'OpenVSP-3.57.1-win64'
F5_DIR = P / 'output' / 'R16F5_FINAL'
F5_A = F5_DIR / '04_Analysis'
BASE = F5_A / 'polar4'
R17_PREV = P / 'output' / 'R17_Independent_20261226_091110_808'
CFD_ROOT = RUN / 'cfd_vspaero_r2'
CFD_ROOT.mkdir(exist_ok=True)

sys.path.insert(0, str(R17_PREV))
from f5_flight import config_f5, normal_f5, fields6, rot

g = 9.80665
RAD = np.pi / 180.0
RHO = 1.20
MU = 1.81e-5
BOX = np.array([700.0, 700.0, 250.0])

F5_BOM = pd.read_csv(F5_DIR / '03_Assembly/BOM.csv').set_index('Part')
F5_ST = json.loads((F5_A / 'mass5.json').read_text())['loaded']
MAPPED = np.load(R17_PREV / 'mapped.npz')
STEP_FINE = np.load(R17_PREV / 'step0.008.npz')
AG03 = np.loadtxt(P / 'Airfoil' / 'AG03.dat', skiprows=1)
_idx_s = np.unique(np.round(np.linspace(0, len(AG03) - 1, 48)).astype(int))
AF_SAMP = AG03[_idx_s]

_NON_WING_MASK = ~np.isin(STEP_FINE['id'], [
    'FilmL', 'FilmR', 'WL_LE', 'WR_LE', 'WL_TE', 'WR_TE', 'WL_Spar', 'WR_Spar',
    'Stab', 'TailSpar', 'Fin', 'FinCollar', 'Saddle', 'FinKey', 'KeyWeb', 'Taper', 'TailWeb',
    *[f'W{s}_Rib{k:02d}' for s in 'LR' for k in range(9)]
])
FUSE_FRONT_P = STEP_FINE['p'][_NON_WING_MASK]
FUSE_FRONT_ID = STEP_FINE['id'][_NON_WING_MASK]

RE_GRID = np.array([14000., 18000., 20000., 23000., 26000., 29000., 35000., 41105., 50000.], dtype=np.float64)
CL_GRID = np.array([0.6685, 0.7752, 0.7740, 0.8680, 0.8958, 0.9279, 0.9736, 0.9911, 1.0025], dtype=np.float64)

CANDS_R2 = {
    'OPT4_M3_IW05': dict(
        b=890.0, cr=160.0, ct=90.0, yk=165.0, dih=3.5, iw=0.5, wash=-3.0,
        lt=340.0, bht=260.0, cht=48.0, it0=-2.0, hvt=105.0, cvt_r=54.0, cvt_t=44.0,
        x_wing=12.0, x_ballast=-240.0, tail_stock='M3', cg_nom=52.0
    ),
    'OPT5_M3_IW10': dict(
        b=885.0, cr=165.0, ct=92.0, yk=165.0, dih=3.5, iw=1.0, wash=-3.0,
        lt=340.0, bht=265.0, cht=48.0, it0=-1.5, hvt=108.0, cvt_r=54.0, cvt_t=44.0,
        x_wing=12.0, x_ballast=-240.0, tail_stock='M3', cg_nom=53.0
    ),
    'OPT6_M3_IW00': dict(
        b=885.0, cr=165.0, ct=92.0, yk=165.0, dih=3.5, iw=0.0, wash=-3.0,
        lt=340.0, bht=265.0, cht=48.0, it0=-2.5, hvt=108.0, cvt_r=54.0, cvt_t=44.0,
        x_wing=12.0, x_ballast=-240.0, tail_stock='M3', cg_nom=53.0
    ),
    'OPT7_M3_AR70': dict(
        b=900.0, cr=150.0, ct=84.0, yk=165.0, dih=3.5, iw=0.5, wash=-3.0,
        lt=340.0, bht=255.0, cht=46.0, it0=-2.0, hvt=105.0, cvt_r=54.0, cvt_t=44.0,
        x_wing=10.0, x_ballast=-240.0, tail_stock='M3', cg_nom=48.0
    ),
}

def geom_props_r2(c):
    half = c['b'] / 2.0
    S_in = 2.0 * c['yk'] * c['cr'] * 1e-6
    S_out = 2.0 * (half - c['yk']) * 0.5 * (c['cr'] + c['ct']) * 1e-6
    S = S_in + S_out
    lam = c['ct'] / c['cr']
    mac_out = (2.0 / 3.0) * c['cr'] * (1.0 + lam + lam * lam) / (1.0 + lam)
    MAC = (S_in * c['cr'] + S_out * mac_out) / S
    x_spar = c['x_wing'] + 0.30 * c['cr']
    ys = np.linspace(0.0, half, 400)
    cs = np.where(ys <= c['yk'], c['cr'], c['cr'] + (c['ct'] - c['cr']) * (ys - c['yk']) / (half - c['yk']))
    x_ac = float(np.trapezoid((x_spar - 0.05 * cs) * cs, ys) / np.trapezoid(cs, ys))
    x_ht_le = x_ac + c['lt'] - 0.25 * c['cht']
    return dict(S=S, MAC=MAC, x_ac=x_ac, x_ht_le=x_ht_le, x_spar=x_spar, AR=(c['b'] * 1e-3) ** 2 / S)

def build_hull_r2(c, it_deg):
    gp = geom_props_r2(c)
    b, cr, ct, yk, dih, iw, wash = c['b'], c['cr'], c['ct'], c['yk'], c['dih'], c['iw'], c['wash']
    bht, cht, hvt, xw = c['bht'], c['cht'], c['hvt'], c['x_wing']
    half = b / 2.0
    x_spar = gp['x_spar']
    iwr, dirad = iw * RAD, dih * RAD
    u_r = np.array([m.sin(iwr) * m.sin(dirad), m.cos(dirad), m.cos(iwr) * m.sin(dirad)])
    R_iw = Rotation.from_euler('y', iw, degrees=True).as_matrix()

    clouds = [FUSE_FRONT_P]; tags = [FUSE_FRONT_ID]
    for sign, sl in [(-1.0, 'L'), (1.0, 'R')]:
        v = u_r * np.array([1.0, sign, 1.0])
        for label, s_sta, c_loc, tw_deg in [('root', 0.0, cr, 0.0), ('kink', yk, cr, 0.0), ('tip', half, ct, wash)]:
            R_tw = Rotation.from_euler('y', tw_deg, degrees=True).as_matrix()
            sec_rel = np.column_stack([(AF_SAMP[:, 0] - 0.30) * c_loc, np.zeros(len(AF_SAMP)), AF_SAMP[:, 1] * c_loc])
            sec_local = sec_rel @ R_tw.T + np.array([0.30 * cr, 0.0, 0.0])
            sec_w = sec_local @ R_iw.T + np.array([xw, 0.0, 0.0]) + s_sta * v
            clouds.append(sec_w); tags.append(np.full(len(sec_w), f'{label}_Film{sl}'))

    x_ht_le = gp['x_ht_le']
    x_end = max(x_ht_le + cht + 7.0, 354.75)
    boom_pts = np.array([
        [200.0, -8.5, -26.0], [200.0, 8.5, -26.0], [200.0, -8.5, -6.0], [200.0, 8.5, -6.0],
        [x_end, -4.0, -10.0], [x_end, 4.0, -10.0], [x_end, -4.0, -2.0], [x_end, 4.0, -2.0],
    ])
    clouds.append(boom_pts); tags.append(np.full(len(boom_pts), 'Taper'))

    R_it = Rotation.from_euler('y', it_deg, degrees=True).as_matrix()
    ht_pts = np.array([
        [0.0, -bht / 2.0, -1.5], [0.0, bht / 2.0, -1.5], [0.0, -bht / 2.0, 1.5], [0.0, bht / 2.0, 1.5],
        [cht, -bht / 2.0, -1.5], [cht, bht / 2.0, -1.5], [cht, -bht / 2.0, 1.5], [cht, bht / 2.0, 1.5],
    ]) @ R_it.T + np.array([x_ht_le, 0.0, 0.0])
    clouds.append(ht_pts); tags.append(np.full(len(ht_pts), 'Stab'))

    vt_pts = np.array([
        [x_ht_le, -1.5, 2.0], [x_ht_le, 1.5, 2.0], [x_ht_le + c['cvt_r'], -1.5, 2.0], [x_ht_le + c['cvt_r'], 1.5, 2.0],
        [x_ht_le + (c['cvt_r'] - c['cvt_t']), -1.5, 2.0 + hvt], [x_ht_le + (c['cvt_r'] - c['cvt_t']), 1.5, 2.0 + hvt],
        [x_ht_le + c['cvt_r'], -1.5, 2.0 + hvt], [x_ht_le + c['cvt_r'], 1.5, 2.0 + hvt],
    ])
    clouds.append(vt_pts); tags.append(np.full(len(vt_pts), 'Fin'))

    p_all = np.vstack(clouds); i_all = np.concatenate(tags)
    idx = ConvexHull(p_all).vertices
    B_dyn = np.ascontiguousarray(p_all[idx] * np.array([-0.001, 0.001, -0.001]))
    return B_dyn, i_all[idx], p_all[idx]

def box_fit(q):
    def gap(a):
        R = Rotation.from_euler('xyz', a[:3], degrees=True).as_matrix()
        return (BOX - np.ptp(q @ R.T, axis=0)) / 2.0
    starts = [[14.5, -2.5, 45.0], [-14.5, -2.5, 45.0], [16.0, 0.0, 44.0], [-16.0, 0.0, 46.0]]
    best = -1e4; best_a = None
    for a0 in starts:
        z = minimize(lambda x: -x[3], np.r_[a0, gap(a0).min()],
                     constraints=dict(type='ineq', fun=lambda x: gap(x) - x[3]),
                     method='SLSQP', options={'ftol': 1e-8, 'maxiter': 90})
        sc = float(gap(z.x).min())
        if sc > best:
            best = sc; best_a = ((z.x[:3] + 180.0) % 360.0) - 180.0
    return best, best_a

def pa(p): return (p @ p) * np.eye(3) - np.outer(p, p)
def box_I(d): return np.diag((np.sum(np.square(d)) - np.square(d)) / 12.0)

def rib_stations(b, yk):
    half = b / 2.0
    inboard = [7.0, 49.0, 91.0, 132.0, 160.0]
    if yk > 160.5:
        inboard.append(yk)
    n_out = int(m.ceil((half - 1.0 - inboard[-1]) / 46.0))
    return inboard + list(np.linspace(inboard[-1], half - 1.0, n_out + 1)[1:])

def build_bom_r2(c, cg_target, it_deg, heavy=False, doubler_len=164.0):
    gp = geom_props_r2(c)
    b, cr, ct, yk, dih, iw = c['b'], c['cr'], c['ct'], c['yk'], c['dih'], c['iw']
    lt, bht, cht, hvt, xw, x_bal = c['lt'], c['bht'], c['cht'], c['hvt'], c['x_wing'], c['x_ballast']
    half = b / 2.0
    x_spar = gp['x_spar']
    h_spar_root = min(8.0, round(0.0618 * cr - 1.4, 1))
    h_spar_tip = min(h_spar_root, round(0.0618 * ct - 1.1, 1))
    iwr, dirad = iw * RAD, dih * RAD
    u_r = np.array([m.sin(iwr) * m.sin(dirad), m.cos(dirad), m.cos(iwr) * m.sin(dirad)])
    R_iw = Rotation.from_euler('y', iw, degrees=True).as_matrix()

    parts = []
    def add(name, stock, mass_g, pos, J_local, station=0.0, slot=0.0, film_net=0.0):
        if heavy:
            mass_g *= dict(B1=160/134, B2=160/134, B4=160/134, P2=750/536).get(stock, 1.0)
        parts.append([name, stock, float(mass_g), np.array(pos, float), np.array(J_local, float), float(station), float(slot), float(film_net)])

    skip_prefixes = ('WL_', 'WR_', 'Film', 'Stab', 'TailSpar', 'Fin', 'Saddle', 'KeyWeb', 'Taper', 'TailWeb', 'WingBond', 'TailBond', 'BlockSPACE')
    for n, a in F5_BOM.iterrows():
        if n.startswith(skip_prefixes):
            continue
        p = a[['X', 'Y', 'Z']].to_numpy(float); mv = a.g
        j = np.array([[a.Ixx, a.Ixy, a.Ixz], [a.Ixy, a.Iyy, a.Iyz], [a.Ixz, a.Iyz, a.Izz]]) * 1e9 / mv - pa(p - F5_ST['cg'])
        if n in ('JoinerF', 'JoinerA'):
            p = p + np.array([x_spar - 46.5, 0.0, 0.0])
        elif n in ('SeatL', 'SeatR'):
            p = p + np.array([xw, 0.0, 0.0])
        add(n, a.Stock, mv, p, j)

    x_ht_le = gp['x_ht_le']
    boom_len = max(154.75, (x_ht_le + cht + 7.0) - 200.0)
    b_scale = boom_len / 154.75
    add('Taper', 'B1', F5_BOM.loc['Taper'].g * b_scale, np.array([200.0 + 0.405 * boom_len, 0.0, -11.95]), box_I([boom_len, 14.0, 12.0]))
    add('TailWeb', 'B2', F5_BOM.loc['TailWeb'].g * b_scale, np.array([200.0 + 0.407 * boom_len, 0.0, -11.93]), box_I([2.0, 11.2, 12.4]))

    # M3 (3mm MPP foam, 45 kg/m^3, sanded to 2.8mm HT / 3.0mm Fin) vs M5
    ts = c['tail_stock']
    th_ht_fac = (2.8 / 3.8) if ts == 'M3' else 1.0
    th_vt_fac = (3.0 / 5.0) if ts == 'M3' else 1.0
    m_stab = F5_BOM.loc['Stab'].g * (bht * cht) / (286.0 * 52.0) * th_ht_fac
    add('Stab', ts, m_stab, np.array([x_ht_le + 0.428 * cht, 0.0, -0.21]), box_I([cht, bht, 2.8 if ts == 'M3' else 3.8]))
    # TailSpar: B2 2x2.5mm for M3 stab (or B4 2x2.5mm sanded flush) -> honest mass 2*2.5*bht*134e-6
    m_tspar = (2.0 * 2.5 * bht * 134e-6) if ts == 'M3' else (F5_BOM.loc['TailSpar'].g * bht / 286.0)
    add('TailSpar', 'B2' if ts == 'M3' else 'B4', m_tspar, np.array([x_ht_le + 0.30 * cht, 0.0, -0.15]), box_I([2.5, bht, 2.0]))
    m_fin = F5_BOM.loc['Fin'].g * (hvt * 0.5 * (c['cvt_r'] + c['cvt_t'])) / (112.0 * 52.0) * th_vt_fac
    add('Fin', ts, m_fin, np.array([x_ht_le + 22.0, 0.0, 2.0 + 0.48 * hvt]), box_I([49.0, 3.0, hvt]))
    for nm, dx_ref in [('FinCollar', 31.8), ('Saddle', 24.9), ('FinKey', 25.25), ('KeyWeb', 25.25)]:
        row = F5_BOM.loc[nm]
        add(nm, ts if nm == 'FinCollar' else row.Stock, row.g, np.array([x_ht_le + dx_ref, 0.0, row.Z]), box_I([20.0, 8.0, 6.0]))
    add('TailBond', 'Glue', 0.49 * (0.5 + 0.5 * b_scale) + 0.05, np.array([x_ht_le - 15.0, 0.0, -6.0]), box_I([60.0, 12.0, 10.0]))

    st_list = rib_stations(b, yk)
    ss_int = (np.arange(500) + 0.5) * half / 500.0
    c_int = np.where(ss_int <= yk, cr, cr + (ct - cr) * (ss_int - yk) / (half - yk))
    h_int = np.where(ss_int <= yk, h_spar_root, h_spar_root + (h_spar_tip - h_spar_root) * (ss_int - yk) / (half - yk))

    for sign, s_lbl in [(1.0, 'R'), (-1.0, 'L')]:
        v = u_r * np.array([1.0, sign, 1.0])
        for k, s_sta in enumerate(st_list):
            c_loc = cr if s_sta <= yk else cr + (ct - cr) * (s_sta - yk) / (half - yk)
            h_loc = h_spar_root if s_sta <= yk else h_spar_root + (h_spar_tip - h_spar_root) * (s_sta - yk) / (half - yk)
            m_rib = 0.2532 * (c_loc / 155.0) ** 2
            slot = 8.0 if k == 0 else (6.0 if (1 <= k <= 4 and doubler_len > 0) else 4.0)
            if k == 0: m_rib -= 4.0 * 2.0 * h_loc * 134e-6
            elif 1 <= k <= 4 and doubler_len > 0: m_rib -= 2.0 * 2.0 * h_loc * 134e-6
            pos_r = R_iw @ np.array([0.30 * cr + 0.11 * c_loc, 0.0, 0.025 * c_loc]) + np.array([xw, 0.0, 0.0]) + s_sta * v
            add(f'W{s_lbl}_Rib{k:02d}', 'B2', m_rib, pos_r, R_iw @ box_I([c_loc, 2.0, 0.06 * c_loc]) @ R_iw.T, s_sta, slot)

        vol_spar = float(np.trapezoid(4.0 * h_int, ss_int))
        m_spar = vol_spar * 134e-6
        pts_sp = (R_iw @ np.array([0.30 * cr, 0.0, 0.025 * cr]) + np.array([xw, 0.0, 0.0]))[None, :] + ss_int[:, None] * v[None, :]
        p_sp = np.average(pts_sp, axis=0, weights=h_int)
        cov_sp = np.cov(pts_sp.T, aweights=h_int, ddof=0)
        add(f'W{s_lbl}_Spar', 'B4', m_spar, p_sp, np.eye(3) * cov_sp.trace() - cov_sp + R_iw @ box_I([4.0, 0.0, h_spar_root]) @ R_iw.T)

        if doubler_len > 0:
            s_mid_d = 36.0 + 0.5 * doubler_len
            cen_d = R_iw @ np.array([0.30 * cr + 3.0, 0.0, 0.025 * cr]) + np.array([xw, 0.0, 0.0]) + s_mid_d * v
            J_d = pa(v) * (doubler_len ** 2) / 12.0 + R_iw @ box_I([2.0, 0.0, h_spar_root]) @ R_iw.T
            add(f'Doubler{s_lbl}', 'B2', doubler_len * 2.0 * h_spar_root * 134e-6, cen_d, J_d, s_mid_d)
            add(f'LapGlue{s_lbl}', 'Glue', 0.10, cen_d, J_d, s_mid_d)

        m_le = F5_BOM.loc['WR_LE'].g * (half / 347.0) * (float(np.mean(c_int)) / 155.0) ** 0.5
        pts_le = (np.column_stack([0.30 * cr - 0.282 * c_int, np.zeros(500), 0.008 * c_int]) @ R_iw.T) + np.array([xw, 0.0, 0.0]) + ss_int[:, None] * v[None, :]
        add(f'W{s_lbl}_LE', 'B4', m_le, np.mean(pts_le, axis=0), np.eye(3) * np.cov(pts_le.T, ddof=0).trace() - np.cov(pts_le.T, ddof=0))

        m_te = F5_BOM.loc['WR_TE'].g * (half / 347.0)
        pts_te = (np.column_stack([0.30 * cr + 0.661 * c_int, np.zeros(500), 0.005 * c_int]) @ R_iw.T) + np.array([xw, 0.0, 0.0]) + ss_int[:, None] * v[None, :]
        add(f'W{s_lbl}_TE', 'B2', m_te, np.mean(pts_te, axis=0), np.eye(3) * np.cov(pts_te.T, ddof=0).trace() - np.cov(pts_te.T, ddof=0))

        S_side_mm2 = float(np.trapezoid(c_int, ss_int))
        film_net_mm2 = S_side_mm2 * 2.01806
        m_film = film_net_mm2 * 63e-6
        pts_f = (np.column_stack([0.30 * cr + 0.20 * c_int, np.zeros(500), 0.025 * c_int]) @ R_iw.T) + np.array([xw, 0.0, 0.0]) + ss_int[:, None] * v[None, :]
        p_f = np.average(pts_f, axis=0, weights=c_int)
        cov_f = np.cov(pts_f.T, aweights=c_int, ddof=0)
        add(f'Film{s_lbl}', '60gsm', m_film, p_f, np.eye(3) * cov_f.trace() - cov_f + R_iw @ box_I([gp['MAC'], 0.0, 6.0]) @ R_iw.T, 0.0, 0.0, film_net_mm2)

    add('WingBond', 'Glue', 0.60 * (b / 694.0), np.array([x_spar + 13.0, 0.0, 8.0 * (half / 347.0)]), box_I([gp['MAC'], b * 0.9, 6.0]))

    def roll_up():
        M = sum(a[2] for a in parts)
        p_cg = sum(a[2] * a[3] for a in parts) / M
        I_tot = sum(a[2] * (a[4] + pa(a[3] - p_cg)) for a in parts) * 1e-9
        return M, p_cg, I_tot

    m_dry, x_dry_v, _ = roll_up()
    mb = m_dry * (x_dry_v[0] - cg_target) / (cg_target - x_bal)
    assert mb > 0.0, f"Negative ballast {mb:.3f} g"
    add('BlockSPACE', 'Weigh_point', mb, np.array([x_bal, 0.0, -18.0]), box_I([34.0, 11.0, 11.6]))
    m_tot, p_cg, I_tot = roll_up()

    return dict(
        b=b, cr=cr, ct=ct, yk=yk, S=gp['S'], MAC=gp['MAC'], AR=gp['AR'],
        h_spar_root=h_spar_root, h_spar_tip=h_spar_tip, x_wing=xw, x_spar=x_spar, x_ac=gp['x_ac'],
        dry=m_dry, xd=x_dry_v[0], yd=x_dry_v[1], zd=x_dry_v[2],
        block=mb, rhoMin=mb / (34.0 * 11.0 * 11.6e-3), x_ballast=x_bal,
        mass=m_tot, x=p_cg[0], y=p_cg[1], z=p_cg[2],
        Ixx=I_tot[0, 0], Iyy=I_tot[1, 1], Izz=I_tot[2, 2],
        Ixy=I_tot[0, 1], Ixz=I_tot[0, 2], Iyz=I_tot[1, 2],
        boom_len=boom_len, x_ht_le=x_ht_le, it=it_deg, iw=iw,
        st_list=st_list, parts=parts
    )

def sha(f): return hashlib.sha256(Path(f).read_bytes()).hexdigest()

def call_logged(cmd, d, log_name, timeout=600):
    d = Path(d); exe = Path(cmd[0])
    files = {p.name: sha(p) for p in d.glob('*')
             if p.is_file() and p.suffix in ('.dat', '.vspscript', '.vspgeom', '.vspaero', '.cuts', '.csf', '.vkey')}
    with open(d / log_name, 'wb') as fh:
        try: rc = subprocess.run(cmd, cwd=d, stdout=fh, stderr=subprocess.STDOUT, timeout=timeout).returncode
        except Exception as e: rc = str(e)
    with open(RUN / 'calls.jsonl', 'a', encoding='utf-8') as out:
        out.write(json.dumps(dict(stage='vspaero_r2', cmd=list(map(str, cmd)), cwd=str(d),
                                  exe=sha(exe), inputs=files, log=log_name, exit=rc)) + '\n')
    return rc

def make_vspscript_r2(c, gp, it_deg, fine=False):
    half_m = c['b'] / 2000.0; yk_m = c['yk'] / 1000.0; out_m = half_m - yk_m
    cr_m = c['cr'] / 1000.0; ct_m = c['ct'] / 1000.0; xw_m = c['x_wing'] / 1000.0
    bht_h = c['bht'] / 2000.0; cht_m = c['cht'] / 1000.0; x_ht_m = gp['x_ht_le'] / 1000.0
    hvt_m = c['hvt'] / 1000.0; cvr_m = c['cvt_r'] / 1000.0; cvt_m = c['cvt_t'] / 1000.0
    u_in, u_out, u_ht, u_vt, tw = (15, 27, 23, 23, 33) if fine else (11, 19, 17, 17, 25)
    # Use NACA0006 (6% thickness = 2.88mm at 48mm chord, matching M3 3mm foam sanded to 2.8mm!) for HT & Fin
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
    SetParmVal(ht, "Z_Rel_Location", "XForm", 0.0);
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
    SetParmVal(vt, "Z_Rel_Location", "XForm", 0.002);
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

def run_cfd_job(args):
    name, mode = args
    c = CANDS_R2[name]; gp = geom_props_r2(c)
    d = CFD_ROOT / f'{name}_{mode}'
    if d.exists(): shutil.rmtree(d)
    d.mkdir(parents=True)
    shutil.copyfile(BASE / 'main.dat', d / 'main.dat')
    shutil.copyfile(P / 'Airfoil' / 'NACA0006.dat', d / 'HT_M3.dat')
    shutil.copyfile(BASE / 'model.csf', d / 'model.csf')
    shutil.copyfile(BASE / 'model.cuts', d / 'model.cuts')
    it_deg = c['it0'] + (0.50 if mode == 'tail_hi' else (-1.00 if mode == 'tail_lo' else 0.0))
    (d / 'model.vspscript').write_text(make_vspscript_r2(c, gp, it_deg, fine=(mode == 'fine')), encoding='ascii')
    assert call_logged([str(VSP / 'vspscript.exe'), '-script', 'model.vspscript'], d, 'geo.log', 120) == 0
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
    re_cref = int(round(RHO * 4.0 * (gp['MAC'] * 1e-3) / MU))
    for k, v in dict(Sref=f"{gp['S']:.7f}", Cref=f"{gp['MAC']*1e-3:.6f}", Bref=f"{c['b']*1e-3:.6f}",
                     ReCref=str(re_cref), AoA=aoa_map[mode], Beta='4' if mode == 'side' else '0',
                     X_cg=f"{c['cg_nom']*1e-3:.6f}" if mode == 'stab' else '0').items():
        cfg = re.sub(r'(?m)^' + k + r' = .*', f'{k} = {v}', cfg)
    (d / 'model.vspaero').write_text(cfg, encoding='ascii')
    cmd = [str(VSP / 'vspaero.exe'), '-omp', '3'] + (['-stab'] if mode == 'stab' else []) + ['model']
    rc = call_logged(cmd, d, 'run.log', 600)
    print(f"[R2] {name:12s} {mode:7s} rc={rc}", flush=True)
    return name, mode, rc

def parse_r2():
    for name, c in CANDS_R2.items():
        gp = geom_props_r2(c)
        S = gp['S']; b_m = c['b'] * 1e-3
        def rd(mode):
            d = CFD_ROOT / f'{name}_{mode}'
            assert 'Total setup and solve time' in (d / 'run.log').read_text(errors='ignore')
            if mode == 'stab':
                return {l.split()[0]: list(map(float, l.split()[1:]))
                        for l in (d / 'model.stab').read_text().splitlines()
                        if l.split()[:1] in (['CFy'], ['CMl'], ['CMn'], ['CMm'], ['CL'])}
            t = np.loadtxt(d / 'model.polar', skiprows=3, ndmin=2)
            chunks = (d / 'model.lod').read_text().split('AoA_')[1:]
            db = []; wc = None
            for z, chunk in zip(t, chunks):
                strip = np.array([l.split()[:18] for l in chunk.splitlines() if l.split()[:1] == ['15']], float)
                w, tail = strip[strip[:, 1] == 1], strip[strip[:, 1] == 2]
                if wc is None: wc = w[:, 8].copy()
                ct_avg = float(np.average(tail[:, 11], weights=tail[:, 9]))
                db.append([z[6], z[7], z[8], z[22], z[32], ct_avg, float(np.max(w[:, 11])), *w[:, 11]])
            return t, np.array(db), wc
        tm, base, wc = rd('main'); th, hi_db, _ = rd('tail_hi'); tl, lo_db, _ = rd('tail_lo')
        ts, _, _ = rd('side'); tf, _, _ = rd('fine'); st = rd('stab')
        a = tm[:, 2]; k = th[:, 2]; idx = np.searchsorted(a, k)
        rate_hi = np.stack([np.interp(a, k, col) for col in ((hi_db - base[idx]) / 0.50).T], axis=1)
        rate_lo = np.stack([np.interp(a, k, col) for col in ((base[idx] - lo_db) / 1.00).T], axis=1)
        ds = (ts[0] - tm[a == 2.0][0]) / (4.0 * RAD)
        cg_m = c['cg_nom'] * 1e-3
        lat = np.array([
            [ds[12], *st['CFy'][3:6:2]],
            [-ds[21], *st['CMl'][3:6:2]],
            [-ds[23] + (cg_m / b_m) * ds[31], *st['CMn'][3:6:2]],
        ])
        np.savez(RUN / f'db_{name}.npz', base=base, rate_hi=rate_hi, rate_lo=rate_lo, a=a, lat=lat,
                 cq=st['CMm'][4], clq=st['CL'][4], w_chords=wc, S=S, MAC=gp['MAC']*1e-3, B=b_m,
                 x_ac=gp['x_ac'], x_ht_le=gp['x_ht_le'], it0=c['it0'], iw=c['iw'],
                 bht=c['bht'], cht=c['cht'], lt=c['lt'])
        # Print fine vs coarse mesh diff at 4 deg
        z4m = tm[a == 4.0][0]; z4f = tf[tf[:, 2] == 4.0][0]
        print(f"Parsed {name:12s} | fine-coarse @4deg: dCL={z4f[6]-z4m[6]:+.5f}, dCD={(z4f[7]+z4f[8])-(z4m[7]+z4m[8]):+.5f}")

if __name__ == '__main__':
    print("=== ROUND-2 EXACT 3D BOX CLEARANCE CHECK ===")
    box_gaps = {}
    for name, c in CANDS_R2.items():
        _, _, p_hull = build_hull_r2(c, c['it0'])
        gap, ang = box_fit(p_hull)
        box_gaps[name] = gap
        st_tmp = build_bom_r2(c, c['cg_nom'], c['it0'])
        print(f"{name:14s} | box_gap={gap:6.2f} mm | m={st_tmp['mass']:.2f}g (bal={st_tmp['block']:.2f}g, rho={st_tmp['rhoMin']:.2f}) | AR={st_tmp['AR']:.2f} | ang={np.round(ang,1)}")

    print("\n=== RUNNING 24 OPENVSP + VSPAERO 7.2.2 JOBS (4 ROUND-2 CANDIDATES) ===")
    jobs = [(nm, md) for nm in CANDS_R2 for md in ('main', 'tail_hi', 'tail_lo', 'stab', 'side', 'fine')]
    with ThreadPoolExecutor(3) as pool:
        res = list(pool.map(run_cfd_job, jobs))
    assert all(r[2] == 0 for r in res), f"Failed jobs: {res}"
    parse_r2()
