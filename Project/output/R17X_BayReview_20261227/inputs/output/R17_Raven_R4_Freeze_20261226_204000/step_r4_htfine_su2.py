"""
Step R4-2: Direct 3D SU2 v8.6.0 SST+LM RANS Measurement of True Resolved Tail Effectiveness!
Builds exact shift-datum meshes (iw=+2.00 deg, AG03_C085 + NACA0005 M3) with REFINED 1.2 mm htail mesh
at it = +0.50 deg, +1.50 deg, and +2.00 deg, and solves AoA = 4.0 deg in parallel so we measure
the EXACT, NON-EXTRAPOLATED 3D RANS CL, CD, CMy, and resolved dCm/dit!
"""
import json, math, re, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import numpy as np
import pandas as pd

DST = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_Raven_R4_Freeze_20261226_204000')
TRIM = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_Raven_Trim_1798287174680')
RUN0 = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_Gemini_Optimize_20261226_150200')
GEM_DIR = Path(r'C:\Users\18008\Desktop\Aerospace\Project\output\R17_RANS_20261226_113500')
SU2_EXE = GEM_DIR / 'tools' / 'su2' / 'bin' / 'SU2_CFD.exe'

sys.path.insert(0, str(RUN0))
sys.path.insert(0, str(GEM_DIR / 'tools' / 'gmsh_sdk' / 'gmsh-4.13.1-Windows64-sdk' / 'lib'))
import gmsh
from step3_unified_physics_and_design_screen import geom_props, RAD

V4 = json.loads((TRIM / 'locked.json').read_text(encoding='utf-8'))
GP = geom_props(V4)
REF = V4['ref']

MDIR = DST / 'meshes_r4'; MDIR.mkdir(exist_ok=True)
RDIR = DST / 'rans_r4'; RDIR.mkdir(exist_ok=True)

def load_af(path, n_pts=33, blunt_te=0.0045):
    raw = np.loadtxt(path, skiprows=1)
    ile = int(np.argmin(raw[:, 0]))
    up = raw[:ile+1][::-1]; lo = raw[ile:]
    _, iu = np.unique(up[:, 0], return_index=True); up = up[iu]
    _, il = np.unique(lo[:, 0], return_index=True); lo = lo[il]
    xs = 0.5 * (1.0 - np.cos(np.linspace(0.0, math.pi, n_pts)))
    yu = np.interp(xs, up[:, 0], up[:, 1]); yl = np.interp(xs, lo[:, 0], lo[:, 1])
    if (yu[-1] - yl[-1]) < blunt_te:
        add = 0.5 * (blunt_te - (yu[-1] - yl[-1]))
        yu += add * xs; yl -= add * xs
    return xs, yu, yl

def add_af_wire(xs, yu, yl, c_m, x_piv, y_m, z_piv, tw_deg, piv_f=0.30):
    th = tw_deg * RAD; ct, st = math.cos(th), math.sin(th)
    def xf(xc, zc):
        dx = (xc - piv_f) * c_m; dz = zc * c_m
        return x_piv + dx * ct + dz * st, y_m, z_piv - dx * st + dz * ct
    p_le = gmsh.model.occ.addPoint(*xf(xs[0], 0.5 * (yu[0] + yl[0])))
    pts_u = [p_le] + [gmsh.model.occ.addPoint(*xf(xs[i], yu[i])) for i in range(1, len(xs))]
    pts_l = [p_le] + [gmsh.model.occ.addPoint(*xf(xs[i], yl[i])) for i in range(1, len(xs))]
    return gmsh.model.occ.addWire([gmsh.model.occ.addSpline(pts_u),
                                   gmsh.model.occ.addLine(pts_u[-1], pts_l[-1]),
                                   gmsh.model.occ.addSpline(pts_l)])

def add_vt_wire(xs, yu, yl, c_m, x_le, z_m):
    p_le = gmsh.model.occ.addPoint(x_le, 0.0, z_m)
    pts_s = [p_le] + [gmsh.model.occ.addPoint(x_le + xs[i] * c_m, max(1e-5, yu[i] * c_m), z_m) for i in range(1, len(xs))]
    p_te0 = gmsh.model.occ.addPoint(x_le + c_m, 0.0, z_m)
    return gmsh.model.occ.addWire([gmsh.model.occ.addSpline(pts_s),
                                   gmsh.model.occ.addLine(pts_s[-1], p_te0),
                                   gmsh.model.occ.addLine(p_te0, p_le)])

