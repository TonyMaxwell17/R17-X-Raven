import json
import numpy as np, pandas as pd
from f5_config import HERE, WORK, F5_PARAMS
from f5_flight import *

# Controlled paired 3,000-sample F4 -> F5 parameter ablation study
# Quantitatively attributes why F5 vs F4 changed:
#   liftLimit: 825 -> 876 (+51)
#   globalProxy: 13 -> 18 (+5)
#   outside: 13 -> 20 (+7)
#   dive: 35 -> 40 (+5)
#   rangeCG mean: 5.845 -> 5.865 (+0.020 m)

s = pd.read_csv(HERE / 'samples.csv')
N = len(s)
G_rad = F5_PARAMS['rail_gamma_deg'] * rad

# Load F4 exact mass/inertia/hull from frozen R16F4_FINAL (read-only!)
f4_dir = WORK.parent / 'R16F4_FINAL/04_Analysis'
f4_state = np.loadtxt(f4_dir / 'state4.txt')
f4_mass = json.loads((f4_dir / 'mass4.json').read_text(encoding='utf-8'))
f4_J = np.array(f4_mass['loaded']['J'])
f4_pts = np.load(f4_dir / 'F4pts.npz')
f4_P0 = config_f5()
f4_P0[0] = f4_state[0]  # 41.5106 g
f4_P0[1] = f4_state[1]  # 38.0 mm
f4_P0[2] = f4_state[2]  # -0.2469 mm
f4_P0[3] = f4_state[3]  # 0.0008568 kg*m^2
f4_z0 = normal_f5()
f4_z0[0], f4_z0[1], f4_z0[2] = f4_J[0, 0], f4_J[2, 2], f4_J[0, 2]

f5_P0 = config_f5()
f5_z0 = normal_f5()

B_f5, _ = shapes_f5()
# Build B_f4 in exact same shape format as shapes_f5() (ConvexHull vertices * [-0.001, 0.001, -0.001])
p4 = f4_pts['p']
i4 = ConvexHull(p4).vertices
B_f4 = np.ascontiguousarray(p4[i4] * [-0.001, 0.001, -0.001])

def run_mc_variant(label, P_base, z_base, B_hull):
    Q = np.tile(P_base, (N, 1))
    Z = np.tile(z_base, (N, 1))
    Q[:, 0] += s['mass'].values
    Q[:, 1] += s['cg'].values
    Q[:, 3] *= s['inertia'].values
    Q[:, 10] = P_base[10] + s['tail'].values - s['wing'].values - 0.5 * s['twist'].values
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
    o = sim_f5(Q, Z, B_hull)
    d = pd.DataFrame(o, columns=fields6)
    return {
        'variant': label,
        'mass_g': P_base[0],
        'zCG_mm': P_base[2],
        'Iyy_kgm2': P_base[3],
        'rangeCG_mean': d['rangeCG'].mean(),
        'scoreRail_mean': d['scoreRail'].mean(),
        'alphaWmax_mean': d['alphaWmax'].mean(),
        'margin_mean': d['margin'].mean(),
        'liftLimit_cnt': int(d['liftLimit'].sum()),
        'globalProxy_cnt': int(d['globalProxy'].sum()),
        'outside_cnt': int(d['outside'].sum()),
        'dive_cnt': int(d['dive'].sum()),
    }

variants = []
# 0. Exact F4 baseline run through identical solver
variants.append(run_mc_variant('0_F4_baseline', f4_P0.copy(), f4_z0.copy(), B_f4))

# 1. Single-factor: mass only (41.5106 -> 41.5102 g)
p = f4_P0.copy(); p[0] = f5_P0[0]
variants.append(run_mc_variant('1_only_mass', p, f4_z0.copy(), B_f4))

# 2. Single-factor: vertical CG zCG only (-0.2469 -> +0.2866 mm, +0.5335 mm upward)
p = f4_P0.copy(); p[2] = f5_P0[2]
variants.append(run_mc_variant('2_only_zCG', p, f4_z0.copy(), B_f4))

# 3. Single-factor: pitch inertia Iyy only (0.0008568 -> 0.0008861 kg*m^2, +3.42%)
p = f4_P0.copy(); p[3] = f5_P0[3]
variants.append(run_mc_variant('3_only_Iyy', p, f4_z0.copy(), B_f4))

# 4. Single-factor: lateral inertia (Ixx, Izz, Ixz) only
z = f4_z0.copy(); z[:3] = f5_z0[:3]
variants.append(run_mc_variant('4_only_Ilat', f4_P0.copy(), z, B_f4))

# 5. Single-factor: touchdown hull B only (F5 Shoe + shifted HookREF)
variants.append(run_mc_variant('5_only_hullB', f4_P0.copy(), f4_z0.copy(), B_f5))

# 6. Cumulative: zCG + Iyy
p = f4_P0.copy(); p[2] = f5_P0[2]; p[3] = f5_P0[3]
variants.append(run_mc_variant('6_zCG_plus_Iyy', p, f4_z0.copy(), B_f4))

# 7. Full F5
variants.append(run_mc_variant('7_F5_full', f5_P0.copy(), f5_z0.copy(), B_f5))

df = pd.DataFrame(variants)
base = df.iloc[0]
for col in ['liftLimit_cnt', 'globalProxy_cnt', 'outside_cnt', 'dive_cnt']:
    df['d_' + col] = df[col] - int(base[col])
df['d_rangeCG_mm'] = (df['rangeCG_mean'] - base['rangeCG_mean']) * 1000.0
df.to_csv(HERE / 'f5_attribution.csv', index=False)

print("=== F4 -> F5 PAIRED 3,000-SAMPLE ATTRIBUTION STUDY ===")
cols_show = ['variant', 'd_rangeCG_mm', 'liftLimit_cnt', 'd_liftLimit_cnt', 'globalProxy_cnt', 'd_globalProxy_cnt', 'outside_cnt', 'd_outside_cnt', 'dive_cnt', 'd_dive_cnt']
print(df[cols_show].to_string(index=False))
