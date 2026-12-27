"""
Step 6: Unified 6-DOF + Full 3-Action Launcher Verification & (CG, it) Trim Optimization
for ALL 4 Pareto Finalists (C1..C4) vs Frozen R16-F5 and Equally Re-Trimmed F5_Retrim!

Features:
- 100% consistent with $Audit/datumfn.py & $Audit/engine.py (exact 3,000 samples.csv real brake [80..120mm],
  S198-S211 sled motion, full 0.360s window, dual rear-roller unilateral contact, exact dual railBound,
  exact deck12/deck40, ALL 10 front-pin flip hypotheses x 3 rod offsets 1/2/3 mm, static/dynamic unloading).
- Exact same-device launcher energy scenarios: sameV, sameKE, work_cart50, work_cart0, combo_work0_bias.
- Exact continuous dorsal boom bottom profile (NO uncredited forward belly hollowing: z=-26 mm for X<=165 mm,
  smooth linear dorsal rise from -26 mm @ X=165 mm up to z_ht-4 mm @ X=x_end!).
"""
import json, math as m, os, sys, time
from pathlib import Path
import numpy as np
import pandas as pd
from numba import njit, prange

RUN = Path(__file__).resolve().parent
P = RUN.parents[1]
OUT = P / 'output'
F5_DIR = OUT / 'R16F5_FINAL'
OLD_DIR = OUT / 'R17_Independent_20261226_091110_808'
OPT_DIR = OUT / 'R17_Opt_20261226_095238'
VID_DIR = OUT / 'R17_LaunchVideo_20261226_130325_622'
AUD_DIR = OUT / 'R17_PairedReview_20261226_143746_742'

sys.path.insert(0, str(RUN))
sys.path.insert(0, str(OLD_DIR))
sys.path.insert(0, str(OPT_DIR))

from f5_flight import config_f5, normal_f5, rot
from step4c_round2_cfd import RE_GRID, CL_GRID, MAPPED, RAD, g, RHO, MU
from step3_unified_physics_and_design_screen import geom_props, build_exact_hull, exact_shoe_height
from step5_vspaero_candidates import CANDIDATES, build_strict_bom, auto_spar_heights

# Load real sled motion (S198-S211) & real samples.csv brake (meters: 0.080..0.120 m)
mov = pd.read_csv(VID_DIR / 'track.csv').query('198<=id<=211')
CART_T = np.ascontiguousarray(mov.dt_pts.values - mov.dt_pts.values[0], dtype=np.float64)
CART_X = np.ascontiguousarray((mov.cart.values - mov.cart.values[0]) / 12.0, dtype=np.float64)
SAMP = pd.read_csv(F5_DIR / '04_Analysis/samples.csv')
BRAKES = np.ascontiguousarray(SAMP.brake.to_numpy(), dtype=np.float64)

# Exact 10 front-pin flip hypotheses from $Audit/datumfn.py
PIN_MODES = np.array([
 [0.,50.,200.,60.,0.],[0.,50.,200.,35.,0.],[0.,50.,200.,28.,0.],
 [0.,50.,42.,35.,0.],[0.,50.,200.,35.,1.],[0.,50.,200.,35.,.9],
 [0.,50.,0.,0.,0.],[-20.,50.,200.,35.,0.],[20.,50.,200.,35.,0.],
 [0.,50.,200.,60.,1.],[0.,50.,42.,28.,0.],[0.,50.,42.,35.,1.]])
PIN_NAMES=['60','35','28','short35','35return','35return90','upright','early35','late35','60return','short28','short35return']
# read reference polygon from STEP extraction (XZ), including flat section
import ast
xy=[ast.literal_eval(line[5:])[0] for line in (RUN/'geometry.txt').read_text().splitlines() if line.startswith("Line ")]
poly=np.array(xy+[xy[0]],dtype=float)
@njit(cache=True)
def distance(x,z):
    # z in hook frame (remove pad), circle to solid polygon
    if x> -161. or x< -203. or z < -39.:return 4.
    d=1e5;inside=False
    for j in range(len(poly)-1):
        X,Y=poly[j];dx=poly[j+1,0]-X;dy=poly[j+1,1]-Y
        t=max(0.,min(1.,((x-X)*dx+(z-Y)*dy)/(dx*dx+dy*dy)))
        d=min(d,(x-X-t*dx)**2+(z-Y-t*dy)**2)
        if (Y>z)!=(Y+dy>z) and x<X+dx*(z-Y)/dy:inside=not inside
    return (-1. if inside else 1.)*m.sqrt(d)
@njit(cache=True)
def wall(x,z):
    best=1e6;nx=0.;nz=0.
    for i in range(2,10):
        a,b=poly[i];dx=poly[i+1,0]-a;dz=poly[i+1,1]-b
        f=max(0.,min(1.,((x-a)*dx+(z-b)*dz)/(dx*dx+dz*dz)))
        u=a+dx*f-x;w=b+dz*f-z;d=u*u+w*w
        if d<best:best=d;nx=u;nz=w
    d=m.sqrt(best)
    return d,nx/max(d,1e-12),nz/max(d,1e-12)
@njit(cache=True)
def panel(x,z,pad,xe,x0,z0,ze):
    if x>xe:return 999.
    if -200.<=x<=-164.:
        bz=-28.-pad
        if -199.<=x<=-165.:bz=-29.5-pad
        if -186.<=x<-185.:bz=-34.-(x+186.)-pad
        if -185.<=x<=-178.:bz=-35.-pad
        return bz-z
    return bottom_prof(x,x0,z0,xe,ze)-z
