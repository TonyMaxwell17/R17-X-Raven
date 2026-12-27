"""Generate numerical tables + flight review for a completed replay_bay.py run.
Usage: python -B analyse.py [run_YYYYmmdd_...] (default last run)."""
import os,sys,hashlib,json
from pathlib import Path
import numpy as np,pandas as pd
D=Path(__file__).resolve().parent
R=(D/sys.argv[1]).resolve() if len(sys.argv)>1 else sorted(D.glob('run_*'))[-1]
assert R.parent==D and R.name.startswith('run_')
P=D.parents[2]
W=P/'output'/'R17_Raven_Reconcile_20261226_221500'
C=W/'03_CAD_R17_R4_1'
V=Path.home()/'Documents'/'Codex'/'2026-12-27'/'ppt-pdr'
G=P/'output'/'R17_Raven_R4_Freeze_20261226_204000'
old=pd.read_csv(V/'work'/'results.csv')
reference=pd.read_csv(W/'final_2820_comparison.csv').query("name=='F5'").iloc[0]
compare=pd.read_csv(D.parent/'mass'/'mass_inertia.csv',float_precision='round_trip')
masses=pd.read_csv(R/'mass_inputs.csv',float_precision='round_trip').set_index('name')
def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()
dep=[G/'step_r4_htfine_su2.py',G/'step_r4_full_su2_polar.py',P/'output'/'R17_Raven_Trim_1798287174680'/'locked.json',W/'locked.json',W/'step5_incremental_cad_r4_1.py',W/'final_2820_comparison.csv',V/'work'/'results.csv',V/'work'/'current.py',V/'work'/'replay.py',D.parent/'mass'/'mass_inertia.csv',D/'replay_bay.py',D/'analyse.py']
assert sha(dep[2])==sha(dep[3])
pd.DataFrame([dict(path=str(p),sha256=sha(p)) for p in dep]).to_csv(R/'comparison_sha256.csv',index=False)
assert len(masses)==16
checks=[]
for n,m in masses.iterrows():
    model='A_CAD' if n.startswith('CAD') else 'A_trial20'
    row=compare[(compare.model==model)&(compare.target_mm==46.25)&(compare.tail_extra_g==m.tail_g)]
    assert len(row)==1
    x=row.iloc[0]
    mass_error=max(abs(m.mass_g-x.total_g),abs(m.ballast_g-x.ballast_g))
    cg_error=max(abs(m[a+'_mm']-x['CG_'+a+'_mm']) for a in 'xyz')
    I_error=max(abs(m[f'I{j+1}{k+1}_kgm2']-x[f'I{a}{b}_kg_m2']) for j,a in enumerate('xyz') for k,b in enumerate('xyz'))
    assert mass_error<1e-10 and cg_error<1e-10 and I_error<1e-15
    checks.append(dict(name=n,model=model,mass_error_g=mass_error,cg_error_mm=cg_error,I_error_kgm2=I_error))
pd.DataFrame(checks).to_csv(R/'mass_crosscheck.csv',index=False)
cases=['F5',*masses.index,'F5_fine','CAD_fine','A_fine']
pin_names='60 35 28 short35 35return 35return90 upright early35 late35 60return short28 short35return'.split()
rows=[]; pins=[]; load=[]; ctrl=[]; checks2=[]
def quant(y):return np.percentile(y,[10,50,90])
def boot(y,f5):
    samp=np.random.default_rng(2026)
    res=[]
    for k in range(10):
        idx=samp.integers(0,len(y),(100,len(y)))
        res.append((np.percentile(y[idx],[10,50],axis=1)-np.percentile(f5[idx],[10,50],axis=1))*100)
    return np.percentile(np.hstack(res),[2.5,97.5],axis=1).T
def frac(a,mask):return int((a[mask]>0).sum())
def pc(x):
    return {key:val for key,val in zip(['min','p10','p50','p90','p95','max'],np.percentile(x,[0,10,50,90,95,100]))}
