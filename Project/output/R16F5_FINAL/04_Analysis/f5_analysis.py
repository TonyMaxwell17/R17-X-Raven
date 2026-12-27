from itertools import product
import numpy as np, pandas as pd
from f5_config import HERE, WORK, F5_PARAMS, cond_height
from f5_flight import *

# Run full F5 longitudinal modes, 36-case stress matrix, sensitivity (incl. shoe protrusion drag), and paired 3000-sample MC
s = pd.read_csv(HERE / 'samples.csv')
N = len(s)
assert N == 3000, f"Expected 3000 paired samples, got {N}"

B, names = shapes_f5()
P = config_f5()
z0 = normal_f5()

cases = []
for v, ga, q in product([3.5, 4.0, 4.5], [17.0, 17.4], [0.0, -0.15, 0.15, -0.5, 0.5, 1.2]):
    nom = (v == 4.0 and ga == 17.4 and q == 0.0)
    runs = [(1.05, 0.001), (cond_height(ga), 0.001)]
    if nom:
        runs += [(cond_height(ga), 0.0005), (cond_height(ga), 0.002)]
    for ht, dt in runs:
        p = P.copy(); p[[11, 12, 13, 16]] = v, ga, ht, q / rad
        z = z0.copy(); z[7] = F5_PARAMS['cg_rail_behind_m'] * np.cos(ga * rad)
        tr = np.zeros((10001, 17))
        o = run_f5(p, z, B, dt, tr)
        part = names[int(o[6])] if o[6] >= 0 else 'none'
        cases.append(['F5', v, ga, q, ht, dt, *o, part])
        if nom and ht != 1.05 and dt == 0.001:
            t = pd.DataFrame(tr[:int(o[17])], columns=tracecols)
            t['alphaW'] = t.alpha + 2.0
            t['gamma'] = t.pitch - t.alpha
            t['adot'] = t.q - np.gradient(t.gamma * rad, dt)
            t.to_csv(HERE / 'F5_trace.csv', index=False)
            print(f"F5 nominal (H={ht:.5f}, dt=1ms): rangeCG={o[1]:.4f}, scoreRail={o[2]:.4f}, vmin={o[12]:.4f}, margin={o[18]:.4f}, gammaEnd={o[25]:.2f}, Vend={o[23]:.3f}, part={part}")
        if nom and ht == 1.05 and dt == 0.001:
            print(f"F5 fixed 1.05m (dt=1ms)      : rangeCG={o[1]:.4f}, scoreRail={o[2]:.4f}, vmin={o[12]:.4f}, margin={o[18]:.4f}, gammaEnd={o[25]:.2f}, Vend={o[23]:.3f}, part={part}")

cases_df = pd.DataFrame(cases, columns=['key', 'v0', 'rail', 'q0', 'H', 'dt', *fields6, 'part'])
cases_df.to_csv(HERE / 'cases_f5.csv', index=False)

# Step convergence check
nom_rows = cases_df[(cases_df.v0 == 4.0) & (cases_df.rail == 17.4) & (cases_df.q0 == 0.0) & (cases_df.H > 1.06)]
print("Step convergence (dt=0.5/1/2 ms) rangeCG:", nom_rows[['dt', 'rangeCG', 'scoreRail', 'residual']].to_dict('records'))

# Steady-state & linearized longitudinal modes
st = steadystate_f5(P)
def rhs(y):
    v, gam, a, q = y
    L, D, K, *_ = aero_f5(P, v, a / rad, q, False)
    Q = 0.6 * 0.10757 * v * v; M = P[0] / 1000.0
    dg = (Q * L / M - g * np.cos(gam)) / v
    return np.array([-Q * (D + P[14]) / M - g * np.sin(gam), dg, q - dg, Q * 0.155 * K / P[3]])

y_eq = np.array([st[0], -np.arctan(st[3] / st[2]), st[1] * rad, 0.0])
Jmat = np.column_stack([(rhs(y_eq + e) - rhs(y_eq - e)) / 2e-5 for e in np.eye(4) * 1e-5])
fac = 0.6 * 0.10757 * y_eq[0] ** 2 * 0.155 / P[3]
cma = Jmat[3, 2] / fac
cmq = Jmat[3, 3] * 2.0 * y_eq[0] / (0.155 * fac)
eigs = np.linalg.eigvals(Jmat)
modes_f5 = pd.DataFrame([['F5', *st, cma, cmq, *eigs]], columns='key V alpha CL CD LD Cm SM CT margin ae Cma Cmq l1 l2 l3 l4'.split())
# Combine with frozen F4 modes (read-only)
modes_f4 = pd.read_csv(WORK.parent / 'R16F4_FINAL/04_Analysis/modes.csv')
pd.concat([modes_f4[modes_f4.key == 'F4'], modes_f5], ignore_index=True).to_csv(HERE / 'modes_f5.csv', index=False)
print(f"F5 modes: V={st[0]:.3f} m/s, alpha={st[1]:.3f} deg, CL={st[2]:.4f}, CD={st[3]:.4f}, LD={st[4]:.3f}, SM={st[6]*100:.2f}%, Cma={cma:.4f}, Cmq={cmq:.3f}")
print("  eigs:", eigs)