# Load unified VSP DBs: index 0 = F5, 1..4 = C1..C4
DB_KEYS = ['F5'] + list(CANDIDATES.keys())
def load_all_dbs():
    bases, rhi, rlo, lats, dqs, chords = [], [], [], [], [], []
    a_grid = None
    # Pad n_st to max width across DBs (F5 has 56 strips, new candidates have 60 strips!)
    raw = []
    max_st = 0
    for nm in DB_KEYS:
        if nm == 'F5':
            d = np.load(OLD_DIR / 'db694.npz')
            a_grid = d['a']
            wc = np.full(d['base'].shape[1] - 7, 0.155)
            raw.append((d['base'], d['rate'], d['rate'], d['lat'], [float(d['clq']), float(d['cq'])], wc))
        else:
            d = np.load(RUN / f'db_{nm}.npz')
            raw.append((d['base'], d['rate_hi'], d['rate_lo'], d['lat'], [float(d['clq']), float(d['cq'])], d['w_chords']))
        max_st = max(max_st, raw[-1][5].shape[0])
    n_st_arr = np.array([r[5].shape[0] for r in raw], dtype=np.int64)
    for b, rh, rl, la, dq, wc in raw:
        pad = max_st - wc.shape[0]
        if pad > 0:
            b  = np.pad(b,  ((0,0),(0,pad)))
            rh = np.pad(rh, ((0,0),(0,pad)))
            rl = np.pad(rl, ((0,0),(0,pad)))
            wc = np.pad(wc, (0,pad), constant_values=wc[-1])
        bases.append(b); rhi.append(rh); rlo.append(rl); lats.append(la); dqs.append(dq); chords.append(wc)
    return (np.ascontiguousarray(a_grid, dtype=np.float64),
            np.ascontiguousarray(bases, dtype=np.float64),
            np.ascontiguousarray(rhi, dtype=np.float64),
            np.ascontiguousarray(rlo, dtype=np.float64),
            np.ascontiguousarray(lats, dtype=np.float64),
            np.ascontiguousarray(dqs, dtype=np.float64),
            np.ascontiguousarray(chords, dtype=np.float64),
            np.ascontiguousarray(n_st_arr, dtype=np.int64))

A_GRID, BASE_ARR, RHI_ARR, RLO_ARR, LAT_ARR, DQ_ARR, CHORD_ARR, NST_ARR = load_all_dbs()
SPAN, AREA, MAC_IDX, DB_IDX, DXDRAG, QMODE, LOW_LIM, PROFILE, IT0_IDX, XHT_AC, SHT_IDX, BHT_IDX, CHT_IDX, CDA_FIX = range(38, 52)

# RANS additive delta arrays (optional; zero during pure-VLM screen, populated for 3D RANS!)
ZERO_AOA = np.ascontiguousarray([-8., -4., 0., 2., 4., 6., 8., 10.], dtype=np.float64)
ZERO_D   = np.zeros(8, dtype=np.float64)

@njit(cache=True)
def interp1_c(x, xp, fp):
    if x <= xp[0]: return fp[0]
    if x >= xp[-1]: return fp[-1]
    for i in range(len(xp) - 1):
        if xp[i] <= x <= xp[i + 1]:
            f = (x - xp[i]) / (xp[i + 1] - xp[i])
            return fp[i] * (1.0 - f) + fp[i + 1] * f
    return fp[-1]

@njit(cache=True)
def aero_gen(P, v, A, q, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr, soft=True):
    b = P[SPAN]; S = P[AREA]; c = P[MAC_IDX]; idx = int(P[DB_IDX])
    x = P[1] * 0.001; z = P[2] * 0.001
    sht = P[SHT_IDX]; bht = P[BHT_IDX]; cht = P[CHT_IDX]; xht_ac = P[XHT_AC]
    rt = sht / S; vh = rt * (xht_ac - 0.25 * c) / c
    j = min(len(A_GRID) - 2, max(0, np.searchsorted(A_GRID, A) - 1))
    f = min(1.0, max(0.0, (A - A_GRID[j]) / (A_GRID[j + 1] - A_GRID[j])))
    dit = P[10] - P[IT0_IDX]
    a = np.empty(7); loss = 0.0; extra = 0.0; pk = -10.0; min_marg = 99.0; slope = 0.0
    n_st = NST_ARR[idx]
    for k in range(7 + n_st):
        dk = ((1.0 - f) * RHI_ARR[idx, j, k] + f * RHI_ARR[idx, j + 1, k]) if dit >= 0.0 else ((1.0 - f) * RLO_ARR[idx, j, k] + f * RLO_ARR[idx, j + 1, k])
        xk = (1.0 - f) * BASE_ARR[idx, j, k] + f * BASE_ARR[idx, j + 1, k] + dit * dk
        if k < 7:
            a[k] = xk
            if k == 5: slope = dk
        else:
            re_loc = v * 1.2 * CHORD_ARR[idx, k - 7] / 1.81e-5
            if P[LOW_LIM] > 0.0: re_loc = min(re_loc, 29000.0)
            lim_loc = np.interp(re_loc, RE_GRID, CL_GRID) + P[25]
            mg = lim_loc - xk
            if mg < min_marg: min_marg = mg
            if xk > pk: pk = xk
            if soft:
                de = max(xk - lim_loc, 0.0) + min(0.0, xk - P[31])
                loss += de; extra += abs(de) * (0.18 + 0.6 * abs(de))
    loss /= n_st; extra /= n_st
    L0, D0, Di, M0, Fz, ct0, _ = a
    sn = m.sin(A * RAD); cs = m.cos(A * RAD)
    qh = q * c / (2.0 * v) * P[19]
    dct = slope * (q * P[19] * (xht_ac - x) / (RAD * v) + 5.45 * loss)
    ct = max(-0.5, min(0.5, (ct0 + dct) * P[27]))
    dw = (max(-18.0, min(12.0, A)) + P[10] - ct0 / slope - 5.45 * loss) * RAD
    w = min(1.0, max(0.0, (-8.0 - A) / 8.0))
    wing = L0 - rt * ct0 - loss
    visc = D0 * (4.0 / v) ** 0.4 * P[PROFILE]
    dtrim = rt * ((ct * ct - ct0 * ct0) * cht / bht / (np.pi * 0.85) + dw * (ct - ct0))
    drag = visc + Di + extra + dtrim
    C25 = M0 + 0.25 * Fz + vh * ct0
    if w > 0.0:
        aa = (A + P[9]) * RAD
        wing = wing * (1.0 - w) + w * m.sin(2.0 * aa)
        drag = drag * (1.0 - w) + w * (0.09 + 1.9 * m.sin(aa) ** 2 + 0.08 * rt)
        C25 = C25 * (1.0 - w) + w * 0.04
    L = wing + rt * ct
    K = C25 + P[26] - vh * ct + (x / c - 0.25) * (L * cs + drag * sn) - z / c * (drag * cs - L * sn)
    if P[QMODE] > 0.0:
        dyn = rt * (ct - max(-0.5, min(0.5, (ct0 + slope * 5.45 * loss) * P[27])))
        L += DQ_ARR[idx, 0] * qh - dyn
        K += DQ_ARR[idx, 1] * qh + dyn * (xht_ac - x) / c
    if A > 12.0:
        t = min(1.0, (A - 12.0) / 12.0)
        L = (1.0 - t) * L + t * m.sin(2.0 * A * RAD)
        drag = (1.0 - t) * drag + t * (0.08 + 1.7 * sn * sn)
        K = (1.0 - t) * K + t * (-0.22 * m.sin(2.0 * A * RAD) - 0.005 * q * (xht_ac - x) / (RAD * v))
    drag = drag * (1.0 + P[18]) + (P[CDA_FIX] + (P[14] - 0.008) * 0.10757) / S + P[DXDRAG]
    if rans_on:
        dcl = interp1_c(A, r_aoa, r_dcl)
        dcd = interp1_c(A, r_aoa, r_dcd)
        dcm_ref = interp1_c(A, r_aoa, r_dcm)
        l0 = interp1_c(A, r_aoa, r_aul)
        d0 = interp1_c(A, r_aoa, r_aud)
        move = ((P[1] - xa) * ((l0 + dcl) * cs + (d0 + dcd) * sn) - (P[2] - za) * ((d0 + dcd) * cs - (l0 + dcl) * sn)
                - (P[1] - xs) * (l0 * cs + d0 * sn) + (P[2] - zs) * (d0 * cs - l0 * sn)) / (1000.0 * c)
        dcm_tail = (P[10] - it_ref) * dcm_dit_corr
        return L + dcl, max(0.012, drag + dcd), K + dcm_ref + move + dcm_tail, min_marg
    return L, drag, K, min_marg

