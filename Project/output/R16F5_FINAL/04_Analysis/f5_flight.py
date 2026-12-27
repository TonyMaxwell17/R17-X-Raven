import math as m, numpy as np, pandas as pd
from numba import njit, prange
from scipy.spatial import ConvexHull
from f5_config import HERE, F5_PARAMS, load_f5_state, load_f5_mass, cond_height

g = 9.80665
rad = np.pi / 180.0

# Load verified F4 aerodynamic database (identical wing/tail geometry: S=0.10757, b=0.694, c=0.155, HT 286x52x3.80 +0.55)
_F4NPZ = np.load(HERE / 'new.npz')
grid = np.ascontiguousarray(_F4NPZ['a'], dtype=np.float64)
base4 = np.ascontiguousarray(_F4NPZ['b'], dtype=np.float64)
rate4 = np.ascontiguousarray(_F4NPZ['r'], dtype=np.float64)
LIMS = np.array([[0.6685, 0.7752, 0.868, 0.9279], [0.9004, 0.9397, 0.9722, 1.0083]], dtype=np.float64)

@njit(cache=False)
def atRe(y, re):
    if re <= 18000.0:
        return y[0] + max(0.0, (re - 14000.0) / 4000.0) * (y[1] - y[0])
    if re <= 23000.0:
        return y[1] + (re - 18000.0) / 5000.0 * (y[2] - y[1])
    return y[2] + min(1.0, (re - 23000.0) / 6000.0) * (y[3] - y[2])

@njit(cache=False)
def aero_f5(P, v, A, q, soft):
    mass, x, z, I, f, c, b, h, arm, iw, it = P[:11]
    damp, model, kL, k1, k2, visc, db, dm, dtail = P[19:28]
    r = b * h / (694.0 * c)
    vh = r * arm / c
    # Always use F4/F5 polar4+slope4 database (no P[37]==12 hack!)
    ix = min(10, max(0, np.searchsorted(grid, A) - 1))
    frac = max(0.0, min(1.0, (A - grid[ix]) / (grid[ix + 1] - grid[ix])))
    a = np.empty(63)
    rate = np.empty(63)
    for k in range(63):
        rate[k] = (1.0 - frac) * rate4[ix, k] + frac * rate4[ix + 1, k]
        a[k] = (1.0 - frac) * base4[ix, k] + frac * base4[ix + 1, k] + (it - 0.55) * rate[k]
    L0 = a[0]; D0 = a[1]; Di = a[2]; Cm = a[3]; fz = a[4]; ct0 = a[5]; pk = a[6]
    slope = rate[5]
    re = v * 1.2 * c * 0.001 / 1.81e-5
    limit = atRe(LIMS[int(model)], re) + db
    loss = 0.0; extra = 0.0
    if soft and (pk > limit or A < -4.0):
        for k in range(7, 63):
            loc = a[k]
            de = max(0.0, loc - limit) + min(0.0, loc - P[31])
            loss += de
            extra += abs(de) * (k1 + k2 * abs(de))
        loss *= kL / 56.0
        extra /= 56.0
        if P[28] < 0 and pk > limit:
            de = pk - limit
            loss = kL * de
            extra = de * (k1 + k2 * de)
    w = min(1.0, max(0.0, (-8.0 - A) / 8.0))
    ctlim = P[30]
    dq = damp * q * (arm + c / 4.0 - x) * 0.001 / (rad * v)
    ct = max(-ctlim, min(ctlim, (ct0 + slope * (dq + 5.45 * max(0.0, P[28]) * loss)) * dtail))
    sn = m.sin(A * rad); cs = m.cos(A * rad)
    wing = L0 - r * ct0 - loss
    dw = (max(-18.0, min(12.0, A)) + it - ct0 / slope - 5.45 * loss) * rad
    drag = D0 * (3.75 / v) ** 0.4 + Di + extra + r * ((ct * ct - ct0 * ct0) * h / b / (m.pi * 0.85) + dw * (ct - ct0))
    C25 = Cm + 0.25 * fz + vh * ct0
    if w > 0.0:
        aa0 = (A + iw) * rad
        wing = wing * (1.0 - w) + w * P[32] * m.sin(2.0 * aa0)
        drag = drag * (1.0 - w) + w * (0.09 + 1.9 * m.sin(aa0) ** 2 + 0.08 * r) * P[33]
        C25 = C25 * (1.0 - w) + w * P[34]
    L = wing + r * ct
    drag += visc * min(1.0, (wing / 0.6) ** 2) + P[35]
    K = C25 + dm - vh * ct + (x / c - 0.25) * (L * cs + drag * sn) - z / c * (drag * cs - L * sn)
    if A > 12.0:
        w2 = min(1.0, (A - 12.0) / 12.0)
        L = (1.0 - w2) * L + w2 * m.sin(2.0 * A * rad)
        drag = (1.0 - w2) * drag + w2 * (0.08 + 1.7 * sn * sn)
        K = (1.0 - w2) * K + w2 * (-0.22 * m.sin(2.0 * A * rad) - 0.005 * dq)
    return L, drag, K, limit - pk, ct, A, pk

