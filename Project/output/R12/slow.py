from pathlib import Path
import shutil,subprocess, numpy as np, csv
here=Path(__file__).resolve().parent
exe=here.parents[2]/'XFOIL6.99/xfoil.exe'
out=[]
for foil in ['AG03','A40m']:
 for n in [9,5]:
    d=here/'slow'/f'{foil}_{n}';d.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(here/'aero2d'/(foil+'.dat'),d/'foil.dat')
    cmd='PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC 10400\nVPAR\nN '+str(n)+'\n\nITER 180\nPACC\npolar.txt\n\nASEQ 0 10 .5\nPACC\n\nQUIT\n'
    (d/'run.in').write_text(cmd)
    if not (d/'polar.txt').exists():
        with (d/'run.log').open('w') as f:
            subprocess.run([str(exe)],cwd=d,input=cmd,text=True,creationflags=0x08000000,stdout=f,stderr=subprocess.STDOUT,timeout=45)
    a=np.loadtxt(d/'polar.txt',skiprows=12,ndmin=2)
    out.append([foil,n,len(a),*a[np.argmax(a[:,1]),:3]])
    print(out[-1])
with (here/'slow/summary.csv').open('w',newline='') as f:
    csv.writer(f).writerows([['foil','Ncrit','points','alpha_peak_sample','cl_peak_sample','cd_at_peak_sample'],*out])