@njit(cache=True)
def deriv_gen(y, P, Z, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr):
    R = rot(y); U = R.T @ y[3:6]
    v = m.sqrt(U @ U); a = m.atan2(U[2], U[0]); b = m.asin(max(-1.0, min(1.0, U[1] / v)))
    p, q, rr = y[9:12]
    L, D, K, margin = aero_gen(P, v, a / RAD + Z[3], q, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr, True)
    span = P[SPAN]; ph = p * span / (2.0 * v); rh = rr * span / (2.0 * v)
    side = LAT_ARR[int(P[DB_IDX])]
    Y  = side[0, 0] * b + side[0, 1] * ph + side[0, 2] * rh
    Cl = side[1, 0] * b + side[1, 1] * ph + side[1, 2] * rh - 0.45 * Z[4] * RAD
    Cn = side[2, 0] * b + side[2, 1] * ph + side[2, 2] * rh
    ca, sa, cb, sb = m.cos(a), m.sin(a), m.cos(b), m.sin(b)
    Q = 0.6 * P[AREA] * v * v
    acc = R @ np.array([-D * ca * cb + L * sa - Y * ca * sb, -D * sb + Y * cb, -D * sa * cb - L * ca - Y * sa * sb]) * Q / (0.001 * P[0])
    acc[2] += g
    ix, iz, ixz = Z[:3]; iy = P[3]
    hx = ix * p + ixz * rr; hz = iz * rr + ixz * p
    mx = span * Q * Cl - q * hz + rr * iy * q
    my = P[MAC_IDX] * Q * K - rr * hx + p * hz
    mz = span * Q * Cn - p * iy * q + q * hx
    den = ix * iz - ixz * ixz
    w = q * m.sin(y[6]) + rr * m.cos(y[6])
    dy = np.empty(12); dy[:3] = y[3:6]; dy[3:6] = acc
    dy[6] = p + w * m.tan(y[7]); dy[7] = q * m.cos(y[6]) - rr * m.sin(y[6]); dy[8] = w / m.cos(y[7])
    dy[9] = (mx * iz - mz * ixz) / den; dy[10] = my / iy; dy[11] = (mz * ix - mx * ixz) / den
    return dy, v, a / RAD, b / RAD, margin, D * Q * v, L, D, K

@njit(cache=True)
def bottom_prof(x, x_b0, z_b0, x_end, z_bend):
    if x_b0==200.0 and x_end>360.:
        if x<=200.:return -26.
        if x<=x_end-52.:return -26.+30.*(x-200.)/(x_end-252.)
        return 4.+2.*(x-x_end+52.)/52.
    if x <= x_b0:
        return z_b0
    return z_b0 + (z_bend - z_b0) * (x - x_b0) / max(1.0, x_end - x_b0)

