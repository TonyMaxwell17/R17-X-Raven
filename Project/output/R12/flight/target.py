"""R11 analytical counterfactuals. Use -B to keep the source tree read only."""
import sys, csv, math
sys.dont_write_bytecode=True
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here/'../../R11/flight'))
import r11 as f
import numpy as np
from scipy.optimize import brentq
bom=list(csv.DictReader((here/'../../R11/BOM.csv').open(encoding='utf-8-sig')))
bom=[r for r in bom if r['id']!='Ballast']
D=.008*.0748/.0621
M,X,Z=np.sum([[float(r['g'])*i for i in (1,float(r['x']),float(r['z']))] for r in bom],axis=0)
def pair(m,a):
    _,_,cm,fx,fz=f.poly(a,f.CO[3.75])
    xb,zb=-93,-18.5
    xr,zr=46.5,-17.5
    mom=lambda x,z:90*cm+x*fz-z*fx
    b=-(M*mom(X/M,Z/M)+(m-M)*mom(xr,zr))/(mom(xb,zb)-mom(xr,zr))
    r=m-M-b
    return (b,r)
def state(b,r):
    m=M+b+r
    return m,(X-93*b+46.5*r)/m,(Z-18.5*b-17.5*r)/m
def calc(b,r,k=1,v=4,d=D,mode='Aviary'):
    t=state(b,r)
    y=f.run(*t,d,v,method=mode,scale=k)
    a,l,c=f.trim(t[1],t[2],f.CO[3.75])
    return dict(front_g=b,rear_g=r,CD_375=c*k+d,LD_375=l/(k*c+d),**y)
def save(name,rows):
    with (here/name).open('w',newline='') as o:
        writer=csv.DictWriter(o,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
def pretty(y):
    return ' '.join('%.3f'%y[n] for n in ['front_g','rear_g','m_g','x_mm','alpha_deg','drag_scale','dc','contact_m','last_min_clearance_m','vmin','vmax','LD_375'])
if __name__=='__main__':
 candidates=[(3.5,0),(3.8,0),pair(36,4.8),pair(37,5.55),pair(38,5.2),pair(40,5.65),pair(42,6.05)]
 tab=[]
 for b,r in candidates:
    series=[calc(b,r,k,4,d) for k,d in [(1,D),(1,0),(.9,D),(.8,D),(.75,D),(.7,D),(.65,D),(.60,D)]]
    print(' '.join(f'{x:.3f}' for x in [b,r,*state(b,r),series[0]['alpha_deg'],*[t['contact_m'] for t in series]]))
    tab+=series
 save('routes.csv',tab)

