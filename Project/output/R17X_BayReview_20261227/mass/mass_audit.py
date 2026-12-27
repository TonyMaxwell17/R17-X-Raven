"""R17X A | reproducible BOM, STEP and three-target inertia audit. No upstream execution."""
from pathlib import Path
import sys,os,csv,json,math,itertools,hashlib
import numpy as np
D=Path(__file__).resolve().parent
OUT=Path(os.environ.get('R17_OUTPUT',D.parent/'inputs/output')).resolve()
R=OUT/'R17_Raven_Reconcile_20261226_221500'
C=R/'03_CAD_R17_R4_1'
cad_roots=[C,OUT/'R17_Raven_R4_Freeze_20261226_204000/02_CAD_R17_R4',OUT/'R17_Gemini_Optimize_20261226_150200/01_CAD_R17']
sys.path.insert(0,str(OUT/'R17_RANS_20261226_113500/tools/gmsh_sdk/gmsh-4.13.1-Windows64-sdk/lib'))
import gmsh
from field_trim import corners
np.set_printoptions(precision=13)
axes='xyz'
rot=np.diag([-1.,1.,-1.])
X=np.array
def columns(mat,prefix='',unit='kg_m2'):
    return {prefix+'I'+axes[i]+axes[j]+'_'+unit:mat[i,j] for i,j in itertools.product(range(3),repeat=2)}
def vector(v,prefix='',unit='mm'):
    return {prefix+k+'_'+unit:t for k,t in zip(axes,v)}
def read(f,k):
    with open(f,encoding='utf-8-sig') as h:
        a=list(csv.DictReader(h))
        b={p[k]:p for p in a}
        assert len(a)==len(b)
        return b
def save(name,rows):
    with (D/name).open('w',newline='',encoding='utf-8-sig') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]))
        w.writeheader();w.writerows(rows)
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def pa(v): return np.eye(3)*np.dot(v,v)-np.outer(v,v)
def box(d):
    v=np.square(d)
    return np.diag((sum(v)-v)/12.)
def agg(parts):
    M=math.fsum(a for a,p,j in parts.values())
    Q=np.array([math.fsum(a*p[i] for a,p,j in parts.values()) for i in range(3)])
    cg=Q/M
    I=sum(m*(j+pa(p-cg)) for m,p,j in parts.values())*1e-9
    I0=sum(m*(j+pa(p)) for m,p,j in parts.values())
    err=np.max(abs(I-(I0-M*pa(cg))*1e-9))
    assert err < 1e-16 and np.allclose(I,I.T,atol=1e-17,rtol=1e-12)
    l=np.linalg.eigvalsh(I)
    assert l[0]>0 and l[2]<sum(l[:2])
    return M,Q,cg,I,err
B=read(C/'r4_1_corrected_bom.csv','part')
A=read(C/'sw_parts_audit.csv','id')
ver=json.loads((C/'cad_r4_1_verification.json').read_text())
legacy=json.loads((R/'final_recommended_spec.json').read_text())
assert len(A)==81 and 'BlockSPACE' not in B and B.pop('ballast')
refs=['HookREF','BlockSPACE']
inputs=[C/f for f in ['r4_1_corrected_bom.csv','sw_parts_audit.csv','cad_r4_1_verification.json','R17_FINAL.step']]+[R/f for f in ['step5_incremental_cad_r4_1.py.txt' if (R/'step5_incremental_cad_r4_1.py.txt').exists() else 'step5_incremental_cad_r4_1.py','final_recommended_spec.json','contact3.py']]
g=gmsh.model
occ=g.occ
gmsh.initialize(readConfigFiles=False)
gmsh.option.setNumber('General.Terminal',0)
def integ(ents):
    ms=[(occ.getMass(*e),X(occ.getCenterOfMass(*e)),X(occ.getMatrixOfInertia(*e)).reshape(3,3)) for e in ents]
    q=sum(m for m,p,j in ms)
    c=sum(m*p for m,p,j in ms)/q
    return q,c,sum(j+m*pa(p-c) for m,p,j in ms)/q
occ.importShapes(str(C/'R17_FINAL.step'),highestDimOnly=False)
occ.synchronize()
assembly={}
for e in g.getEntities(3)+[e for e in g.getEntities(2) if not len(g.getAdjacencies(*e)[0])]:
    part=g.getEntityName(*e).split('/R17_')[-1]
    assert part not in assembly
    assembly[part]=integ([e])