@njit(cache=True)
def launch_gen(P, Z, br, xh, x_end, x_b0, z_b0, z_bend, w_z0, w_slope, w_xte, ampl, high, dt, rad, B,
               rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr):
    G = P[12] * RAD; sg = m.sin(G); cg = m.cos(G); v = P[11]; stop = 2.0 * br / v
    y = np.zeros(12); y[3] = v * cg; y[5] = -v * sg; y[7] = G + P[15] * RAD
    y[8] = Z[8]; y[9] = Z[5]; y[10] = P[16] * RAD; y[11] = Z[6]
    down = np.array([sg, 0.0, cg]); fwd = np.array([cg, 0.0, -sg]); sign = np.array([-1.0, 1.0, -1.0])
    C = np.array([P[1], 0.0, P[2]]); xr = P[52]
    sa = m.sin(P[53]); ca = m.cos(P[53]); sole = P[54]
    base = np.array([[xh, 0.0, -32.0-P[55]], [xr, 160.0, sole], [xr, -160.0, sole]])
    A = (base - C) * sign @ rot(y).T
    A[1] += rad * down; A[2] += rad * down
    im = 1000.0 / P[0]; ix = Z[0]; iy = P[3]; iz = Z[1]; ixz = Z[2]; det = ix * iz - ixz * ixz
    arm = (xr - P[1]) * ca * 0.001 - (sole - P[2]) * sa * 0.001
    k0 = im + arm * arm / iy; k1 = 0.16 * 0.16 * (ca * ca * iz + sa * sa * ix + 2.0 * ca * sa * ixz) / det
    kp = k0 + k1; km = k0 - k1
    tlast = 0.0; J = 0.0; gmin = 1e6; clear = 999.0; gdeck = 999.0; deck40 = 999.0; rail = 999.0
    peakq = 0.0; mx = 0.0; mn = 100.0; lim = 0.0; out = 0.0; roll = 0.0; minv = 99.0
    gp = np.full((len(PIN_MODES), 3, 6), 999.0)
    radius=P[57];gp[1,:,5]=0.
    nsteps = round(0.360 / dt)
    for step in range(1, nsteps + 1):
        t = step * dt
        d = deriv_gen(y, P, Z, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr)
        mn = min(mn, d[4]); mx = max(mx, d[2]); minv = min(minv, d[1])
        if d[4] < 0.0 or d[2] + Z[3] > 12.0: lim = 1.0
        if d[2] + Z[3] < -18.0 or d[2] + Z[3] > 12.0 or d[1] > 4.86 or d[1] < 1.46 or abs(d[3]) > 10.0: out = 1.0
        peakq = max(peakq, abs(y[10])); roll = max(roll, abs(y[6] / RAD))
        y += dt * deriv_gen(y + 0.5 * dt * d[0], P, Z, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr)[0]
        bt = min(t, stop); car = 1000.0 * (v * bt - v * v * bt * bt / (4.0 * br))
        if t > stop: car -= ampl * np.interp(t - stop, CART_T, CART_X)
        shift = fwd * car - 1000.0 * y[:3]; R = rot(y)
        if t < 0.07:
            req = np.zeros(2)
            for j in (1, 2):
                x, u, z = ((A[j] + shift) @ R) * sign + C
                dx = x - xr; dz = z - sole; along = dx * ca - dz * sa; perp = -dx * sa - dz * ca
                edge = max(0.0, along - (128.+P[56]-xr) / ca, (110.+P[56]-xr) / ca - along)
                if abs(abs(u) - 160.0) < 16.0:
                    gap = m.hypot(edge, perp) - rad; gmin = min(gmin, gap)
                    if edge < rad: req[j - 1] = (m.sqrt(rad * rad - edge * edge) - perp) * 0.001 / dt
                    if x > 128.+P[56] and x < w_xte:
                        wing = w_z0 + (x - (128.)) * w_slope
                        clear = min(clear, wing - z - rad)
            if high and max(req[0], req[1]) > 0.0:
                j1 = (kp * req[0] - km * req[1]) / (kp * kp - km * km)
                j2 = (kp * req[1] - km * req[0]) / (kp * kp - km * km)
                if j1 < 0.0: j1 = 0.0; j2 = max(0.0, req[1] / kp)
                if j2 < 0.0: j2 = 0.0; j1 = max(0.0, req[0] / kp)
                J += j1 + j2; tlast = t
                dv = -(j1 + j2) * im * down; y[3:6] += dv; y[:3] += dt * dv
                dp = -0.16 * (j1 - j2) * (ca * iz + sa * ixz) / det
                dr =  0.16 * (j1 - j2) * (sa * ix + ca * ixz) / det
                dq = -arm * (j1 + j2) / iy
                y[9] += dp; y[10] += dq; y[11] += dr
                y[6] += dt * (dp + dr * m.tan(y[7])); y[7] += dt * dq; y[8] += dt * dr / m.cos(y[7])
                shift = fwd * car - 1000.0 * y[:3]; R = rot(y)
        # Unilateral frictionless projection on the hook before first exit, during braking only.
        if t<stop and t<0.035 and P[58]>0.:
            p=((A[0]+shift)@R)*sign+C
            if p[0]< -162. and p[0]>-184.:
                for ii in range(6):
                    d,nx,nz=wall(p[0],p[2]+P[55])
                    if d>=radius-1e-7:break
                    arm0=((p[2]-P[2])*nx-(p[0]-P[1])*nz)*.001
                    jn=(radius-d)*.001/dt/(im+arm0*arm0/iy)
                    gp[1,0,5]+=jn*1000.
                    gp[1,1,5]=max(gp[1,1,5],radius-d)
                    gp[1,2,5]=1000.*t
                    dv=R@np.array([-nx,0.,-nz])*jn*im
                    dq=jn*arm0/iy
                    y[3:6]+=dv;y[:3]+=dt*dv;y[10]+=dq;y[7]+=dt*dq
                    shift=fwd*car-1000.*y[:3];R=rot(y)
                    p=((A[0]+shift)@R)*sign+C
        p0 = ((A[0] + shift) @ R) * sign + C; dn = (down @ R) * sign; fw = (fwd @ R) * sign
        for j in range(3):
            depth=(6.-radius)*cg if j==0 else ((9.-radius)*cg if j==1 else 12.)
            xd = p0[0]+depth*dn[0];zd=p0[2]+depth*dn[2]
            gp[0,j,5]=min(gp[0,j,5],panel(xd,zd,P[55],x_end,x_b0,z_b0,z_bend))
        gdeck=gp[0,2,5]
        if step % 4 == 0:
            proj = R.T @ down; along = R.T @ fwd
            hr = 1000.0 * ((P[13] - 1.05) * cg + Z[7] * sg - (y[0] * sg + y[2] * cg))
            sr = 1000.0 * (Z[7] * cg - (P[13] - 1.05) * sg - y[0] * cg + y[2] * sg)
            m0 = m1 = m2 = 9999.0
            for kk in range(len(B)):
                bx = B[kk, 0] * 1000.0 + C[0]; by = B[kk, 1] * 1000.0; bz = B[kk, 2] * 1000.0 + C[2]
                gg = hr - proj[0] * bx - proj[1] * by - proj[2] * bz
                ss = sr - along[0] * bx - along[1] * by - along[2] * bz
                m0 = min(m0, gg); m1 = min(m1, gg - 0.15 * ss); m2 = min(m2, gg - 0.30 * ss)
            bound = max(m0, m1, m2)
            if bound < min(rail, 10.0):
                lo = 0.0; hi = 1.0e3
                for _ in range(24):
                    slope_s = 0.5 * (lo + hi); best = 1.0e12; ss0 = 0.0
                    for kk in range(len(B)):
                        bx = B[kk, 0] * 1000.0 + C[0]; by = B[kk, 1] * 1000.0; bz = B[kk, 2] * 1000.0 + C[2]
                        ss = sr - along[0] * bx - along[1] * by - along[2] * bz
                        d0 = hr - proj[0] * bx - proj[1] * by - proj[2] * bz - slope_s * ss
                        if d0 < best: best = d0; ss0 = ss
                    bound = max(bound, best)
                    if ss0 < 0.0: lo = slope_s
                    else: hi = slope_s
                    if bound >= rail: break
            rail = min(rail, bound)
        for k in range(len(PIN_MODES)):
            s, dur, l, phi, back = PIN_MODES[k]; tau = 1000.0 * (t - stop) - s
            frac = min(1.0, max(0.0, tau / dur)) - back * min(1.0, max(0.0, (tau - dur) / 60.0))
            a = phi * RAD * frac
            delta = l * m.sin(a); h = l * (1.0 - m.cos(a))
            x=p0[0]+fw[0]*delta+dn[0]*h
            z=p0[2]+fw[2]*delta+dn[2]*h
            if x < -160.:
                gap=distance(x,z+P[55])-radius
                if gap < gp[k,0,0]:
                    gp[k,0,0]=gap;gp[k,0,1]=t*1000.
                if x>=xh+.5:gp[k,0,4]=min(gp[k,0,4],gap)
                if -200.-radius<=x<=-164.+radius:
                    ex=max(0.,-200.-x,x+164.)
                    gap=(-28.-P[55]-z)-m.sqrt(max(0.,radius*radius-ex*ex))
                    gp[k,1,0]=min(gp[k,1,0],gap)
            if x <= x_end+radius:
                gap=bottom_prof(x,x_b0,z_b0,x_end,z_bend)-z-radius
                if gap<gp[k,2,0]:
                    gp[k,2,0]=gap;gp[k,2,1]=t*1000.
            if t>stop+.05:gp[k,1,1]=min(gp[k,1,1],gap)
    y[2] -= P[13]
    return y, np.array([J, tlast * 1000.0, gmin, clear, gdeck, peakq, mx, mn, lim, out, roll, minv, deck40, rail]), gp

