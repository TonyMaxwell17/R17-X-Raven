"""Compare VSPAERO's most highly loaded section to a sampled viscous envelope, not a lift limiter."""
import csv,subprocess,shutil
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[3]/'tmp/avenv/Lib/site-packages'))
from scipy.interpolate import CubicSpline
import numpy as np
root=Path(__file__).resolve().parent
exe=root.parents[2]/'XFOIL6.99/xfoil.exe'
out=[]
def polar(path,label,re,n):
    d=root/'slow'/f'{label}_{re}_{n}';d.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(path/'aero/main.dat',d/'foil.dat')
    cmd=f'PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC {re}\nVPAR\nN {n}\n\nITER 180\nPACC\npolar.txt\n\nASEQ 0 11 .5\nPACC\n\nQUIT\n'
    (d/'run.in').write_text(cmd)
    if not (d/'polar.txt').is_file():
        with (d/'run.log').open('w') as f:
            subprocess.run([str(exe)],cwd=d,input=cmd,text=True,creationflags=0x08000000,stdout=f,stderr=subprocess.STDOUT,timeout=45)
    a=np.loadtxt(d/'polar.txt',skiprows=12,ndmin=2)
    return [len(a),max(a[:,1])]
for ver,foil in [('R13','T10'),('R14','T15')]:
    p=root.parent/ver
    data=list(csv.DictReader(open(p/'flight/cases.csv')))
    def loads(key,ang):
        blocks=(p/('aero/'+key+'.lod')).read_text().split('AoA_')[1:]
        xs=[float(q.split()[0]) for q in blocks]
        strips=np.array([[r.split()[:13] for r in q.splitlines() if len(r)>450 and r.split()[:2]==['15','1']]for q in blocks],float)
        return CubicSpline(xs,strips)(ang)
    for v in ([ver,ver+'S',ver+'_trial'] if ver=='R14' else [ver,ver+'S']):
        r=next(x for x in data if x['variant']==v and float(x['V'])==4)
        for label in ('ref','slow'):
            u=float(r['vmin']) if label=='slow' else 3.75
            a=float(r['alpha_deg'])
            if label=='ref':arr=loads('model',a)
            else:arr=(3-u)*loads('v2',a)+(u-2)*loads('v3',a)
            y,c,cl=arr[np.argmax(arr[:,11]),[4,8,11]]
            re=round(1.2*u*c/1.81e-5/250)*250
            out.append([v,label,u,a,abs(y)*1000,c*1000,cl,re,*polar(p,foil,re,9),*polar(p,foil,re,5)])
            print(v,label,np.round(out[-1][4:],4),flush=True)
with open(root/'stripcheck.csv','w',newline='') as f:
    csv.writer(f).writerows([['variant','stage','V','alpha375_proxy','absY_mm','chord_mm','local_cl','Re_rounded','points9','peak9','points5','peak5'],*out])

