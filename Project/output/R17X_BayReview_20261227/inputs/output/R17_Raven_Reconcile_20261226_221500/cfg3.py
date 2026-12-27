"""
Step 11b: Complete Unbiased 3D RANS (w=2) Verification for R17_V4_FINAL (iw=+2.00 deg, AG03_C085 + NACA0005)
Compares R17_V4_FINAL directly against R16F5_FINAL, F5_Retrim, GPT A840, and R17_V3_ULTIMATE (iw=+1.00 deg)
across all 19 MC branches, ALL 10 front-pin launcher hypotheses, 1,000-sample out-of-sample holdout,
and deterministic corners — to pick the TRUE ZERO-PRACTICE LAUNCHER-SAFE CHAMPION for SolidWorks 2026 CAD!
"""
import json, math as m, sys
from pathlib import Path
import numpy as np
import pandas as pd

RUN = Path(__file__).resolve().parent
P = RUN.parents[1]
OUT = P / 'output'
GEM_DIR = OUT / 'R17_RANS_20261226_113500'

sys.path.insert(0, str(RUN))
V4_SPEC = json.loads((RUN / 'locked.json').read_text(encoding='utf-8'))
import step5_vspaero_candidates as s5
s5.CANDIDATES['R17_V4_FINAL'] = dict(V4_SPEC)

from step3_unified_physics_and_design_screen import geom_props, exact_shoe_height, build_exact_hull, beam_audit, fixed_translation_box_audit, RAD, g, RHO, MU
from contact3 import (
    BRAKES, PIN_NAMES, ZERO_AOA, ZERO_D, DXDRAG,
    build_case, energy_scale_v, batch_coupled_gen, aero_gen, flight_gen, launch_gen
)

print("=== STEP 11b: UNBIASED 3D RANS (w=2) VERIFICATION OF R17_V4_FINAL (iw=+2.00 deg) ===", flush=True)

# 1. Load F5 & V4 unbiased medium-mesh 3D RANS polars
f5_cmp = pd.read_csv(GEM_DIR / 'rans_vs_vspaero_summary.csv')
f5_cmp = f5_cmp[f5_cmp['model'] == 'R16_F5'].sort_values('aoa')
F5_AOA  = np.ascontiguousarray(f5_cmp['aoa'].to_numpy(), dtype=np.float64)
F5_CL_R = np.ascontiguousarray(f5_cmp['CL_rans_corr'].to_numpy() - 0.003675316903333281, dtype=np.float64)
F5_CD_R = np.ascontiguousarray(f5_cmp['CD_rans_phys'].to_numpy() + 0.002352, dtype=np.float64)
F5_CM_R = np.ascontiguousarray(f5_cmp['CM_rans_corr'].to_numpy() - 0.0012997756895999982, dtype=np.float64)
Qf5_0, _, Bf5, stf5, glf5 = build_case('F5', 38.0, 0.55, mc=False)
F5_AUL = np.ascontiguousarray([aero_gen(Qf5_0[0], 4.0, float(a), 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)[0] for a in F5_AOA], dtype=np.float64)
F5_AUD = np.ascontiguousarray([aero_gen(Qf5_0[0], 4.0, float(a), 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)[1] for a in F5_AOA], dtype=np.float64)
F5_AUK = np.ascontiguousarray([aero_gen(Qf5_0[0], 4.0, float(a), 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)[2] for a in F5_AOA], dtype=np.float64)
F5_RANS_ARGS = (True, F5_AOA, np.ascontiguousarray(F5_CL_R - F5_AUL), np.ascontiguousarray(F5_CD_R - F5_AUD),
                np.ascontiguousarray(F5_CM_R - F5_AUK), F5_AUL, F5_AUD, 38.82, 3.67, 38.0, float(stf5['z']), 0.55, 0.0)

v4_df = pd.read_csv(RUN / 'rans_v4_results.csv')
v4_pol = v4_df[v4_df['mesh'] == 'R17_V4_med'].sort_values('aoa')
v4_a4  = v4_pol[v4_pol['aoa'] == 4.0].iloc[0]
v4_it1 = v4_df[v4_df['tag'] == 'V4_IT_P1'].iloc[0]