def add_fuse_wire(x_m, yh_m, zb_m, zt_m):
    ch = min(0.002, 0.25 * yh_m, 0.25 * (zt_m - zb_m))
    p = [gmsh.model.occ.addPoint(x_m, y, z) for y, z in [
        (0.0, zb_m), (yh_m - ch, zb_m), (yh_m, zb_m + ch), (yh_m, zt_m - ch), (yh_m - ch, zt_m), (0.0, zt_m)]]
    return gmsh.model.occ.addWire([gmsh.model.occ.addLine(p[i], p[(i + 1) % 6]) for i in range(6)])

def build_mesh(cfg_name, it_d, ht_sz=0.0012):
    out = MDIR / f'{cfg_name}.su2'
    if out.exists(): return out
    t0 = time.time()
    wx, wyu, wyl = load_af(V4['wing_af'], 33, 0.0045)
    tx, tyu, tyl = load_af(V4['tail_af'], 29, 0.0055)
    gmsh.initialize(); gmsh.option.setNumber("General.Terminal", 0); gmsh.option.setNumber("General.NumThreads", 20)
    gmsh.model.add(cfg_name)
    half = 0.5*V4['b']*1e-3; yk = V4['yk']*1e-3; cr = V4['cr']*1e-3; ct = V4['ct']*1e-3
    dih = V4['dih']*RAD; iw = V4['iw']; wash = V4['wash']; xw = V4['x_wing']*1e-3
    # Exact CAD shift datum!
    z_rs = -0.3 * cr * math.sin(iw * RAD)
    x_sp = xw + 0.3 * cr * math.cos(iw * RAD)
    w0 = add_af_wire(wx, wyu, wyl, cr, x_sp, 0.0, z_rs, iw, 0.30)
    w1 = add_af_wire(wx, wyu, wyl, cr, x_sp, yk*math.cos(dih), z_rs+yk*math.sin(dih), iw, 0.30)
    w2 = add_af_wire(wx, wyu, wyl, ct, x_sp, half*math.cos(dih), z_rs+half*math.sin(dih), iw+wash, 0.30)
    wing_vols = [(3, gmsh.model.occ.addThruSections([w0, w1], makeSolid=True, makeRuled=True)[0][1]),
                 (3, gmsh.model.occ.addThruSections([w1, w2], makeSolid=True, makeRuled=True)[0][1])]
    x_ht_le = GP['x_ht_le']; x_end = GP['x_end']; z_ht = V4['z_ht']
    fs = [(-259.,3.,-22.,-14.),(-220.,8.5,-26.,-9.),(-164.,8.5,-26.,-6.),(-5.,8.5,-26.,-6.),
          (15.,8.5,-26.,6.),(140.,8.5,-26.,6.),(165.,8.5,-26.,5.),(240.,6.,-12.,10.),
          (x_ht_le-5.,4.5,4.,z_ht+2.5),(x_end,3.5,z_ht-4.,z_ht+2.5)]
    fw = [add_fuse_wire(x*1e-3, yh*1e-3, zb*1e-3, zt*1e-3) for x,yh,zb,zt in fs]
    fuse_vols = [(3, gmsh.model.occ.addThruSections([fw[k], fw[k+1]], makeSolid=True, makeRuled=True)[0][1]) for k in range(len(fw)-1)]
    x_ht_m = x_ht_le*1e-3; cht_m = V4['cht']*1e-3; bht_m = V4['bht']*1e-3; z_ht_m = z_ht*1e-3
    ht0 = add_af_wire(tx, tyu, tyl, cht_m, x_ht_m+0.25*cht_m, 0.0, z_ht_m, it_d, 0.25)
    ht1 = add_af_wire(tx, tyu, tyl, cht_m, x_ht_m+0.25*cht_m, 0.5*bht_m, z_ht_m, it_d, 0.25)
    ht_vols = [(3, gmsh.model.occ.addThruSections([ht0, ht1], makeSolid=True, makeRuled=True)[0][1])]
    cvr = V4['cvt_r']*1e-3; cvt = V4['cvt_t']*1e-3; hvt = V4['hvt']*1e-3; z_vt0 = z_ht_m - 0.001
    vt0 = add_vt_wire(tx, tyu, tyl, cvr, x_ht_m, z_vt0)
    vt1 = add_vt_wire(tx, tyu, tyl, cvt, x_ht_m+(cvr-cvt), z_vt0+hvt+0.002)
    vt_vols = [(3, gmsh.model.occ.addThruSections([vt0, vt1], makeSolid=True, makeRuled=True)[0][1])]
    all_p = fuse_vols + wing_vols + ht_vols + vt_vols
    fused, _ = gmsh.model.occ.fuse([all_p[0]], all_p[1:], removeObject=True, removeTool=True)
    gmsh.model.occ.synchronize()
    dom = gmsh.model.occ.addBox(-2.0, 0.0, -2.0, 6.0, 2.5, 4.0)
    fluid, _ = gmsh.model.occ.cut([(3, dom)], fused, removeObject=True, removeTool=True)
    gmsh.model.occ.synchronize()
    surfs = gmsh.model.getBoundary(fluid, oriented=False, recursive=False)
    sym_s, far_s, wing_s, ht_s, vt_s, fuse_s = [], [], [], [], [], []
    eps = 1e-3
    for _, tag in surfs:
        xmin, ymin, zmin, xmax, ymax, zmax = gmsh.model.getBoundingBox(2, tag)
        cx, cy, cz = 0.5*(xmin+xmax), 0.5*(ymin+ymax), 0.5*(zmin+zmax)
        if any(abs(a-b)<eps and abs(c-b)<eps for a,c,b in [(xmin,xmax,-2.0),(xmin,xmax,4.0),(ymin,ymax,2.5),(zmin,zmax,-2.0),(zmin,zmax,2.0)]): far_s.append(tag)
        elif abs(ymin)<eps and abs(ymax)<eps: sym_s.append(tag)
        elif cy>0.012 and cx<x_ht_m-0.02: wing_s.append(tag)
        elif cy>0.008 and cx>=x_ht_m-0.02: ht_s.append(tag)
        elif cz>z_ht_m+0.008 and cx>=x_ht_m-0.01 and ymax<0.015: vt_s.append(tag)
        else: fuse_s.append(tag)
    for nm, lst in [('farfield',far_s),('symmetry',sym_s),('wing',wing_s),('htail',ht_s),('vtail',vt_s),('fuselage',fuse_s)]:
        gmsh.model.addPhysicalGroup(2, lst, name=nm)
    gmsh.model.addPhysicalGroup(3, [fluid[0][1]], name="fluid")
    f_dw = gmsh.model.mesh.field.add("Distance"); gmsh.model.mesh.field.setNumbers(f_dw, "SurfacesList", wing_s); gmsh.model.mesh.field.setNumber(f_dw, "Sampling", 40)
    f_tw = gmsh.model.mesh.field.add("Threshold"); gmsh.model.mesh.field.setNumber(f_tw, "InField", f_dw); gmsh.model.mesh.field.setNumber(f_tw, "SizeMin", 0.0032); gmsh.model.mesh.field.setNumber(f_tw, "SizeMax", 0.25); gmsh.model.mesh.field.setNumber(f_tw, "DistMin", 0.004); gmsh.model.mesh.field.setNumber(f_tw, "DistMax", 0.60)
    f_dh = gmsh.model.mesh.field.add("Distance"); gmsh.model.mesh.field.setNumbers(f_dh, "SurfacesList", ht_s); gmsh.model.mesh.field.setNumber(f_dh, "Sampling", 40)
    f_th = gmsh.model.mesh.field.add("Threshold"); gmsh.model.mesh.field.setNumber(f_th, "InField", f_dh); gmsh.model.mesh.field.setNumber(f_th, "SizeMin", ht_sz); gmsh.model.mesh.field.setNumber(f_th, "SizeMax", 0.25); gmsh.model.mesh.field.setNumber(f_th, "DistMin", 0.003); gmsh.model.mesh.field.setNumber(f_th, "DistMax", 0.35)
    f_df = gmsh.model.mesh.field.add("Distance"); gmsh.model.mesh.field.setNumbers(f_df, "SurfacesList", fuse_s+vt_s); gmsh.model.mesh.field.setNumber(f_df, "Sampling", 30)
    f_tf = gmsh.model.mesh.field.add("Threshold"); gmsh.model.mesh.field.setNumber(f_tf, "InField", f_df); gmsh.model.mesh.field.setNumber(f_tf, "SizeMin", 0.0050); gmsh.model.mesh.field.setNumber(f_tf, "SizeMax", 0.25); gmsh.model.mesh.field.setNumber(f_tf, "DistMin", 0.005); gmsh.model.mesh.field.setNumber(f_tf, "DistMax", 0.55)
    f_wk = gmsh.model.mesh.field.add("Box"); gmsh.model.mesh.field.setNumber(f_wk, "VIn", 0.015); gmsh.model.mesh.field.setNumber(f_wk, "VOut", 0.25); gmsh.model.mesh.field.setNumber(f_wk, "XMin", -0.05); gmsh.model.mesh.field.setNumber(f_wk, "XMax", 1.10); gmsh.model.mesh.field.setNumber(f_wk, "YMin", 0.0); gmsh.model.mesh.field.setNumber(f_wk, "YMax", half+0.12); gmsh.model.mesh.field.setNumber(f_wk, "ZMin", -0.14); gmsh.model.mesh.field.setNumber(f_wk, "ZMax", 0.22); gmsh.model.mesh.field.setNumber(f_wk, "Thickness", 0.35)
    f_mn = gmsh.model.mesh.field.add("Min"); gmsh.model.mesh.field.setNumbers(f_mn, "FieldsList", [f_tw, f_th, f_tf, f_wk]); gmsh.model.mesh.field.setAsBackgroundMesh(f_mn)
    gmsh.option.setNumber("Mesh.MeshSizeFromCurvature", 16); gmsh.option.setNumber("Mesh.MeshSizeMin", 0.0005); gmsh.option.setNumber("Mesh.MeshSizeMax", 0.25)
    gmsh.option.setNumber("Mesh.MeshSizeExtendFromBoundary", 0); gmsh.option.setNumber("Mesh.Algorithm", 6); gmsh.option.setNumber("Mesh.Algorithm3D", 10); gmsh.option.setNumber("Mesh.Optimize", 1)
    gmsh.model.mesh.generate(3); gmsh.write(str(out))
    _, et, _ = gmsh.model.mesh.getElements(3); nt = sum(len(t) for t in et); gmsh.finalize()
    print(f'[MESH-R4] {cfg_name} (it={it_d:+.2f}, ht_sz={ht_sz*1000:.1f}mm) -> {nt:,} tets in {time.time()-t0:.1f}s', flush=True)
    return out

