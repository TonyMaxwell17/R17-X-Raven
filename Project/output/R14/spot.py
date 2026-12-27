from pathlib import Path
import shutil,subprocess, numpy as np, csv
here=Path(__file__).resolve().parent
exe=here.parents[2]/'XFOIL6.99/xfoil.exe'
out=[]
for foil in ['T15']:
 for Re in [21500,13500]:
  for n in [9,5]:
    d=here/'slow'/f'{foil}_{Re}_{n}';d.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(here/'aero/main.dat',d/'foil.dat')
    cmd='PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC '+str(Re)+'\nVPAR\nN '+str(n)+'\n\nITER 180\nPACC\npolar.txt\n\nASEQ 0 11 .5\nPACC\n\nQUIT\n'
    (d/'run.in').write_text(cmd)
    if not (d/'polar.txt').exists():
        with (d/'run.log').open('w') as f:
            subprocess.run([str(exe)],cwd=d,input=cmd,text=True,creationflags=0x08000000,stdout=f,stderr=subprocess.STDOUT,timeout=45)
    a=np.loadtxt(d/'polar.txt',skiprows=12,ndmin=2)
    out.append([foil,Re,n,len(a),*a[np.argmax(a[:,1]),:3]])
    print(out[-1])
with (here/'slow/summary.csv').open('w',newline='') as f:
    csv.writer(f).writerows([['foil','Re','Ncrit','points','alpha_peak_sample','cl_peak_sample','cd_at_peak_sample'],*out])