gp = geom_props(V4_SPEC); ref = V4_SPEC['ref']
RE_V4 = RHO * 4.0 * (gp['MAC'] * 1e-3) / MU
S_WET_EXTRA_V4 = (2.0*V4_SPEC['bht']*V4_SPEC['cht'] + 2.0*V4_SPEC['hvt']*0.5*(V4_SPEC['cvt_r']+V4_SPEC['cvt_t']))*1e-6 + 0.0335
CD_FRIC_BL_V4 = 2.0 * 1.328 / m.sqrt(RE_V4) * 1.05 + (1.328 / m.sqrt(RE_V4 * 0.85)) * (S_WET_EXTRA_V4 / gp['S'])

V4_AOA  = np.ascontiguousarray(v4_pol['aoa'].to_numpy(), dtype=np.float64)
V4_CL_R = np.ascontiguousarray(v4_pol['CL'].to_numpy(), dtype=np.float64)
V4_CD_R = np.ascontiguousarray(v4_pol['CD_pres'].to_numpy() + CD_FRIC_BL_V4, dtype=np.float64)
V4_CM_R = np.ascontiguousarray(v4_pol['CMy'].to_numpy(), dtype=np.float64)

Qv4_0, _, _, _, _ = build_case('R17_V4_FINAL', ref['cg_mm'], V4_SPEC['it0'], mc=False)
Qv4_p1 = Qv4_0.copy(); Qv4_p1[0, 10] += 1.0
_, _, kv0, _ = aero_gen(Qv4_0[0], 4.0, 4.0, 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)
_, _, kv1, _ = aero_gen(Qv4_p1[0], 4.0, 4.0, 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)
dcm_vlm = float(kv1 - kv0); dcm_rans = float(v4_it1['CMy'] - v4_a4['CMy'])
print(f"[RANS V4] @4deg: CL={v4_a4['CL']:.4f}, CDp={v4_a4['CD_pres']:.5f}, CD_phys={v4_a4['CD_pres']+CD_FRIC_BL_V4:.5f}, L/D={v4_a4['CL']/(v4_a4['CD_pres']+CD_FRIC_BL_V4):.2f}, CMy={v4_a4['CMy']:+.4f} | dCm/dit={dcm_rans:+.5f} (ratio={dcm_rans/dcm_vlm:.3f})", flush=True)

V4_AUL = np.ascontiguousarray([aero_gen(Qv4_0[0], 4.0, float(a), 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)[0] for a in V4_AOA], dtype=np.float64)
V4_AUD = np.ascontiguousarray([aero_gen(Qv4_0[0], 4.0, float(a), 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)[1] for a in V4_AOA], dtype=np.float64)
V4_AUK = np.ascontiguousarray([aero_gen(Qv4_0[0], 4.0, float(a), 0.0, False, ZERO_AOA, ZERO_D, ZERO_D, ZERO_D, ZERO_D, ZERO_D, 0.,0.,0.,0.,0.,0., False)[2] for a in V4_AOA], dtype=np.float64)
V4_RANS_ARGS = (True, V4_AOA, np.ascontiguousarray(V4_CL_R - V4_AUL), np.ascontiguousarray(V4_CD_R - V4_AUD),
                np.ascontiguousarray(V4_CM_R - V4_AUK), V4_AUL, V4_AUD,
                float(ref['cg_mm']), float(ref['z_mm']), float(ref['cg_mm']), float(ref['z_mm']),
                float(V4_SPEC['it0']), dcm_rans - dcm_vlm)

def adj_n5(Q, st):
    dm_t = -0.17; x_t = gp['x_ht_le'] + 22.0; cg = st['x']; xb = V4_SPEC['x_ballast']
    dm_b = dm_t * (x_t - cg) / (cg - xb); Q2 = Q.copy(); Q2[:, 0] += dm_t + dm_b
    return Q2, dm_t + dm_b, dm_b

def sm4_r(Q0, rargs):
    L1, _, K1, _ = aero_gen(Q0, 4.0, 2.0, 0.0, *rargs, True)
    L2, _, K2, _ = aero_gen(Q0, 4.0, 6.0, 0.0, *rargs, True)
    return -(K2 - K1) / max(1e-6, L2 - L1) * 100.0

Qf5, Zf5, Bf5, stf5, glf5 = build_case('F5', 38.0, 0.55, mc=True)
Qf5r, Zf5r, Bf5r, stf5r, glf5r = build_case('F5', 40.0, 0.55, mc=True)