assert set(A)==set(assembly)
baseline={};all_step={};audit=[];methods={};types={};source={}
for k,r in B.items():
    w=float(r['mass_g']);p=X([float(r[a+'_mm']) for a in axes])
    if k not in A or k in refs:
        j=np.zeros((3,3))
        all_step[k]=(w,p,j);method='point'
        ty='fixed';src='BOM'
    else:
        sw=A[k];m=X([float(sw['c'+a+'_mm']) for a in axes])
        dim=2 if k.startswith('Film') else 3
        ty='film' if dim==2 else 'solid'
        assert float(sw['mass_g'])==w
        if dim==3: assert np.linalg.norm(m-p)<1e-10
        path=next((x/'parts_step'/(k+'.step') for x in cad_roots if (x/'parts_step'/(k+'.step')).exists()),None)
        if path:
            gmsh.clear()
            inputs.append(path)
            pieces=[e for e in occ.importShapes(str(path)) if e[0]==dim]
            n,c,j=integ(pieces)
            if dim==2: assert np.linalg.norm(c-p)<1e-8
            method='OCC_'+str(dim)+'D'
            src=path.relative_to(OUT).as_posix()
        else:
            dims=X([float(sw[a+'max'])-float(sw[a+'min']) for a in axes])
            j=box(dims)
            method='box' if abs(np.prod(dims)-float(sw['vol_mm3']))<1e-4 else 'box_approx'
            src='sw_parts_audit.csv'
        qsw=float(sw['area_mm2'] if dim==2 else sw['vol_mm3'])
        rho={'Balsa':134.,'MPP':45.,'Birch':536.,'Film':63.}[sw['material']]
        qstep,pstep,jstep=assembly[k]
        all_step[k]=(qstep*rho*1e-6,pstep,jstep)
        audit.append(dict(part=k,dim=dim,material=sw['material'],density_kgm3_or_gm2=rho,
            native_mmD=qsw,OCC_mmD=qstep,diff_pct=(qstep/qsw-1)*100,native_mass_g=w,from_native_g=qsw*rho*1e-6,
            from_STEP_g=qstep*rho*1e-6,**vector(p,'BOM_'),**vector(pstep,'STEP_'),cg_dist_mm=np.linalg.norm(p-pstep),
            inertia_method=method,STEP_minus_base_J_max_abs_mm2=np.max(abs(jstep-j)),source=src))
    methods[k]=method;types[k]=ty;source[k]=src
    baseline[k]=(w,p,j)
gmsh.finalize()
save('step_integrals.csv',audit)
save('source_hashes.csv',[dict(path=f.relative_to(OUT).as_posix(),sha256=digest(f)) for f in inputs])
sums={ty:math.fsum(w for k,(w,p,j) in baseline.items() if types[k]==ty) for ty in ['solid','film','fixed']}
assert max(abs(sums[k]-w) for k,w in zip(sums,[22.477982,14.543704,3.18]))<1e-10
M0,Q0,C0,I0,_=agg(baseline)
trial=dict(baseline)
trial['BlockBond']=(0.060,X([-248.,0.,-23.9]),np.zeros((3,3)))
all_step['BlockBond']=trial['BlockBond']
models={
 'A_CAD':(baseline,-18.,np.diag([24.,120.,120.])),
 'A_limit22_math':(baseline,-18.,box([22,12,12])),
 'A_trial20':(trial,-17.9,box([20,12,11.8])),
 'A_STEP_crosscheck':(all_step,-17.9,box([20,12,11.8]))}
