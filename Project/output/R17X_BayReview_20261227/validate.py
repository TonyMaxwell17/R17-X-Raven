"""Cross-check the delivered artifacts locally. Does not open CAD or write to sources."""
from pathlib import Path, PureWindowsPath
from hashlib import sha256
from zipfile import ZipFile
import csv, json, re, os, tempfile
import numpy as np
import pandas as pd
import pymupdf
os.environ.setdefault('XDG_CACHE_HOME',tempfile.gettempdir())
import ezdxf

D=Path(__file__).resolve().parent
def check(test, detail):
    if not test:
        raise ValueError(detail)
def read(f):
    with (D/f).open(encoding='utf-8-sig',newline='') as fh:
        return list(csv.DictReader(fh))
def df(f):
    return pd.read_csv(D/f,encoding='utf-8-sig',float_precision='round_trip')
def digest(p):
    return sha256((D/p).read_bytes()).hexdigest()
def near(x,y,eps=1e-9):
    check(np.allclose(x,y,rtol=0,atol=eps),f'{x} versus {y}')
summary=dict(release='HOLD',scope='Evidence consistency only. No physical tests or native CAD execution.')
entries=read('input_fingerprints.csv')
check(len({r['relative'] for r in entries})==len(entries)==188,'inputs count')
for r in entries:
    p=Path('inputs')/r['relative']
    check(digest(p)==r['sha256'].lower(),p)
summary['verified_inputs']=len(entries)
original={r['Path'].replace('\\','/').split('/03_CAD_R17_R4_1/')[-1]:r['Hash'].lower() for r in read('cad/original_sha256.csv')}
delta=read('cad/source_delta.csv')
check(len(delta)==len(original)==108,'snapshot count')
changed=[]
with ZipFile(D/'cad/R41_source_after_pack.zip') as z:
    check(len(z.namelist())==108,'archive member count')
    for r in delta:
        path=r['path']
        h=sha256(z.read('03_CAD_R17_R4_1/'+path)).hexdigest()
        check(original[path]==r['original_sha256'] and h==r['post_pack_source_sha256'],path)
        if h!=original[path]:
            changed.append(path)
        if path.startswith('SW/'):
            check(r['delivery_sha256']==digest('cad/A/'+path),path)
            if not path.endswith('.SLDASM'):
                check(original[path]==r['delivery_sha256'],path)
check(changed==['SW/R17_FINAL.SLDASM'],changed)
check(len(list((D/'cad/A/SW').glob('*.SLDPRT')))==81,'part count')
summary['original_bytes_NOT_preserved']=changed
summary['unchanged_source_files']=len(delta)-len(changed)
summary['secondary_post_export_reopen']='incomplete'
primary=(D/'cad/A/reopen.log').read_text(encoding='utf-8-sig')
check('DONE.' in primary and primary.count('81/81 fixed, resolved, local, identity. Check3 total=0 top-level feature flags=0 NeedsRebuild2=0')==4 and 'Interference count excluding coincident=0' in primary,'primary log')
base=df('cad/A/source.csv').set_index('id').sort_index()
check(base.index.nunique()==len(base)==81,'component IDs')
maxdiff=0
for f in ['A/before_save','A/reopen','A/post_export','secondary_log/source','secondary_log/reopen']:
    x=df('cad/'+f+'.csv').set_index('id').sort_index()
    check(x.index.equals(base.index) and (x.nCheck3==0).all(),f)
    if f.startswith('A/'):
        for s in x.path:
            path=PureWindowsPath(s)
            check(path.parent.parts[-3:]==('cad','A','SW') and (D/'cad/A/SW'/path.name).is_file(),s)
    diff=np.abs(x.iloc[:,1:].values-base.iloc[:,1:].values).max()
    check(diff<1e-8,f)
    maxdiff=max(maxdiff,float(diff))
summary['max_native_numeric_difference']=maxdiff
for tag,n in [('R17_FINAL',77),('R17_Body',30)]:
    x=df('analysis/'+tag+'_audit.csv')
    check(len(x)==n and x.id.nunique()==n,tag)
    near(x[['dV_originalSTEP','dCG_originalSTEP']].values,0)
    summary[tag]=dict(solids=n,SW_max_abs_delta_V_mm3=float(x.dV_SW.abs().max()),SW_max_delta_CG_mm=float(x.dCG_SW.abs().max()))
