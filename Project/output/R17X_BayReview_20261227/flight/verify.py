"""Independent checks for the recorded run folders. Read-only on original project files."""
import json,sys,hashlib,marshal
from pathlib import Path
import pandas as pd,numpy as np
from scipy.spatial import ConvexHull
D=Path(__file__).resolve().parent
run=(D/sys.argv[1]).resolve() if len(sys.argv)>1 else sorted(D.glob('run_*'))[-1]
fine=(D/sys.argv[2]).resolve() if len(sys.argv)>2 else sorted(p for p in D.glob('fine_*') if p.is_dir())[-1]
assert run.parent==fine.parent==D and run.name.startswith('run_') and fine.name.startswith('fine_')
W=D.parents[2]/'output'/'R17_Raven_Reconcile_20261226_221500'
cad=W/'03_CAD_R17_R4_1'
all_inputs=pd.concat([pd.read_csv(p) for p in [run/'inputs_sha256.csv',run/'comparison_sha256.csv',fine/'inputs_sha256.csv']]).drop_duplicates()
changed=[]
code_sources=[]
for r in all_inputs.itertuples():
    p=Path(r.path)
    with p.open('rb') as f:
        if hashlib.file_digest(f,'sha256').hexdigest()!=r.sha256:changed.append(str(p))
    if p.suffix=='.pyc' and 'R16F5_FINAL' not in str(p):
        src=p.parent.parent/(p.stem.split('.')[0]+'.py')
        mc=marshal.loads(p.read_bytes()[16:])
        assert mc==compile(src.read_bytes(),mc.co_filename,'exec')
        code_sources.append(dict(path=str(src),sha256=hashlib.sha256(src.read_bytes()).hexdigest()))
assert not changed,changed
with np.load(run/'A_t0_d0.npz') as a, np.load(run/'CAD_t0_d0.npz') as b:
    q=a['Q']; z=a['Z']
    assert np.array_equal(q[:,[1,9,10,11,12,14,15,16,*range(17,59)]],b['Q'][:,[1,9,10,11,12,14,15,16,*range(17,59)]])
    assert np.array_equal(z[:,[3,4,5,6,8]],b['Z'][:,[3,4,5,6,8]])
    assert np.array_equal(a['geom'],b['geom']) and np.array_equal(a['B'],b['B'])
    assert np.all(q[:,12]==17.4) and np.all(q[:,9]==2.) and np.all(q[:,41]==5.)
    assert np.allclose(q[0,38:41],[.84,.114525,.13797642436])
    assert abs(np.degrees(q[0,53])-json.loads((W/'final_recommended_spec.json').read_text())['metrics_2820']['an_deg'])<1e-12
    pts=pd.read_csv(cad/'sw_pts_raw.csv')
    cloud=pts[['x','y','z']].to_numpy()
    keep=ConvexHull(cloud).vertices
    assert np.array_equal(cloud[keep]*[-.001,.001,-.001],a['B'])
    assert 'BlockSPACE' not in set(pts.id.iloc[keep]) and 'HookREF' in set(pts.id.iloc[keep])
    for side,sg in [('L',-1),('R',1)]:
        cap=cloud[pts.id=='ShoeCap'+side]
        err=cap[:,2]-(-5.95+(134.-cap[:,0])*np.tan(q[0,53]))
        assert np.max(np.minimum(np.abs(err),np.abs(err-.8)))<.001
        assert np.allclose(cap[:,:2].min(0),[116,160*sg-8]) and np.allclose(cap[:,:2].max(0),[134,160*sg+8])
    result=dict(hash_records_checked=len(all_inputs),changed=changed,bytecode_matches_source=code_sources,
        cloud_size=len(pts),cloud_part_count=len(set(pts.id)),hull_part_counts=pts.id.iloc[keep].value_counts().to_dict(),
        samples=int(len(q)),sample_cg_min_mm=float(q[:,1].min()),sample_cg_max_mm=float(q[:,1].max()),
        samples_outside_trim_window=int(((q[:,1]<45.75)|(q[:,1]>46.5)).sum()),
        shoe_angle_deg=float(np.degrees(q[0,53])),shoe_x_mm=float(q[0,52]),shoe_z_mm=float(q[0,54]),
        raw_alpha_max_above12=int(sum(a['fl'][:,5]>12)),raw_alpha_max_above18=int(sum(a['fl'][:,5]>18)))
base=pd.read_csv(run/'comparison.csv').set_index('name')
supp=pd.read_csv(fine/'all_050ms.csv').set_index('name')
assert len(supp)==8
delta=[]
for n,s in supp.iterrows():
    c=base.loc[n]
    assert s.n==c.n==2820 and s.fail==c.fail==0
    fn=(run/'A_fine.npz') if n=='A_t0_d0' else (fine/(n+'_fine.npz'))
    orig=np.load(run/(n+'.npz')); new=np.load(fn)
    for k in ['Q','Z','B','idx','lc','pn','BRAKES','geom']:assert np.array_equal(orig[k],new[k])
    fl=new['fl']
    changed=fl[:,9]!=orig['fl'][:,9]
    delta.append(dict(name=n,max_quantile_delta_mm=max(abs(c[p]-s[p])*1000 for p in ('p10','p50','p90')),
        d_deep=int(s.deep-c.deep),d_steep=int(s.steep-c.steep),d_wins=int(s.wins-c.wins),d_out=int(s.out-c.out),
        deep_changed_indices=orig['idx'][changed].tolist()))
result['timestep_deltas']=delta
(run/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf8')
print(json.dumps(result,indent=2))