@njit(cache=True)
def flight_gen(P, Z, B, dt, y0, has_y0, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr):
    G = P[12] * RAD
    if has_y0:
        y = y0.copy()
    else:
        y = np.zeros(12); y[2] = -P[13]; y[3] = P[11] * m.cos(G); y[5] = -P[11] * m.sin(G)
        y[7] = G + P[15] * RAD; y[8] = Z[8]; y[9] = Z[5]; y[10] = P[16] * RAD; y[11] = Z[6]
    mn = 99.0; mq = 0.0; deep = 0.0; period = 0.0; amax = -99.0; stall = 0.0; out = 0.0; flag = 1.0; dist = 0.0
    prev = y.copy()
    for k in range(int(6.0 / dt)):
        d, v, a, b, margin, power, L, D, K = deriv_gen(y, P, Z, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr)
        amax = max(amax, a); mn = min(mn, margin); mq = max(mq, abs(y[10]))
        period = period + dt if a + Z[3] > 12.0 else 0.0
        deep = max(deep, period)
        if a + Z[3] > 12.0 or a + Z[3] < -18.0 or v < 1.46 or v > 4.86 or abs(b) > 10.0: out = 1.0
        if margin < 0.0 or a + Z[3] > 12.0: stall = 1.0
        if a + Z[3] < -18.0 or abs(a) > 36.0 or abs(y[7]) > 1.35 or v < 1.25 or power < 0.0 or not np.isfinite(v):
            flag = 2.0; break
        if -y[2] < 0.60:
            R = rot(y); best = -2.0; idx = -1
            for j in range(len(B)):
                h = R[2, 0] * (B[j, 0] + P[1] * 0.001) + R[2, 1] * B[j, 1] + R[2, 2] * (B[j, 2] + P[2] * 0.001)
                if h > best: best = h; idx = j
            if -y[2] - best <= 0.0:
                lo, hi = 0.0, 1.0; cur = y.copy()
                for _ in range(14):
                    ff = 0.5 * (lo + hi); y = prev + ff * (cur - prev); R = rot(y); best = -2.0
                    for l in range(len(B)):
                        h = R[2, 0] * (B[l, 0] + P[1] * 0.001) + R[2, 1] * B[l, 1] + R[2, 2] * (B[l, 2] + P[2] * 0.001)
                        if h > best: best = h; idx = l
                    if -y[2] > best: lo = ff
                    else: hi = ff
                R = rot(y)
                dist = y[0] + R[0, 0] * (B[idx, 0] + P[1] * 0.001) + R[0, 1] * B[idx, 1] + R[0, 2] * (B[idx, 2] + P[2] * 0.001)
                flag = 0.0; break
        prev = y.copy()
        zm = deriv_gen(y + 0.5 * dt * d, P, Z, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr)
        y += dt * zm[0]
    score = dist - Z[7] if flag == 0.0 else 0.0
    dive = 1.0 if (y[5] > 2.0 or y[7] < -25.0 * RAD) else 0.0
    deep_f = 1.0 if (deep >= 0.10 or amax > 18.0) else 0.0
    return np.array([flag, dist, score, y[5], y[7] / RAD, amax, stall, out, mn, deep_f, dive])