# Paired 3,000-sample 6-DOF Monte Carlo (reusing exact F4 samples.csv!)
G_rad = F5_PARAMS['rail_gamma_deg'] * rad
Q = np.tile(P, (N, 1))
Z = np.tile(z0, (N, 1))
Q[:, 0] += s['mass'].values
Q[:, 1] += s['cg'].values
Q[:, 3] *= s['inertia'].values
Q[:, 10] = P[10] + s['tail'].values - s['wing'].values - 0.5 * s['twist'].values
Q[:, 11] = s['speed'].values
Q[:, 13] = F5_PARAMS['rail_end_H_m'] - F5_PARAMS['cg_rail_behind_m'] * np.sin(G_rad) + s['height'].values / np.cos(G_rad)
Q[:, 14] = s['extra'].values
Q[:, 15] += s['angle'].values
Q[:, 16] = s['q'].values / rad
Q[:, 18] = s['drag'].values
Q[:, 19] = s['damp'].values
Q[:, 25] = s['limit'].values
Q[:, 26] = s['moment'].values
Q[:, 27] = s['te'].values
Z[:, :3] *= s['inertia'].values[:, None]
Z[:, 3] = s['wing'].values + 0.5 * s['twist'].values
Z[:, 4] = s['diff'].values
Z[:, 5] = s['p'].values
Z[:, 6] = s['r'].values
Z[:, 8] = -s['beta'].values * rad
np.savez(HERE / 'F5_inputs.npz', Q=Q, Z=Z)

o = sim_f5(Q, Z, B)
d = pd.DataFrame(o, columns=fields6)
d['part'] = [names[int(i)] if i >= 0 else 'none' for i in d.touch]
d['launchV'] = Q[:, 11]
d['CG'] = Q[:, 1]
d['sample'] = np.arange(N)
d['struct3g'] = d.nPeak > 3.0
d['itExtrap'] = np.abs(Q[:, 10] - P[10]) > 0.3
d.to_csv(HERE / 'F5_MC.csv', index=False)
d.describe(percentiles=[0.1, 0.5, 0.9]).T.to_csv(HERE / 'F5_stats.csv')

# Side-by-side summary with frozen F4 (read directly from R16F4_FINAL)
f4_sum = pd.read_csv(WORK.parent / 'R16F4_FINAL/04_Analysis/summary.csv')
rows = []
for measure in ['rangeCG', 'scoreRail']:
    x = d[measure]
    rows.append(['F5', measure, x.mean(), *np.percentile(x, [10, 50, 90]), x.max(),
                 *[(x > v).mean() for v in range(5, 11)], d.liftLimit.mean(), d.outside.mean(),
                 d.fail.sum(), np.abs(d.residual).max(), d.globalProxy.sum(), d.dive.sum(), d.struct3g.sum()])
f5_sum = pd.DataFrame(rows, columns=f4_sum.columns)
comb_sum = pd.concat([f4_sum[f4_sum.key == 'F4'], f5_sum], ignore_index=True)
comb_sum.to_csv(HERE / 'summary_f5.csv', index=False)
print("\n=== PAIRED 3000-SAMPLE MONTE CARLO: F4 (frozen) vs F5 ===")
print(comb_sum.round(5).to_string(index=False))
print("F5 touchdown part counts:\n", d.part.value_counts().head(5))

# Sensitivity table (including Shoe protrusion extra drag +0.0015 / +0.0030 and hook mass @ X=-182!)
sens_rows = []
xh = F5_PARAMS['hook_x_mm']
xb = F5_PARAMS['block_center_mm'][0]
for what, j, vals in [
    ('shoeDrag', 35, [0.004, 0.0055, 0.007]), # baseline keelCD=0.004 -> +0.0015, +0.0030 for 5mm shoe protrusion
    ('tail', 10, [0.40, 0.55, 0.70]),
    ('cg', 1, [37.5, 38.5]),
    ('mount', 15, [-7.8, -8.4, -6.0]), # -6.0 is diagnostic only
    ('rough', 18, [0.15]),
    ('N5', 20, [1.0]),
    ('tailEff', 27, [0.7, 1.1]),
    ('wingDiff', -1, [-0.3, 0.3]),
    ('hook_g', -2, [0.5, 1.5]),
    ('cm', 26, [-0.005, 0.005]),
]:
    for val in vals:
        z = z0.copy(); p = P.copy()
        if j == -1:
            z[4] = val
        elif j == -2:
            # Hook at X=-182, ballast at X=-220 -> dm*(xh - 38) + db*(xb - 38) = 0 => db = -dm*(xh-38)/(xb-38)
            dm = val - 1.0
            db = -dm * (xh - 38.0) / (xb - 38.0)
            p[0] += dm + db
            p[2] = (P[0] * P[2] - 31.0 * dm - 18.0 * db) / p[0]
            p[3] += (dm * ((xh - 38.0) ** 2 + (-31.0 - p[2]) ** 2) + db * ((xb - 38.0) ** 2 + (-18.0 - p[2]) ** 2)) * 1e-9
        else:
            p[j] = val
        for v in (3.5, 4.0):
            p[11] = v
            res = run_f5(p, z, B, 0.001, np.empty((0, 17)))
            sens_rows.append([what, val, v, *res])
pd.DataFrame(sens_rows, columns=['item', 'value', 'v', *fields6]).to_csv(HERE / 'sensitivity_f5.csv', index=False)
print("\nSensitivity saved -> sensitivity_f5.csv (incl. shoeDrag +0.0015/+0.0030)")