idx0=np.load(R/'F5.npz')['idx']
for n in cases:
    fine=n.endswith('_fine')
    with np.load(R/(n+'.npz')) as src:
        idx,Q,Z,br,fl,lc,pn=[src[k] for k in ('idx','Q','Z','BRAKES','fl','lc','pn')]
    assert np.array_equal(idx,idx0) and len(idx)==2820
    f5=np.load(R/('F5_fine.npz' if fine else 'F5.npz'))['fl'][:,2]
    cad=np.load(R/('CAD_fine.npz' if fine else 'CAD_t0_d0.npz'))['fl'][:,2]
    y=fl[:,2]
    isf=n.startswith('F5')
    m=masses.loc[n.split('_')[0]+'_t0_d0' if fine else n] if not isf else None
    row=dict(name=n,n=len(idx),dt_launch_ms=.5,dt_flight_ms=.5 if fine else 2.,
             tail_g=0 if isf else m.tail_g,delta_CD=0 if isf else m.drag,
             mass_g=reference.mass_g if isf else m.mass_g,ballast_g=0 if isf else m.ballast_g,
             p10=quant(y)[0],p50=quant(y)[1],p90=quant(y)[2],deep=int(fl[:,9].sum()),steep=int(fl[:,10].sum()),
             stall=int(fl[:,6].sum()),fail=int((fl[:,0]!=0).sum()),out=int(((fl[:,7]>0)|(lc[:,9]>0)).sum()),
             rail=int((lc[:,13]<0).sum()),rail_min_mm=lc[:,13].min(),h6=int((pn[:,0,0,5]<-1e-6).sum()),
             h9=int((pn[:,0,1,5]<-1e-6).sum()),pin35=int((pn[:,1,:,0].min(1)<-1e-5).sum()),
             pin28=int((pn[:,2,:,0].min(1)<-1e-5).sum()),short35=int((pn[:,3,:,0].min(1)<-1e-5).sum()),
             ret35=int((pn[:,4,:,0].min(1)<-1e-5).sum()),v0_p50_m_s=np.median(Q[:,11]),
             wins=int((y>f5).sum()),wins_CAD=int((y>cad).sum()),ties_CAD=int((y==cad).sum()))
    for tag,ref in [('F5',f5),('CAD',cad)]:
        for p,d in zip([10,50,90],(quant(y)-quant(ref))*100):row[f'dP{p}_vs_{tag}_cm']=d
    if not isf:
        ci=boot(y,f5)
        for p,pair in zip([10,50],ci):
            for side,z in zip(['lo','hi'],pair):row[f'dP{p}_vs_F5_ci95_{side}_cm']=z
    rows.append(row)
    if not fine and n.startswith('CAD'):
        r=old[(old['tail']==m.tail_g)&(old['drag']==m.drag)].iloc[0]
        dist=max(abs(row[k]-r[k]) for k in ['p10','p50','p90'])
        counts=max(abs(row[k]-r[k]) for k in ['deep','steep','wins'])
        ci_d=max(abs(ci[0]-np.array([r.low,r.high])))
        checks2.append(dict(name=n,max_distance_error_m=dist,max_count_error=counts,max_CI10_error_cm=ci_d))
        assert dist<1e-10 and counts==0 and ci_d<1e-8
    if n=='F5':
        assert max(abs(row[k]-reference[k]) for k in ['p10','p50','p90'])<1e-10
    for j,mode in enumerate(pin_names):
        gap=pn[:,j,:,0]
        gmin=gap.min(1)
        pins.append(dict(name=n,mode=mode,anypin=(gmin<-1e-5).sum(),hook=(gap[:,0]<-1e-5).sum(),base=(gap[:,1]<-1e-5).sum(),
            belly=(gap[:,2]<-1e-5).sum(),over_02=(gmin<-.2).sum(),over_05=(gmin<-.5).sum(),min_gap_mm=gmin.min(),p05_gap_mm=np.percentile(gmin,5)))
    if n in ('F5','CAD_t0_d0','A_t0_d0','A_fine'):
        v=Q[:,11]
        for tag,x in [('v0_m_s',v),('brake_m',br),('average_launch_m_s2',v*v),('cart_brake_m_s2',v*v/(2*br)),
                      ('stop_ms',2000*br/v),('touchdown_CG_down_m_s',fl[:,3]),('touchdown_pitch_deg',fl[:,4]),('rear_impulse_mNs',lc[:,0]*1000),
                      ('front_impulse_mNs',pn[:,1,0,5])]:
            load.append(dict(name=n,metric=tag,**pc(x)))
    if n in ('F5','CAD_t0_d0','A_t0_d0'):
        d=pd.DataFrame(dict(idx=idx,v0=Q[:,11],brake_m=br,pair_score_m=y,down_m_s=fl[:,3],pitch_deg=fl[:,4],
            fail=fl[:,0],deep=fl[:,9],steep=fl[:,10],out=(fl[:,7]>0)|(lc[:,9]>0),h6=pn[:,0,0,5]<-1e-6,h9=pn[:,0,1,5]<-1e-6,
            pin35=pn[:,1,:,0].min(1)<-1e-5,pin28=pn[:,2,:,0].min(1)<-1e-5,score_delta_F5=y-f5,score_delta_CAD=y-cad))
        d.to_csv(R/(n+'_pairs.csv'),index=False)
    if fine:
        coarse_name=n.split('_')[0]+('_t0_d0' if not isf else '')
        orig=np.load(R/(coarse_name+'.npz'))
        assert np.array_equal(lc,orig['lc']) and np.array_equal(pn,orig['pn'])
        err=fl[:,2]-orig['fl'][:,2]
        ctrl.append(dict(name=n,launch_and_pin_arrays_equal=True,max_abs_pair_error_m=np.abs(err).max(),p95_abs_pair_error_m=np.percentile(abs(err),95),
            dP10_mm=(quant(y)-quant(orig['fl'][:,2]))[0]*1000,dP50_mm=(quant(y)-quant(orig['fl'][:,2]))[1]*1000,dP90_mm=(quant(y)-quant(orig['fl'][:,2]))[2]*1000))
for name,data in [('comparison',rows),('pin_flags',pins),('load_inputs',load),('dt_check',ctrl),('reference_check',checks2)]:
    pd.DataFrame(data).to_csv(R/(name+'.csv'),index=False)
df=pd.DataFrame(rows).set_index('name')
print(df[['p10','p50','p90','deep','steep','fail','out','h6','h9','pin35','wins']].to_string())
print(pd.DataFrame(ctrl))
print('max mass difference',pd.DataFrame(checks).iloc[:,2:].max().to_dict())
print('max reference difference',pd.DataFrame(checks2).iloc[:,1:].max().to_dict())