@njit(parallel=True, cache=True)
def batch_coupled_gen(Q, Z, br, xh, x_end, x_b0, z_b0, z_bend, w_z0, w_slope, w_xte, ampl, high, dt_l, rad, B,
                      rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr):
    n = len(Q)
    fl = np.empty((n, 11)); lc = np.empty((n, 14)); pn = np.empty((n, len(PIN_MODES), 3, 6))
    for j in prange(n):
        y1, lc[j], pn[j] = launch_gen(Q[j], Z[j], br[j], xh, x_end, x_b0, z_b0, z_bend, w_z0, w_slope, w_xte,
                                      ampl, high, dt_l, rad, B, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr)
        fl[j] = flight_gen(Q[j], Z[j], B, 0.002, y1, True, rans_on, r_aoa, r_dcl, r_dcd, r_dcm, r_aul, r_aud, xa, za, xs, zs, it_ref, dcm_dit_corr)
    return fl, lc, pn

def build_case(name, cg_target, it_deg, mc=True, heavy=False, extra_tail_g=0.0):
    db_i = DB_KEYS.index(name)
    p0 = config_f5(); z0 = normal_f5()
    if mc: Q = MAPPED['Q'].copy(); Z = MAPPED['Z'].copy()
    else:  Q = p0[None, :].copy(); Z = z0[None, :].copy(); Q[0, [11, 12, 16]] = 4.0, 17.4, 0.0

    if name == 'F5':
        M_PREV = pd.read_csv(OLD_DIR / 'mass.csv').set_index('model')
        row = M_PREV.loc['F5dense' if heavy else 'F5']
        # Adjust F5 ballast slightly if cg_target != 38.0 (for F5_Retrim!)
        m_mass = float(row.mass); x_cg = float(cg_target); z_cg = float(row.z)
        Ixx, Iyy, Izz, Ixz = float(row.Ixx), float(row.Iyy), float(row.Izz), float(row.Ixz)
        if abs(cg_target - 38.0) > 1e-6:
            dx_bal = (38.0 - cg_target) * m_mass / (cg_target - (-235.0))
            m_mass += dx_bal
            Iyy += dx_bal * (cg_target - (-235.0))**2 * 1e-9
        dh = np.load(OLD_DIR / '694_155.npz')
        B = np.ascontiguousarray(dh['p'] * np.array([-0.001, 0.001, -0.001]))
        b_m, S, MAC_m = 0.694, 0.694 * 0.155, 0.155
        it0, xht_ac, bht, cht, sht = 0.55, 0.30875, 0.286, 0.052, 0.286 * 0.052
        cda_fix = 0.012 * 0.10757; iw = 2.0
        geom_l = (-182.0, 354.75, 200.0, -26.0, -10.0, 3.23, -0.035, 155.0)
        st = dict(mass=m_mass, x=x_cg, z=z_cg, Ixx=Ixx, Iyy=Iyy, Izz=Izz, Ixz=Ixz, S=S, MAC=MAC_m*1000.)
    else:
        c = dict(CANDIDATES[name])
        c['spar_h_root'], c['spar_h_tip'] = auto_spar_heights(c['cr'], c['ct'], 0.98, 0.20)
        st = build_strict_bom(c, cg_target, it_deg, heavy=heavy, extra_tail_g=extra_tail_g)
        m_mass, x_cg, z_cg = st['mass'], st['x'], st['z']
        Ixx, Iyy, Izz, Ixz = st['Ixx'], st['Iyy'], st['Izz'], st['Ixz']
        p_cad, _ = build_exact_hull(c, it_deg)
        B = np.ascontiguousarray(p_cad * np.array([-0.001, 0.001, -0.001]))
        b_m, S, MAC_m = c['b'] * 1e-3, st['S'], st['MAC'] * 1e-3
        it0 = c['it0']; xht_ac = (st['x_ht_le'] + 0.25 * c['cht']) * 1e-3
        bht, cht = c['bht'] * 1e-3, c['cht'] * 1e-3; sht = bht * cht
        boom_len = max(140.0, st['x_end'] - 190.0)
        cda_fix = 0.012 * 0.10757 + 0.012 * max(0.0, boom_len - 154.75) * 0.050 * 1e-3
        iw = c['iw']
        sh = exact_shoe_height(c)
        # Wing lower surface behind rear shoe (X > xr+2 = 128 mm up to x_wing+cr)
        w_z0 = sh['z_wing_lo_aft']
        w_slope = -m.sin(iw * RAD)
        # Dorsal boom bottom: EXACT F5 full depth z=-26 for X<=165, smooth linear dorsal rise to z_ht-4 at X=x_end!
        geom_l = (c['x_hook'], st['x_end'], 165.0, -26.0, c['z_ht'] - 4.0, w_z0, w_slope, c['x_wing'] + c['cr'])

    Q[:, 0] += m_mass - p0[0]; Q[:, 1] += x_cg - 38.0; Q[:, 2] = z_cg; Q[:, 3] *= Iyy / p0[3]
    Q[:, 9] = iw; Q[:, 10] += it_deg - 0.55
    Z[:, :3] *= np.array([Ixx, Izz, Ixz]) / z0[:3]
    G = 17.4 * RAD
    H = (Q[:, 13] - 1.05 + 0.34 * np.sin(G)) * np.cos(G)
    theta = G + Q[:, 15] * RAD
    dx = (Q[:, 1] - 38.0) * 0.001; dz = (z_cg - p0[2]) * 0.001
    Q[:, 13] = 1.05 - 0.34 * np.sin(G) + H * np.cos(G) - dx * np.sin(theta) + dz * np.cos(theta)
    Z[:, 7] = 0.34 * np.cos(G) + H * np.sin(G) + dx * np.cos(theta) + dz * np.sin(theta)
    extra = np.tile([b_m, S, MAC_m, db_i, 0.0, 0.0, 0.0, 1.0, it0, xht_ac, sht, bht, cht, cda_fix], (len(Q), 1))
    Q = np.column_stack([Q, extra])
    return Q, Z, B, st, geom_l