@njit(cache=False)
def trim_f5(P, v):
    a = 3.0
    for _ in range(10):
        s = aero_f5(P, v, a, 0.0, False)[2]
        f = (aero_f5(P, v, a + 0.05, 0.0, False)[2] - aero_f5(P, v, a - 0.05, 0.0, False)[2]) / 0.1
        if abs(f) < 1e-6:
            break
        a = min(10.0, max(-3.0, a - s / f))
        if abs(s) < 1e-9:
            break
    return a

@njit(cache=False)
def steadystate_f5(P):
    v = 3.4
    for _ in range(10):
        a = trim_f5(P, v)
        L, D, K, margin, ct, ae, peak = aero_f5(P, v, a, 0.0, False)
        drag = D * (1.0 + P[18]) + P[14]
        v = m.sqrt(P[0] * 0.001 * g / (0.6 * 0.000694 * P[5] * m.hypot(L, drag)))
    lo = aero_f5(P, v, a - 0.25, 0.0, False)
    hi = aero_f5(P, v, a + 0.25, 0.0, False)
    return np.array([v, a, L, drag, L / drag, K, -(hi[2] - lo[2]) / (hi[0] - lo[0]), ct, margin, ae])

@njit(cache=False)
def rot(y):
    p, t, u = y[6], y[7], y[8]
    a, b = m.sin(p), m.cos(p)
    c, d = m.sin(t), m.cos(t)
    e, f = m.sin(u), m.cos(u)
    return np.array([[f * d, f * c * a - e * b, f * c * b + e * a],
                     [e * d, e * c * a + f * b, e * c * b - f * a],
                     [-c, d * a, d * b]])

@njit(cache=False)
def deriv_f5(y, P, Z):
    R = rot(y)
    U = R.T @ y[3:6]
    v = m.sqrt(U[0] * U[0] + U[1] * U[1] + U[2] * U[2])
    a = m.atan2(U[2], U[0])
    b = m.asin(max(-1.0, min(1.0, U[1] / v)))
    p, q, r = y[9], y[10], y[11]
    L, D, K, margin, ct, ae, pk = aero_f5(P, v, a / rad + Z[3], q, True)
    D = D * (1.0 + P[18]) + P[14]
    ph = 0.694 * p / (2.0 * v)
    rh = 0.694 * r / (2.0 * v)
    Y = -0.17730 * (b - 2.0 * 0.277 / 0.694 * rh)
    Cl = -0.09302 * b - 0.59 * ph + 0.15 * L * rh - 0.45 * Z[4] * rad
    Cn = 0.06536 * (b - 2.0 * 0.277 / 0.694 * rh) - 0.012 * rh
    ca, sa, cb, sb = m.cos(a), m.sin(a), m.cos(b), m.sin(b)
    Q = 0.6 * 0.10757 * v * v
    acc = R @ np.array([-D * ca * cb + L * sa - Y * ca * sb, -D * sb + Y * cb, -D * sa * cb - L * ca - Y * sa * sb]) * Q / (0.001 * P[0])
    acc[2] += g
    ix, iz, ixz = Z[0], Z[1], Z[2]
    iy = P[3]
    hx = ix * p + ixz * r
    hz = iz * r + ixz * p
    mx = 0.694 * Q * Cl - q * hz + r * iy * q
    my = 0.155 * Q * K - r * hx + p * hz
    mz = 0.694 * Q * Cn - p * iy * q + q * hx
    den = ix * iz - ixz * ixz
    w = q * m.sin(y[6]) + r * m.cos(y[6])
    dy = np.empty(12)
    dy[0] = y[3]; dy[1] = y[4]; dy[2] = y[5]
    dy[3] = acc[0]; dy[4] = acc[1]; dy[5] = acc[2]
    dy[6] = p + w * m.tan(y[7])
    dy[7] = q * m.cos(y[6]) - r * m.sin(y[6])
    dy[8] = w / m.cos(y[7])
    dy[9] = (mx * iz - mz * ixz) / den
    dy[10] = my / iy
    dy[11] = (mz * ix - mx * ixz) / den
    return dy, v, a / rad, b / rad, margin, D * Q * v, L, D, K