targets=[46.25,45.75,46.50]
rows=[];ledgers=[];comp={};tol=[];sens=[];space=[]
for model,(parts,z,j) in models.items():
  for tg in targets:
    for tail in ([0.,0.1,0.2,0.3] if model in ['A_CAD','A_trial20'] and tg==46.25 else [0.]):
        items=dict(parts)
        if tail: items['TailDelta']=(tail,X([338.,0.,14.]),np.zeros((3,3)))
        M,Q,c,_,_=agg(items)
        xb=-248.
        mb=(Q[0]-tg*M)/(tg-xb)
        items['ballast']=(mb,X([xb,0.,z]),j)
        total,mom,cg,I,err=agg(items)
        assert abs(cg[0]-tg)<1e-10
        if model=='A_CAD' and tail==0:
            comp[tg]=total,cg,I
            if tg==46.25:
                assert abs(total-ver['m_flight_g'])<1e-11 and np.max(abs(cg-ver['cg_mm']))<1e-11
                assert np.max(abs(I-ver['inertia_kgm2']))<1e-15
            for L,W,H in [(22,12,12),(20,12,11.8),(19,11,11.5),(18,10,10)]:
                V=L*W*H/1000.
                if tail==0:
                    space.append(dict(target_mm=tg,ballast_g=mb,L_mm=L,W_mm=W,H_mm=H,max_volume_cm3=V,min_bulk_density_g_cm3=mb/V,
                        scope='reference_only' if L==22 else 'unverified_fit'))
            if tail==0:
                for name,v in [('dry_mass_g',0.01),('dry_cg_mm',0.05),('balance_g',0.005),('balance_g',0.01),('balance_g',0.07),('balance_x_mm',0.25),('block_glue_g',0.005),('deck_glue_g',0.005),('tail_glue_g',0.010)]:
                    for d in [v,-v]:
                        weights=[(M+(d if name=='dry_mass_g' else 0.),c[0]+(d if name=='dry_cg_mm' else 0.)),(mb+(d if name=='balance_g' else 0.),xb+(d if name=='balance_x_mm' else 0.))]
                        for label,x in [('block_glue_g',-248.),('deck_glue_g',-152.),('tail_glue_g',275.)]:
                            if label==name: weights.append((d,x))
                        xc=sum(w*x for w,x in weights)/sum(w for w,x in weights)
                        sens.append(dict(target_mm=tg,parameter=name,change=d,XCG_mm=xc,shift_mm=xc-tg,in_window=45.75<=xc<=46.5))
                for name,unc in [('half_digit_only',[0,0,0.005,0,0,0,0]),('tighter',[.01,.05,.0075,.25,.003,.003,.005]),('controlled',[.01,.05,.01,.25,.005,.005,.01]),('larger_errors',[.02,.10,.015,.25,.01,.01,.02])]:
                    a,b,N=corners(M,c[0],mb,xb,unc)
                    tol.append(dict(target_mm=tg,case=name,n=N,**dict(zip('dM_g dX0_mm dmb_g dxb_mm dBlock_g dDeck_g dTail_g'.split(),unc)),xmin_mm=a,xmax_mm=b,margin_mm=min(a-45.75,46.50-b),within_window=a>=45.75 and b<=46.50))
        p0,c0,i0=comp[tg]
        base=comp[46.25]
        rows.append(dict(model=model,target_mm=tg,tail_extra_g=tail,nonballast_g=M,**vector(Q,'nonballast_Q','g_mm'),**vector(c,'nonballast_CG_'),ballast_g=mb,total_g=total,
            **vector(cg,'CG_'),**columns(I),**columns(rot@I@rot,'body_'),
            dtotal_same_target_CAD_g=total-p0,**vector(cg-c0,'dCG_same_target_CAD_'),**columns(I-i0,'d_same_target_CAD_'),
            dtotal_nominal_CAD_g=total-base[0],**vector(cg-base[1],'dCG_nominal_CAD_'),**columns(I-base[2],'d_nominal_CAD_'),origin_check_max_abs_kg_m2=err))
        for k,(m,p,ji) in items.items():
            ledgers.append(dict(model=model,target_mm=tg,tail_extra_g=tail,part=k,category=types.get(k,'variable'),J_method=methods.get(k,'point' if k=='TailDelta' else 'assumed') if model!='A_STEP_crosscheck' or types.get(k) not in ['solid','film'] else 'assembly_STEP',mass_g=m,
                          **vector(p),**vector(m*p,'Q','g_mm'),**columns(ji,'specific_','mm2'),**columns(1e-9*m*(ji+pa(p-cg)),'at_CG_')))
save('mass_inertia.csv',rows);save('mass_ledger.csv',ledgers);save('tolerance.csv',tol);save('sensitivity.csv',sens);save('feasibility.csv',space)
summary=dict(mass_g=sums,nonballast_g=M0,Q0_g_mm=Q0.tolist(),C0_mm=C0.tolist(),
             A_CAD_I_max_abs_diff_kg_m2=float(np.max(abs(comp[46.25][2]-ver['inertia_kgm2']))),
             max_origin_inertia_diff_kg_m2=float(max(r['origin_check_max_abs_kg_m2'] for r in rows)),
             STEP_film_total_g=sum(a['from_STEP_g'] for a in audit if a['dim']==2),
             STEP_max_abs_film_cg_dist_mm=max(a['cg_dist_mm'] for a in audit if a['dim']==2),
             A_CAD_minus_old_spec_g=comp[46.25][0]-legacy['mass_g'],
             J_method_counts={name:list(methods.values()).count(name) for name in sorted(set(methods.values()))},
             python=sys.version,numpy=np.__version__,gmsh=gmsh.__version__)
(D/'audit.json').write_text(json.dumps(summary,indent=2),encoding='utf8')
print(json.dumps(summary,indent=2))
for r in rows: print(*[r[k] for k in ['model','target_mm','tail_extra_g','ballast_g','total_g','CG_z_mm','Iyy_kg_m2','Ixz_kg_m2']])