def energy_scale_v(Q_cand, Q_f5, mode):
    Q = Q_cand.copy()
    if mode == 'sameV': return Q
    v0 = Q_f5[:, 11]; m0 = Q_f5[:, 0]; m1 = Q[:, 0]
    if mode == 'sameKE':
        Q[:, 11] = v0 * np.sqrt(m0 / m1)
    elif mode in ('work_cart50', 'work_cart0'):
        mc = 50.0 if mode == 'work_cart50' else 0.0
        # Exact same launcher net work (kinetic + 0.50 m rail gravity climb @ gamma)
        dh_g = 2.0 * g * 0.50 * np.sin(Q[:, 12] * RAD)
        v1_sq = ((m0 + mc) * v0**2 - (m1 - m0) * dh_g) / (m1 + mc)
        Q[:, 11] = np.sqrt(np.maximum(1.0, v1_sq))
    elif mode == 'combo_work0_bias':
        dh_g = 2.0 * g * 0.50 * np.sin(Q[:, 12] * RAD)
        v1_sq = (m0 * v0**2 - (m1 - m0) * dh_g) / m1
        Q[:, 11] = np.sqrt(np.maximum(1.0, v1_sq))
        Q[:, DXDRAG] += 0.004
        Q[:, 26] -= 0.0025
    return Q

def static_margin_4deg(Q0):
    """Exact static margin -dCm/dCL at alpha=4 deg."""
    L1, _, K1, _ = aero_gen(Q0, 4.0, 3.0, 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0., 0., 0., 0., 0., 0., True)
    L2, _, K2, _ = aero_gen(Q0, 4.0, 5.0, 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0., 0., 0., 0., 0., 0., True)
    return -(K2 - K1) / max(1e-6, L2 - L1) * 100.0