def run_su2(job):
    tag, mname, aoa, iters = job
    d = RDIR / tag; d.mkdir(exist_ok=True); dj = d / 'result.json'
    if dj.exists(): return json.loads(dj.read_text(encoding='utf-8'))
    vx = 4.0*math.cos(math.radians(aoa)); vz = 4.0*math.sin(math.radians(aoa))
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
CFL_ADAPT_PARAM= ( 0.5, 1.15, 5.0, 80.0 )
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
MESH_FILENAME= ../../meshes_r4/{mname}.su2
MESH_FORMAT= SU2
HISTORY_OUTPUT= ( ITER, RMS_RES, AERO_COEFF, FLOW_COEFF )
CONV_FILENAME= history
SCREEN_OUTPUT= ( INNER_ITER, RMS_PRESSURE, RMS_VELOCITY-X, LIFT, DRAG, MOMENT_Y )
SCREEN_WRT_FREQ_INNER= 50
OUTPUT_FILES= ( SURFACE_CSV )
SURFACE_FILENAME= surface_flow
WRT_FORCES_BREAKDOWN= YES
"""
    (d/'run.cfg').write_text(cfg, encoding='ascii')
    t0 = time.time()
    res = subprocess.run([str(SU2_EXE), '-t', '12', 'run.cfg'], cwd=d, capture_output=True, text=True, timeout=900)
    dt = time.time()-t0; log = res.stdout + '\n' + res.stderr; (d/'su2.log').write_text(log, encoding='utf-8', errors='ignore')
    h = pd.read_csv(d/'history.csv', skipinitialspace=True); h.columns = h.columns.str.strip().str.strip('"').str.strip()
    tl = h.tail(min(30, len(h)))
    txt = (d/'forces_breakdown.dat').read_text(errors='ignore')
    mcd = re.search(r'Total CD:\s*([-+\d.eE]+)\s*\|\s*Pressure[^:]*:\s*([-+\d.eE]+)\s*\|\s*Friction[^:]*:\s*([-+\d.eE]+)', txt)
    cd_p, cd_f = (float(mcd.group(2)), float(mcd.group(3))) if mcd else (float('nan'), float('nan'))
    mht = re.search(r'Surface name: htail.*?Total CL[^:]*:\s*([-+\d.eE]+).*?Total CMy[^:]*:\s*([-+\d.eE]+)', txt, re.S)
    cl_ht, cm_ht = (float(mht.group(1)), float(mht.group(2))) if mht else (float('nan'), float('nan'))
    rec = dict(tag=tag, mesh=mname, aoa=aoa, rc=res.returncode, exit_ok=('Exit Success' in log), conv_ok=('All convergence criteria satisfied' in log),
               dt_s=round(dt,1), iters=len(h), CL=float(tl['CL'].mean()), CD=float(tl['CD'].mean()), CD_pres=cd_p, CD_fric=cd_f,
               CMy=float(tl['CMy'].mean()), CL_ht=cl_ht, CMy_ht=cm_ht, rms_P=float(h['rms[P]'].iloc[-1]))
    dj.write_text(json.dumps(rec, indent=2), encoding='utf-8')
    print(f"[SU2-R4] {tag:12s} ok={int(rec['exit_ok'])}/{int(rec['conv_ok'])} it={len(h):3d} dt={dt:5.1f}s | CL={rec['CL']:+.4f} CDp={cd_p:.5f} CMy={rec['CMy']:+.4f} | ht_CL={cl_ht:+.4f} ht_CMy={cm_ht:+.4f} rmsP={rec['rms_P']:+.2f}", flush=True)
    return rec

if __name__ == '__main__':
    build_mesh('htfine_it05', 0.50, 0.0012)
    build_mesh('htfine_it15', 1.50, 0.0012)
    build_mesh('htfine_it20', 2.00, 0.0012)
    with ThreadPoolExecutor(2) as pool:
        res = list(pool.map(run_su2, [
            ('htf_it05_a4', 'htfine_it05', 4.0, 600),
            ('htf_it15_a4', 'htfine_it15', 4.0, 600),
            ('htf_it20_a4', 'htfine_it20', 4.0, 600),
        ]))
    df = pd.DataFrame(res)
    df.to_csv(DST / 'rans_r4_htfine_calib.csv', index=False)
    print('\n=== RESOLVED 1.2 mm HTAIL 3D SU2 RANS dCm/dit ===')
    c05 = df[df['tag']=='htf_it05_a4'].iloc[0]
    c15 = df[df['tag']=='htf_it15_a4'].iloc[0]
    c20 = df[df['tag']=='htf_it20_a4'].iloc[0]
    print(f'  0.50 -> 1.50 deg: dCMy/dit = {(c15.CMy - c05.CMy)/1.0:+.5f}/deg (htail only: {(c15.CMy_ht - c05.CMy_ht)/1.0:+.5f}/deg)')
    print(f'  1.50 -> 2.00 deg: dCMy/dit = {(c20.CMy - c15.CMy)/0.5:+.5f}/deg (htail only: {(c20.CMy_ht - c15.CMy_ht)/0.5:+.5f}/deg)')
    print(f'  0.50 -> 2.00 deg: dCMy/dit = {(c20.CMy - c05.CMy)/1.5:+.5f}/deg')