check(len(df('analysis/films.csv'))==4,'film count')
s=df('analysis/sections.csv').set_index('key')
near(s.loc[['A','B'],'Iy_mm4'],[5171.15151515152,2784])
near(s.loc[['A','B'],'J_approx_mm4'],[6330.256,58])
paths=df('analysis/paths.csv')
conf=paths[paths.intersection_mm3>1e-5]
check(set(conf.stage)=={'A_closed_forbidden','B_forbidden'},'sweep conflicts')
near(conf[conf.stage=='A_closed_forbidden'].intersection_mm3,264)
ops=df('analysis/operations.csv')
check(len(ops)==11 and (ops.max_intersection_mm3<=1e-5).all(),'operations')
summary['nominal_clear_operations']=len(ops)
packing=df('analysis/packing.csv')
residual={}
for _,row in packing.iterrows():
    tag=f"{row.roll:g}_{row.delta:g}"
    x=df('analysis/grid_'+tag+'.csv')
    check(len(x)==row.n==17**3 and len(x.iloc[:,:3].drop_duplicates())==17**3,tag)
    for a in ['dx','dy','dz']:
        near(sorted(x[a].unique()),np.linspace(-row.delta,row.delta,17))
    v=x.iloc[:,3:].min().to_numpy()
    near(v,row[x.columns[3:]].to_numpy(float))
    near(v.min(),row['min'])
    near(2.75+420*np.deg2rad(.25)+4,row.allowance)
    near(v.min()-row.allowance-row.guard,row.residual)
    residual[tag]=float(row.residual)
check(len(residual)==4 and residual['-12.8_1']>5,'packing')
summary['grid_residual_mm']=residual

run=D/'flight/run_20261227_120136_097770'
fine=D/'flight/fine_20261227_120637_203674'
tables=[df(run/'comparison.csv'),df(fine/'all_050ms.csv')]
check([len(x) for x in tables]==[20,8],'matrix')
data={}
for p in [*run.glob('*.npz'),*fine.glob('*.npz')]:
    with np.load(p,allow_pickle=False) as batch:
        idx=batch['idx'].astype('<i8')
        check(idx.shape==(2820,) and sha256(idx.tobytes()).hexdigest()=='0efc267e4fed6497ff630da928243eeb224c2bcde0f5b26fbc23799a04ddb47f',p)
        fl,lc=batch['fl'],batch['lc']
        check(len(fl)==len(lc)==2820 and np.isfinite(fl).all(),p)
        data[p.stem]=(fl[:,2],np.array([fl[:,9].sum(),fl[:,10].sum(),(fl[:,0]!=0).sum(),((fl[:,7]>0)|(lc[:,9]>0)).sum()]))
check(len(data)==27,'NPZ count')
checked=set()
for i,table in enumerate(tables):
    for row in table.itertuples():
        key=row.name if i==0 else ('A_fine' if row.name=='A_t0_d0' else row.name+'_fine')
        y,flags=data[key]
        near(np.percentile(y,[10,50,90]),[row.p10,row.p50,row.p90])
        near(flags,[row.deep,row.steep,row.fail,row.out])
        check(row.n==2820 and (y>data['F5_fine' if key.endswith('_fine') else 'F5'][0]).sum()==row.wins,key)
        checked.add(key)
for row in df(run/'dt_check.csv').itertuples():
    raw=row.name.replace('_fine','')
    a=data[raw if raw=='F5' else raw+'_t0_d0'][0]
    b=data[row.name][0]
    near(abs(b-a).max(),row.max_abs_pair_error_m)
    near(1000*(np.percentile(b,[10,50,90])-np.percentile(a,[10,50,90])),[row.dP10_mm,row.dP50_mm,row.dP90_mm])
    checked.add(row.name)
check(checked==set(data),'unaccounted batches')
repeat=(D/'flight/repeat.log').read_text(encoding='utf-8-sig')
check('All batch arrays identical' in repeat and all('equal '+k+'.npz' in repeat for k in data),'rerun evidence')
summary['paired_batches_checked']=len(checked)
summary['A_distance_m']=np.percentile(data['A_t0_d0'][0],[10,50,90]).tolist()
summary['A_deep_steep_fail_out']=data['A_t0_d0'][1].tolist()
cost=df('manufacture/budget.csv')
near([cost.cost_RMB.sum(),cost.quantity.sum(),cost.flight_blanks.sum(),cost.coupon_blanks.sum()],[82.5,6,90,33])
summary['priced_materials_CNY']=float(cost.cost_RMB.sum())
for pdf in ['drawings/R17X_Bay_A.pdf','manufacture/layout.pdf']:
    with pymupdf.open(str(D/pdf)) as doc:
        check(len(doc)==4 and all(abs(max(pg.rect.width,pg.rect.height)*25.4/72-420)<.2 and len(pg.get_text())>20 for pg in doc),pdf)
        summary[pdf]=len(doc)
dxfs=list((D/'drawings').glob('*.dxf'))
check(len(dxfs)==2,'DXF count')
for p in dxfs:
    doc=ezdxf.readfile(p)
    check(len(doc.modelspace()) and not doc.audit().has_errors and doc.units==4,p)
for md in D.rglob('*.md'):
    if 'inputs' in md.relative_to(D).parts: continue
    for ref in re.findall(r'\]\(([^)]+)\)',md.read_text(encoding='utf-8-sig')):
        if not ref.startswith(('http:','https:','#')):
            check((md.parent/ref.split('#')[0]).exists(),(md,ref))
summary['consistency_checks']='passed with listed exceptions'
report=json.dumps(summary,indent=2,ensure_ascii=False)
(D/'validation.json').write_text(report+'\n',encoding='utf-8')
print(report)