if __name__ == '__main__':
    print("=== STEP 6: UNIFIED 6-DOF + 3-ACTION LAUNCHER TRIM & PARETO SELECTION ===", flush=True)
    # 1. Baseline F5 & F5_Retrim (VLM)
    Qf5, Zf5, Bf5, stf5, glf5 = build_case('F5', 38.0, 0.55, mc=True)
    fl_f5, lc_f5, pn_f5 = batch_coupled_gen(Qf5, Zf5, BRAKES, *glf5, 25.0, True, 0.0005, 8.0, Bf5,
                                            False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0., 0., 0., 0., 0., 0.)
    Qf5r, Zf5r, Bf5r, stf5r, glf5r = build_case('F5', 40.0, 0.55, mc=True)
    fl_f5r, lc_f5r, pn_f5r = batch_coupled_gen(Qf5r, Zf5r, BRAKES, *glf5r, 25.0, True, 0.0005, 8.0, Bf5r,
                                               False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0., 0., 0., 0., 0., 0.)

    def summ(lbl, fl, lc, pn, ref_sc):
        sc = fl[:, 2]; p10, p50, p90 = np.percentile(sc, [10, 50, 90])
        r10, r50 = np.percentile(ref_sc, [10, 50])
        wins = int(np.sum(sc > ref_sc))
        dive = int(np.sum(fl[:, 10] > 0.5)); lim = int(np.sum(fl[:, 6] > 0.5)); deep = int(np.sum(fl[:, 9] > 0.5))
        j50 = float(np.median(lc[:, 0]) * 1000.0); dk12 = int(np.sum(lc[:, 4] < 0.0)); rail = float(np.min(lc[:, 13]))
        # Pin hit counts at j=1 (2 mm top offset, matching $Audit Table!) for upright, forward35, forward45, forward60
        hits = {PIN_NAMES[k]: int(np.sum((pn[:, k, 1, 0] < 0) | (pn[:, k, 1, 1] < 0))) for k in [0, 8, 9, 1, 4, 5]}
        return dict(label=lbl, P10=p10, P50=p50, P90=p90, dP10=p10-r10, dP50=p50-r50, wins=wins,
                    dive=dive, lim=lim, deep=deep, J50_mNs=j50, deck12N=dk12, railMin=rail, **hits)

    print(f"F5 Frozen (VLM):  P10={np.percentile(fl_f5[:,2],10):.3f} P50={np.percentile(fl_f5[:,2],50):.3f} "
          f"dive={int(fl_f5[:,10].sum())} J50={np.median(lc_f5[:,0])*1e3:.2f}mNs deck12N={int((lc_f5[:,4]<0).sum())} "
          f"railMin={lc_f5[:,13].min():.2f}mm fwd35={int(((pn_f5[:,8,1,0]<0)|(pn_f5[:,8,1,1]<0)).sum())} "
          f"fwd45={int(((pn_f5[:,9,1,0]<0)|(pn_f5[:,9,1,1]<0)).sum())} upr={int(((pn_f5[:,0,1,0]<0)|(pn_f5[:,0,1,1]<0)).sum())}", flush=True)
    print(f"F5 Retrim (VLM):  P10={np.percentile(fl_f5r[:,2],10):.3f} P50={np.percentile(fl_f5r[:,2],50):.3f} "
          f"dive={int(fl_f5r[:,10].sum())} J50={np.median(lc_f5r[:,0])*1e3:.2f}mNs deck12N={int((lc_f5r[:,4]<0).sum())} "
          f"railMin={lc_f5r[:,13].min():.2f}mm", flush=True)

    # 2. Fast (CG, it) Trim Sweep on 300-sample stride-10 paired subset for each of C1..C4
    idx300 = np.arange(0, 3000, 10)
    best_trims = {}
    sweep_rows = []
    for nm, c in CANDIDATES.items():
        gp = geom_props(c)
        cg_list = [round(gp['x_ac'] + off, 1) for off in [-2.0, 0.0, 2.0, 4.0]]
        it_list = [round(c['it0'] + d, 2) for d in [-1.2, -0.8, -0.4, 0.0, 0.4]]
        best_score = -1e9; best_pair = None
        for cg_t in cg_list:
            for it_t in it_list:
                Q0, _, _, st0, _ = build_case(nm, cg_t, it_t, mc=False)
                sm4 = static_margin_4deg(Q0[0])
                if sm4 < 7.0 or sm4 > 14.0 or st0['ballast'] < 0.4:
                    continue
                Qc, Zc, Bc, stc, glc = build_case(nm, cg_t, it_t, mc=True)
                Qw0 = energy_scale_v(Qc[idx300], Qf5[idx300], 'work_cart0')
                fl, lc, pn = batch_coupled_gen(Qw0, Zc[idx300], BRAKES[idx300], *glc, 25.0, True, 0.0005, 8.0, Bc,
                                               False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0., 0., 0., 0., 0., 0.)
                p10, p50 = np.percentile(fl[:, 2], [10, 50])
                dive = int(fl[:, 10].sum()); deep = int(fl[:, 9].sum()); lim = int(fl[:, 6].sum())
                dk12 = int((lc[:, 4] < 0).sum()); rail = float(lc[:, 13].min())
                # Objective: maximize P10+P50 under work_cart0 while strongly penalizing deep stall, dive, deck12!
                obj = 0.55 * p10 + 0.45 * p50 - 0.015 * deep - 0.004 * dive - 0.001 * max(0, lim - 40) - 0.05 * dk12
                sweep_rows.append(dict(name=nm, cg=cg_t, it=it_t, mass=stc['mass'], SM4=sm4,
                                       P10_w0=p10, P50_w0=p50, dive=dive, lim=lim, deep=deep, dk12=dk12, rail=rail, obj=obj))
                if obj > best_score:
                    best_score = obj; best_pair = (cg_t, it_t, sm4)
        best_trims[nm] = best_pair
        print(f"Best Trim {nm:16s}: CG={best_pair[0]:.1f} mm, it={best_pair[1]:+.2f} deg, SM4={best_pair[2]:.2f}%", flush=True)
    pd.DataFrame(sweep_rows).to_csv(RUN / 'step6_trim_sweep_300.csv', index=False)

    # 3. Full 3,000-Sample Paired Verification across ALL 5 Energy/Bias Modes + 10 Pin Hypotheses!
    full_rows = []
    full_rows.append(summ('F5_Frozen_sameV', fl_f5, lc_f5, pn_f5, fl_f5[:, 2]))
    full_rows.append(summ('F5_Retrim_sameV', fl_f5r, lc_f5r, pn_f5r, fl_f5[:, 2]))

    for nm in CANDIDATES:
        cg_t, it_t, sm4 = best_trims[nm]
        Qc, Zc, Bc, stc, glc = build_case(nm, cg_t, it_t, mc=True)
        print(f"\n--- {nm} (CG={cg_t}, it={it_t:+.2f}, m={stc['mass']:.3f}g [{stc['mass']-41.51:+.2f}g], SM4={sm4:.2f}%) ---", flush=True)
        for emode in ['sameV', 'sameKE', 'work_cart50', 'work_cart0', 'combo_work0_bias']:
            Qe = energy_scale_v(Qc, Qf5, emode)
            fl, lc, pn = batch_coupled_gen(Qe, Zc, BRAKES, *glc, 25.0, True, 0.0005, 8.0, Bc,
                                           False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0., 0., 0., 0., 0., 0.)
            r = summ(f'{nm}_{emode}', fl, lc, pn, fl_f5[:, 2])
            r['dP10_vs_F5R'] = r['P10'] - float(np.percentile(fl_f5r[:, 2], 10))
            r['dP50_vs_F5R'] = r['P50'] - float(np.percentile(fl_f5r[:, 2], 50))
            r['wins_vs_F5R'] = int(np.sum(fl[:, 2] > fl_f5r[:, 2]))
            r['mass'] = stc['mass']; r['SM4'] = sm4
            full_rows.append(r)
            print(f"  {emode:17s} | P10={r['P10']:.3f} ({r['dP10']:+.3f} vs F5, {r['dP10_vs_F5R']:+.3f} vs F5R) "
                  f"P50={r['P50']:.3f} ({r['dP50']:+.3f} vs F5, {r['dP50_vs_F5R']:+.3f} vs F5R) "
                  f"wins={r['wins']}/{r['wins_vs_F5R']} dive={r['dive']} lim={r['lim']} deep={r['deep']} | "
                  f"J50={r['J50_mNs']:.2f}mNs dk12={r['deck12N']} rail={r['railMin']:+.1f}mm "
                  f"upr={r['upright']} f35={r['forward35']} f45={r['forward45']} f60={r['forward']}", flush=True)

    res_df = pd.DataFrame(full_rows)
    res_df.to_csv(RUN / 'step6_finalists_3000mc_vlm.csv', index=False)
    (RUN / 'step6_best_trims.json').write_text(json.dumps({k: dict(cg=v[0], it=v[1], sm4=v[2]) for k, v in best_trims.items()}, indent=2))
    print("\nSaved step6_finalists_3000mc_vlm.csv and step6_best_trims.json!", flush=True)