@njit(cache=False)
def run_f5(P, Z, B, dt, tr):
    G = P[12] * rad
    mn = 99.0; dur = 0.0; mq = 0.0; deep = 0.0; period = 0.0; nz = 0.0; negative = 0.0
    y = np.zeros(12)
    y[2] = -P[13]
    y[3] = P[11] * m.cos(G)
    y[5] = -P[11] * m.sin(G)
    y[7] = G + P[15] * rad
    y[8] = Z[8]; y[9] = Z[5]; y[10] = P[16] * rad; y[11] = Z[6]
    e0 = P[0] * 0.001 * (g * P[13] + P[11] ** 2 / 2.0)
    work = 0.0; outside = 0.0; stall = 0.0; amax = -99.0; roll = 0.0; flag = 1.0; touch = -1
    prev = y.copy(); gap = 2.0; last = 0.0; res = 0.0; N = 0; dist = 0.0; minv = 10.0; peak = 0.0
    for k in range(int(5.0 / dt)):
        d, v, a, b, margin, power, L, D, K = deriv_f5(y, P, Z)
        t = k * dt; N = k + 1
        amax = max(amax, a); roll = max(roll, abs(y[6] / rad)); minv = min(minv, v); peak = max(peak, -y[2])
        mn = min(mn, margin); mq = max(mq, abs(y[10]))
        nz = max(nz, abs(0.6 * 0.10757 * v * v * L / (g * P[0] * 0.001)))
        if margin < 0.0:
            dur += dt
        if a + Z[3] < -8.0:
            negative += dt
        period = period + dt if a + Z[3] > 12.0 else 0.0
        deep = max(deep, period)
        if a + Z[3] > 12.0 or a + Z[3] < -18.0 or v < 1.46 or v > 4.86 or abs(b) > 10.0:
            outside = 1.0
        if margin < 0.0 or a + Z[3] > 12.0:
            stall = 1.0
        if len(tr) > 0:
            tr[k, :] = np.array([t, y[0], y[1], -y[2], v, a, b, y[6] / rad, y[7] / rad, y[8] / rad, y[9], y[10], y[11], L, D, K, margin])
        if a + Z[3] < -18.0 or abs(a) > 36.0 or abs(y[7]) > 1.35 or v < 1.25 or power < 0.0 or not np.isfinite(v):
            flag = 2.0; break
        if -y[2] < 0.52:
            R = rot(y); best = -2.0; idx = -1
            for j in range(len(B)):
                h = R[2, 0] * (B[j, 0] + P[1] * 0.001) + R[2, 1] * B[j, 1] + R[2, 2] * (B[j, 2] + P[2] * 0.001)
                if h > best:
                    best = h; idx = j
            clear = -y[2] - best
            if clear <= 0.0:
                f = gap / (gap - clear)
                y = prev + f * (y - prev)
                t = t - dt + f * dt
                work -= (1.0 - f) * last
                R = rot(y)
                dist = y[0] + R[0, 0] * (B[idx, 0] + P[1] * 0.001) + R[0, 1] * B[idx, 1] + R[0, 2] * (B[idx, 2] + P[2] * 0.001)
                flag = 0.0; touch = idx; break
            gap = clear
        prev = y.copy()
        z = deriv_f5(y + 0.5 * dt * d, P, Z)
        last = z[5] * dt; work += last; y += dt * z[0]
    res = (P[0] * 0.001 * (-g * y[2] + 0.5 * (y[3] * y[3] + y[4] * y[4] + y[5] * y[5])) + work - e0) / e0
    return np.array([flag, dist, dist - Z[7] if not flag else 0.0, y[0], y[1], t, touch, y[6] / rad, y[7] / rad, y[8] / rad,
                     amax, roll, minv, peak, stall, outside, res, N, mn, dur, mq, deep, 1.0 * (deep >= 0.10 or amax > 18.0),
                     m.sqrt(y[3] * y[3] + y[4] * y[4] + y[5] * y[5]), y[5], -m.atan2(y[5], m.hypot(y[3], y[4])) / rad,
                     1.0 * (y[5] > 2.0 or y[7] < -25.0 * rad), nz, negative, amax + 2.0 + Z[3]])

@njit(parallel=True, cache=False)
def sim_f5(A, Z, B):
    o = np.zeros((len(A), 30))
    tr = np.empty((0, 17))
    for j in prange(len(A)):
        o[j] = run_f5(A[j], Z[j], B, 0.002, tr)
    return o

fields6 = 'fail rangeCG scoreRail cgTravel lateral time touch roll pitch yaw alphaMax rollMax vmin hmax liftLimit outside residual n margin seconds qmax deepSeconds globalProxy Vend down gammaEnd dive nPeak negBlendSec alphaWmax'.split()
tracecols = 'time X Y H V alpha beta roll pitch yaw p q r CL CD Cm margin'.split()

def shapes_f5():
    d = np.load(HERE / 'F5pts.npz')
    p = d['p']
    i = ConvexHull(p).vertices
    return np.ascontiguousarray(p[i] * [-0.001, 0.001, -0.001]), d['id'][i]

def config_f5():
    st = load_f5_state()
    p = np.array([*st, 0, 155, 286, 52, 270, 2, F5_PARAMS['ht_it_deg'], 4.0, F5_PARAMS['rail_gamma_deg'],
                  cond_height(), F5_PARAMS['add_CD'], F5_PARAMS['alpha0_deg'], 0, 0, 0, 1, 0, 1, 0.18, 0.6,
                  0, 0, 0, 1, 1, 0, 0.5, -0.4309, 1, 1, 0.04, F5_PARAMS['keel_CD'],
                  F5_PARAMS['hook_z_mm'], F5_PARAMS['hook_x_mm']], dtype=float)
    return p

def normal_f5():
    j = np.array(load_f5_mass()['loaded']['J'])
    return np.array([j[0, 0], j[2, 2], j[0, 2], 0.0, 0.0, 0.0, 0.0, F5_PARAMS['cg_rail_behind_m'] * m.cos(F5_PARAMS['rail_gamma_deg'] * rad), 0.0])
