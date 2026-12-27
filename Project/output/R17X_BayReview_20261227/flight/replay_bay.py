"""R17-X bay review. Run with Anaconda Python 3.13 -B. Requires original project tree, reads only.
Each invocation creates a fresh output and cache. No historical generator entry point is invoked."""
import os, sys, time, hashlib, datetime, re, json, inspect
from pathlib import Path
D=Path(__file__).resolve().parent
START=time.perf_counter()
OUT=D/('run_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
OUT.mkdir()
TMP=OUT/'tmp'
TMP.mkdir()
os.environ.update(NUMBA_CACHE_DIR=str(TMP/'nb'),NUMBA_NUM_THREADS='6',
                  TEMP=str(TMP),TMP=str(TMP),TMPDIR=str(TMP),OPENBLAS_NUM_THREADS='1',
                  MKL_NUM_THREADS='1',OMP_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
sys.dont_write_bytecode=True
P=D.parents[2]
R=P/'output'/'R17_Raven_Reconcile_20261226_221500'
C=R/'03_CAD_R17_R4_1'
V=Path.home()/'Documents'/'Codex'/'2026-12-27'/'ppt-pdr'
G=P/'output'/'R17_Raven_R4_Freeze_20261226_204000'
F=P/'output'/'R16F5_FINAL'
prev=P/'output'/'R17_Independent_20261226_091110_808'
opt=P/'output'/'R17_Opt_20261226_095238'
def log(*s):
    txt=' '.join(map(str,s))
    print(txt,flush=True)
    with (OUT/'run.log').open('a',encoding='utf8') as handle:
        print(txt,file=handle)
log('Output',OUT)
# Stop unexpected Python file writes and side effects, including import-time writes.
reads=set()
def audit(event,args):
    if event=='open' and isinstance(args[0],(str,bytes)):
        path=Path(os.fsdecode(args[0])).absolute()
        if args[2] & (os.O_WRONLY|os.O_RDWR|os.O_CREAT|os.O_TRUNC|os.O_APPEND):
            if not path.resolve().is_relative_to(OUT) and str(args[0])!=os.devnull:
                raise PermissionError('Write outside run denied: '+str(path))
        elif (path.is_relative_to(P) or path.is_relative_to(V)) and not path.is_relative_to(OUT):
            reads.add(path)
    if event in ('os.mkdir','os.remove','os.rename','os.rmdir'):
        for item in (args[:2] if event=='os.rename' else args[:1]):
            if not Path(os.fsdecode(item)).resolve().is_relative_to(OUT):
                raise PermissionError(event+' outside run denied: '+str(item))
sys.addaudithook(audit)
import numpy as np, pandas as pd, numba, llvmlite, scipy
from scipy.spatial import ConvexHull
from numba import njit,prange
def sha(p):
    with p.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
versions=dict(python=sys.version.split()[0],numpy=np.__version__,scipy=scipy.__version__,numba=numba.__version__,pandas=pd.__version__,llvmlite=llvmlite.__version__)
log(versions)
history=json.loads((R/'env_and_hashes.json').read_text())
for k,v in versions.items():assert v==history[k],(k,v)
for key in ['contact3.py','exact.py','cfg3.py','rans_r4_it20_full_polar.csv','db_R17_V4_FINAL.npz']:
    assert sha(R/key)==history['inputs']['G_'+key],key
# Use original input roots, suppress legacy empty directory creation in imported modules.
# Load only functions and declarations before the historical main entry point.
from importlib.util import spec_from_file_location,module_from_spec
def preload(file,omit):
    spec=spec_from_file_location(file.stem,file)
    mod=module_from_spec(spec)
    sys.modules[file.stem]=mod
    s=file.read_text(encoding='utf8')
    assert s.count(omit)==1
    exec(compile(s.replace(omit,'pass'),str(file),'exec'),mod.__dict__)
sys.path.insert(0,str(R))
preload(opt/'step4c_round2_cfd.py','CFD_ROOT.mkdir(exist_ok=True)')
preload(R/'step5_vspaero_candidates.py','VSP_ROOT.mkdir(exist_ok=True)')
src=R/'step4_full_2820_validation.py'
code=src.read_text(encoding='utf8').split('def main():')[0]
code=code.replace("os.environ['NUMBA_CACHE_DIR'] = str(W / 'cache_step4')","")
code=re.sub(r'^W = Path\(.*?\)$','W = R',code,flags=re.M)
assert 'cache_step4' not in code and 'W = R' in code
exec(compile(code,str(src),'exec'))
assert W==R and c3.RUN==R and numba.config.CACHE_DIR==str(TMP/'nb')
os.chdir(OUT)
assert c3.DB_KEYS==['F5','C1_840_M3_IW15','C2_835_M3_IW20','C3_845_M3_IW10','C4_840_M2_IW15','R17_V4_FINAL']
assert len(hold)==2820 and np.array_equal(hold,np.load(R/'R4.1_final_2820.npz')['idx'])
hh=hashlib.sha256(np.ascontiguousarray(hold,dtype='<i8').tobytes()).hexdigest()
assert hh==history['hold_sha256']
log('hold SHA256',hh,'DB_KEYS',c3.DB_KEYS)
assert np.all(Qf5[:,c3.DB_IDX]==0) and np.all(Q[:,c3.DB_IDX]==5)
with np.load(R/'db_R17_V4_FINAL.npz') as db:
    for key,val in [('base',c3.BASE_ARR[5]),('rate_hi',c3.RHI_ARR[5]),('rate_lo',c3.RLO_ARR[5]),('lat',c3.LAT_ARR[5]),('w_chords',c3.CHORD_ARR[5]),('a',c3.A_GRID)]:
        assert np.allclose(db[key],val,rtol=0,atol=1e-12),key
    assert np.allclose(c3.DQ_ARR[5],[db['clq'],db['cq']])
locked=json.loads((R/'locked.json').read_text(encoding='utf8'))
assert [locked[k] for k in 'b cr ct yk dih iw wash bht cht hvt'.split()]==[840,150,105,165,3,2,-2,280,50,94]
assert IT_REF==2 and 'AG03_C085' in locked['wing_af'] and 'NACA0005' in locked['tail_af']
prior=pd.read_csv(G/'baseline_before.csv')
prior={p.replace('\\','/').split('R16F5_FINAL/')[-1]:v.lower() for p,v in zip(prior.Path,prior.SHA256)}
F5check={p.relative_to(F).as_posix():sha(p) for p in F.rglob('*') if p.is_file()}
assert len(F5check)==349 and prior==F5check
log('F5 SHA256 records matching',len(F5check))
# Verify the nine stored CFD points against SU2 run configuration, history and force breakdown files.
rargs=polar_r4()
pol=[]
for row in pol_df.itertuples():
    t=G/'rans_r4'/row.tag
    cfg={k.strip():v.strip() for k,v in (line.split('=',1) for line in (t/'run.cfg').read_text().splitlines() if '=' in line)}
    eq={'SOLVER':'INC_RANS','KIND_TURB_MODEL':'SST','KIND_TRANS_MODEL':'LM','MESH_FILENAME':'../../meshes_r4/htfine_it20.su2'}
    assert all(cfg[k]==v for k,v in eq.items())
    for key,val in [('AOA',row.aoa),('INC_DENSITY_INIT',1.2),('MU_CONSTANT',1.81e-5),('REF_AREA',ref['S_half']),('REF_LENGTH',ref['MAC']),('REF_ORIGIN_MOMENT_X',ref['x_cg']),('REF_ORIGIN_MOMENT_Z',ref['z_cg']),('SIDESLIP_ANGLE',0),('FREESTREAM_TURBULENCEINTENSITY',.0007)]:
        assert abs(float(cfg[key])-val)<5e-7,key
    vel=np.fromstring(cfg['INC_VELOCITY_INIT'].strip('()'),sep=',')
    assert np.allclose(vel,[4*np.cos(row.aoa*RAD),0,4*np.sin(row.aoa*RAD)],rtol=0,atol=1.e-6)
    lg=(t/'su2.log').read_text(encoding='utf8',errors='ignore')
    assert row.rc==0 and row.exit_ok and row.conv_ok and 'Exit Success' in lg and 'All convergence criteria satisfied' in lg
    h=pd.read_csv(t/'history.csv',skipinitialspace=True)
    h.columns=h.columns.str.strip().str.strip('"').str.strip()
    assert len(h)==row.iters and abs(h['rms[P]'].iloc[-1]-row.rms_P)<1e-9 and row.rms_P < -9
    assert np.allclose(h[['CL','CD','CMy']].tail(30).mean(),[row.CL,row.CD,row.CMy],atol=1e-10,rtol=0)
    br=(t/'forces_breakdown.dat').read_text(errors='ignore')
    cdpr=float(re.search(r'Total CD:\s*[-+\d.eE]+\s*\|\s*Pressure[^:]*:\s*([-+\d.eE]+)',br).group(1))
    assert abs(cdpr-row.CD_pres)<1.e-9
    goal=[row.CL,cdpr+CD_FRIC_BL_V4,row.CMy]
    calc=aero_gen(q_ref,4.,row.aoa,0.,*rargs,False)[:3]
    err=np.max(np.abs(np.array(calc)-goal))
    assert err<1e-10
    pol.append(dict(alpha_deg=row.aoa,tag=row.tag,iterations=row.iters,rmsP=row.rms_P,converged=row.conv_ok,CL=row.CL,CD_raw=row.CD,CD_pressure=cdpr,CD_BL=CD_FRIC_BL_V4,CD_used=goal[1],CMy=row.CMy,max_abs_replay_error=err,cfl_adapt=cfg['CFL_ADAPT_PARAM']))
assert len(pol)==9
pd.DataFrame(pol).to_csv(OUT/'polar.csv',index=False)
log('9/9 CFD diagnostics matched. CD_BL',CD_FRIC_BL_V4,'mesh SHA256',sha(G/'meshes_r4'/'htfine_it20.su2'))
os.chdir(R)
u,z,_,geom,qq,oldmass,_,oldCG,oldI,_=build_exact_r4_variant(46.25,2.,2.,6.,-248.,birch_cap=True)
os.chdir(OUT)
# Discard geometry and old inertial approximation from the case builder. Keep sample pairing and launcher.
ver=json.loads((C/'cad_r4_1_verification.json').read_text())
m0=ver['m_flight_g']; cg0=np.array(ver['cg_mm']); I0=np.array(ver['inertia_kgm2'])
mb=ver['m_bal_at_m248_g']
bom=pd.read_csv(C/'r4_1_corrected_bom.csv')
xyz=bom[['x_mm','y_mm','z_mm']].to_numpy()
assert abs(bom.mass_g.sum()-m0)<1.e-10 and np.allclose(bom.mass_g.to_numpy()@xyz/m0,cg0,rtol=0,atol=1.e-10)
assert (bom.part=='ballast').sum()==1 and abs(float(bom.loc[bom.part=='ballast','mass_g'].iloc[0])-mb)<1.e-10
raw=pd.read_csv(C/'sw_pts_raw.csv')
pts=raw[['x','y','z']].to_numpy()
hull=ConvexHull(pts)
Bcad=np.ascontiguousarray(pts[hull.vertices]*[-.001,.001,-.001])
log('CAD cloud/hull',len(pts),len(Bcad),'interfaces',geom,'shoe',u[0,52:59],'nominal angles',np.percentile(u[hold,12],[0,50,100]))
uf=np.column_stack((Qf5,np.tile([126.,8.1*RAD,-5.95+2*np.tan(8.1*RAD),0.,0.,2.],(len(Qf5),1)),np.full(len(Qf5),1.0)))
F5params=(uf,Zf5,Bf5,(seat(2.),*glf5[1:]),F5_RANS_ARGS)
def revise(fit,tail):
    # Use old CAD tensor for comparison only. Replace the archived ballast inertia when modelling trial fit.
    inc=[]
    add=tail*(338.-46.25)/(248.+46.25)
    inc.append((tail,np.array([338.,0,14.]),np.zeros((3,3))))
    b=np.array([-248.,0,-18.])
    j=np.diag([24.,120.,120.])
    if fit:
        inc.extend([(-mb,b.copy(),j),(-.06,np.array([-248.,0,-24.]),np.zeros((3,3))),(.06,np.array([-248.,0,-23.9]),np.zeros((3,3)))])
        b[2]=-17.9
        dims=np.square([20.,12.,11.8])
        j=np.diag((dims.sum()-dims)/12)
        inc.append((mb,b,j))
    inc.append((add,b,j))
    M=m0+tail+add
    cg=(m0*cg0+sum(w*p for w,p,_ in inc))/M
    I=I0+1.e-9*(m0*pa(cg0-cg)+sum(w*(pa(p-cg)+jj) for w,p,jj in inc))
    assert abs(cg[0]-46.25)<1e-10 and np.linalg.eigvalsh(I).min()>0
    return M,mb+add,cg,I
def params(fit,tail,drag):
    M,bal,cg,I=revise(fit,tail)
    a=u.copy(); b=z.copy(); dz=cg[2]-oldCG[2]; th=(17.4+a[:,15])*RAD
    a[:,0]+=M-oldmass; a[:,2]+=dz; a[:,13]+=.001*dz*np.cos(th); b[:,7]+=.001*dz*np.sin(th)
    a[:,3]*=I[1,1]/oldI[1,1]
    for j,(v,w) in enumerate([(0,0),(2,2),(0,2)]): b[:,j]*=I[v,w]/oldI[v,w]
    a[:]=energy_scale_v(a,Qf5,'work_cart0')
    a[:,c3.DXDRAG]+=drag
    def work(q):return .001*q[:,0]*(q[:,11]**2/2+9.80665*.5*np.sin(q[:,12]*RAD))
    err=float(np.max(np.abs(work(a)-work(uf))))
    assert err<1.e-11 and np.array_equal(a[:,12],uf[:,12])
    assert np.allclose(a[:,2],cg[2]) and np.all(a[:,c3.DB_IDX]==5)
    return (a,b,Bcad,geom,rargs),(M,bal,cg,I,err)
# Independent time-step check: same functions and parameters, only flight time step replaced.
finecode=inspect.getsource(batch_coupled_gen.py_func).replace('cache=True','cache=False').replace('def batch_coupled_gen(','def batch_fine(')
assert finecode.count('B, 0.002, y1')==1
finecode=finecode.replace('B, 0.002, y1','B, 0.0005, y1')
launch_gen=c3.launch_gen
flight_gen=c3.flight_gen
PIN_MODES=c3.PIN_MODES
exec(compile(finecode,'<dt_check>','exec'))
def simulate(name,inputs,fine=False):
    a,b,h,g,args=inputs
    log('Starting',name,'wall',round(time.perf_counter()-START,2))
    fl,lc,pn=(batch_fine if fine else batch_coupled_gen)(a[hold],b[hold],BRAKES[hold],*g,25.,True,.0005,8.,h,*args)
    assert np.isfinite(fl).all() and np.isfinite(lc).all() and np.isfinite(pn).all()
    log(name,np.percentile(fl[:,2],[10,50,90]),'deep, steep, fail, out:',int(fl[:,9].sum()),int(fl[:,10].sum()),int((fl[:,0]!=0).sum()),int(((lc[:,9]>0)|(fl[:,7]>0)).sum()))
    np.savez_compressed(OUT/(name+'.npz'),fl=fl,lc=lc,pn=pn,idx=hold,Q=a[hold],Z=b[hold],BRAKES=BRAKES[hold],B=h,geom=np.array(g))
    return fl,lc,pn
simulate('F5',F5params)
massrows=[]
for fit in [False,True]:
    for tail in [0.,.1,.2,.3]:
        for drag in [0.,.003]:
            name=('A' if fit else 'CAD')+'_t%d_d%d'%(round(10*tail),round(1000*drag))
            inputs,(mass,bal,cg,I,err)=params(fit,tail,drag)
            massrows.append(dict(name=name,tail_g=tail,drag=drag,mass_g=mass,ballast_g=bal,x_mm=cg[0],y_mm=cg[1],z_mm=cg[2],**{f'I{j+1}{k+1}_kgm2':I[j,k] for j in range(3) for k in range(3)},max_work_error_J=err))
            pd.DataFrame(massrows).to_csv(OUT/'mass_inputs.csv',index=False)
            simulate(name,inputs)
simulate('F5_fine',F5params,True)
simulate('A_fine',params(True,0.,0.)[0],True)
simulate('CAD_fine',params(False,0.,0.)[0],True)
log('Elapsed',time.perf_counter()-START,'seconds')
files=sorted(p for p in list(reads) if p.is_file())
pd.DataFrame([dict(path=str(p),sha256=sha(p)) for p in files]).to_csv(OUT/'inputs_sha256.csv',index=False)
log('Done.',len(files),'input files recorded.')

