"""Match all 8 trial A sensitivity cells at 0.50 ms in BOTH phases.
Reuses nominal batches from replay_bay.py. Runs the remaining 7 in a fresh isolated cache."""
from pathlib import Path
import sys
folder=Path(__file__).resolve().parent
primary=(folder/sys.argv[1]).resolve() if len(sys.argv)>1 else sorted(folder.glob('run_*'))[-1]
assert primary.parent==folder and primary.name.startswith('run_')
script=folder/'replay_bay.py'
prefix=script.read_text(encoding='utf8').split("simulate('F5',F5params)")[0]
prefix=prefix.replace("OUT=D/('run_'","OUT=D/('fine_'")
assert "OUT=D/('fine_'" in prefix
exec(compile(prefix,str(script),'exec'))
log('Matched primary directory',primary)
tab=[]
def get_npz(f):
    with np.load(f) as d:
        assert np.array_equal(d['idx'],hold)
        return d['fl'],d['lc'],d['pn']
fref=get_npz(primary/'F5_fine.npz')[0]
cref=get_npz(primary/'CAD_fine.npz')[0]
for tail in [0.,.1,.2,.3]:
    for drag in [0.,.003]:
        n='A_t%d_d%d'%(round(tail*10),round(drag*1000))
        inp,mprop=params(True,tail,drag)
        p=primary/(n+'.npz')
        original,l0,p0=get_npz(p)
        with np.load(p) as oldcase:
            for k,x in [('Q',inp[0][hold]),('Z',inp[1][hold]),('B',inp[2]),('BRAKES',BRAKES[hold])]:
                assert np.array_equal(oldcase[k],x)
        if tail or drag:
            fl,lc,pn=simulate(n+'_fine',inp,True)
        else:
            fl,lc,pn=get_npz(primary/'A_fine.npz')
        assert np.array_equal(l0,lc) and np.array_equal(p0,pn)
        def quant(x):return np.percentile(x[:,2],[10,50,90])
        q=quant(fl)
        row=dict(name=n,tail_g=tail,delta_CD=drag,n=len(fl),mass_g=mprop[0],ballast_g=mprop[1],
                p10=q[0],p50=q[1],p90=q[2],deep=int(fl[:,9].sum()),steep=int(fl[:,10].sum()),
                fail=int((fl[:,0]!=0).sum()),out=int(((fl[:,7]>0)|(lc[:,9]>0)).sum()),
                rail=int((lc[:,13]<0).sum()),h6=int((pn[:,0,0,5]<-1e-6).sum()),h9=int((pn[:,0,1,5]<-1e-6).sum()),
                pin35=int((pn[:,1,:,0].min(1)<-1e-5).sum()),pin28=int((pn[:,2,:,0].min(1)<-1e-5).sum()),
                wins=int((fl[:,2]>fref[:,2]).sum()),launch_pin_identical=True,
                max_abs_pair_error_m=max(abs(fl[:,2]-original[:,2])))
        for k,a in [('F5',fref),('CAD',cref),('A_original_dt',original)]:
            for j,dv in zip((10,50,90),q-quant(a)):row[f'dP{j}_vs_{k}_mm']=1000*dv
        tab.append(row)
        pd.DataFrame(tab).to_csv(OUT/'all_050ms.csv',index=False)
log('Elapsed',time.perf_counter()-START,'seconds')
files=sorted(p for p in list(reads) if p.is_file())
pd.DataFrame([dict(path=str(p),sha256=sha(p)) for p in files]).to_csv(OUT/'inputs_sha256.csv',index=False)
log('Complete. All eight A cases at 0.50ms throughout.')

