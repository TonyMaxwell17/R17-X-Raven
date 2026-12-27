"""
Step R4-5: Full 9-AoA Direct 1.2 mm-Tail 3D SU2 v8.6.0 SST+LM RANS Polar for Raven R4 (htfine_it20, it=+2.00 deg).
AoA = 4.0 deg (htf_it20_a4) is ALREADY converged (ok=1/1, rmsP=-9.74).
Solves the remaining 8 AoAs (-8, -4, 0, 2, 6, 8, 10, 12 deg) in parallel (2x12 threads = 24 cores -> ~7 min)
so that Raven R4 has a 100% DIRECT, 100%-CONVERGED, ZERO-EXTRAPOLATION 3D RANS polar across the entire flight envelope!
"""
import json, math, re, subprocess, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import pandas as pd

DST = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_Raven_R4_Freeze_20261226_204000')
TRIM = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_Raven_Trim_1798287174680')
SU2_EXE = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_RANS_20261226_113500\tools\su2\bin\SU2_CFD.exe')
V4 = json.loads((TRIM / 'locked.json').read_text(encoding='utf-8'))
REF = V4['ref']
RDIR = DST / 'rans_r4'

def run_su2_r4(job):
    tag, aoa, iters = job
    d = RDIR / tag; d.mkdir(exist_ok=True); dj = d / 'result.json'
    if dj.exists():
        rec = json.loads(dj.read_text(encoding='utf-8'))
        if rec.get('exit_ok') and rec.get('conv_ok'):
            print(f"[SU2-R4] CACHED {tag:12s} ok=1/1 CL={rec['CL']:+.4f} CDp={rec['CD_pres']:.5f} CMy={rec['CMy']:+.4f}", flush=True)
            return rec
    vx = 4.0 * math.cos(math.radians(aoa)); vz = 4.0 * math.sin(math.radians(aoa))
    cfg = f"""SOLVER= INC_RANS
KIND_TURB_MODEL= SST
KIND_TRANS_MODEL= LM
FREESTREAM_TURBULENCEINTENSITY= 0.0007
FREESTREAM_TURB2LAMVISCRATIO= 1.0
INC_DENSITY_MODEL= CONSTANT
INC_DENSITY_INIT= 1.20
INC_VELOCITY_INIT= ( {vx:.6f}, 0.0, {vz:.6f} )
INC_NONDIM= INITIAL_VALUES
VISCOSITY_MODEL= CONSTANT_VISCOSITY
MU_CONSTANT= 1.81e-5
MARKER_HEATFLUX= ( wing, 0.0, htail, 0.0, vtail, 0.0, fuselage, 0.0 )
MARKER_SYM= ( symmetry )
MARKER_FAR= ( farfield )
MARKER_PLOTTING= ( wing, htail, vtail, fuselage )
MARKER_MONITORING= ( wing, htail, vtail, fuselage )
REF_ORIGIN_MOMENT_X= {REF['x_cg']:.6f}
REF_ORIGIN_MOMENT_Y= 0.0
REF_ORIGIN_MOMENT_Z= {REF['z_cg']:.6f}
REF_LENGTH= {REF['MAC']:.6f}
REF_AREA= {REF['S_half']:.7f}
AOA= {aoa:.4f}
SIDESLIP_ANGLE= 0.0
NUM_METHOD_GRAD= GREEN_GAUSS
CFL_NUMBER= 8.0
CFL_ADAPT= YES
CFL_ADAPT_PARAM= ( 0.5, 1.15, 5.0, 70.0 )
CONV_NUM_METHOD_FLOW= FDS
MUSCL_FLOW= YES
SLOPE_LIMITER_FLOW= VENKATAKRISHNAN
VENKAT_LIMITER_COEFF= 0.1
CONV_NUM_METHOD_TURB= SCALAR_UPWIND
MUSCL_TURB= NO
LINEAR_SOLVER= FGMRES
LINEAR_SOLVER_PREC= ILU
LINEAR_SOLVER_ERROR= 1E-5
LINEAR_SOLVER_ITER= 15
ITER= {iters}
CONV_RESIDUAL_MINVAL= -9.0
CONV_FIELD= ( RMS_PRESSURE, LIFT, DRAG )
CONV_CAUCHY_ELEMS= 60
CONV_CAUCHY_EPS= 1E-5
CONV_STARTITER= 120
MESH_FILENAME= ../../meshes_r4/htfine_it20.su2
MESH_FORMAT= SU2
HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF, FLOW_COEFF )
CONV_FILENAME= history
SCREEN_OUTPUT= ( INNER_ITER, RMS_PRESSURE, RMS_VELOCITY-X, LIFT, DRAG, MOMENT_Y )
SCREEN_WRT_FREQ_INNER= 50
OUTPUT_FILES= ( SURFACE_CSV )
SURFACE_FILENAME= surface_flow
WRT_FORCES_BREAKDOWN= YES
"""
    (d / 'run.cfg').write_text(cfg, encoding='ascii')
    t0 = time.time()
    res = subprocess.run([str(SU2_EXE), '-t', '12', 'run.cfg'], cwd=d, capture_output=True, text=True, timeout=900)
    dt = time.time() - t0
    log = res.stdout + '\n' + res.stderr
    (d / 'su2.log').write_text(log, encoding='utf-8', errors='ignore')
    h = pd.read_csv(d / 'history.csv', skipinitialspace=True)
    h.columns = h.columns.str.strip().str.strip('"').str.strip()
    tl = h.tail(min(30, len(h)))
    txt = (d / 'forces_breakdown.dat').read_text(errors='ignore')
    mcd = re.search(r'Total CD:\s*([-+\d.eE]+)\s*\|\s*Pressure[^:]*:\s*([-+\d.eE]+)\s*\|\s*Friction[^:]*:\s*([-+\d.eE]+)', txt)
    cd_p, cd_f = (float(mcd.group(2)), float(mcd.group(3))) if mcd else (float('nan'), float('nan'))
    mht = re.search(r'Surface name: htail.*?Total CL[^:]*:\s*([-+\d.eE]+).*?Total CMy[^:]*:\s*([-+\d.eE]+)', txt, re.S)
    cl_ht, cm_ht = (float(mht.group(1)), float(mht.group(2))) if mht else (float('nan'), float('nan'))
    rec = dict(tag=tag, mesh='htfine_it20', aoa=aoa, rc=res.returncode,
               exit_ok=('Exit Success' in log), conv_ok=('All convergence criteria satisfied' in log),
               dt_s=round(dt, 1), iters=len(h), CL=float(tl['CL'].mean()), CD=float(tl['CD'].mean()),
               CD_pres=cd_p, CD_fric=cd_f, CMy=float(tl['CMy'].mean()), CL_ht=cl_ht, CMy_ht=cm_ht,
               rms_P=float(h['rms[P]'].iloc[-1]))
    dj.write_text(json.dumps(rec, indent=2), encoding='utf-8')
    print(f"[SU2-R4] {tag:12s} ok={int(rec['exit_ok'])}/{int(rec['conv_ok'])} it={len(h):3d} dt={dt:5.1f}s | CL={rec['CL']:+.4f} CDp={cd_p:.5f} CMy={rec['CMy']:+.4f} rmsP={rec['rms_P']:+.2f}", flush=True)
    return rec

jobs = [
    ('htf_it20_a4',   4.0, 600),
    ('htf_it20_a2',   2.0, 600),
    ('htf_it20_a0',   0.0, 600),
    ('htf_it20_a6',   6.0, 600),
    ('htf_it20_a8',   8.0, 650),
    ('htf_it20_a10', 10.0, 700),
    ('htf_it20_a12', 12.0, 700),
    ('htf_it20_am4', -4.0, 650),
    ('htf_it20_am8', -8.0, 800),
]
t0 = time.time()
with ThreadPoolExecutor(2) as pool:
    out = list(pool.map(run_su2_r4, jobs))
df = pd.DataFrame(out).sort_values('aoa')
df.to_csv(DST / 'rans_r4_it20_full_polar.csv', index=False)
n_conv = int((df['exit_ok'] & df['conv_ok']).sum())
print(f"\n=== FULL 9-AoA DIRECT 1.2mm-TAIL SU2 RANS POLAR DONE in {(time.time()-t0)/60:.1f} min | CONVERGED: {n_conv}/{len(df)} ===", flush=True)
print(df[['tag','aoa','exit_ok','conv_ok','iters','CL','CD_pres','CMy','rms_P']].round(5).to_string(index=False))
