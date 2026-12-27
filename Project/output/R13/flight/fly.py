"""R13 height/contact model: same integrator as R11, new body table per CG and new wing."""
from pathlib import Path
import sys,csv
sys.dont_write_bytecode=True
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here),str(here/'../../R11/flight')]
import r11 as f
import screen
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.optimize import brentq
from body import R12,R13,drag
from math import radians,cos,sin
A=53820.
c=78.
geometry={'R12':R12(),'R13':R13()}
def dry():
    p=here/'../dry.csv'
    if not p.exists():return (30.,45.,-5.)
    rows=list(csv.DictReader(p.open(encoding='utf-8-sig')))
    m,x,z=np.sum([[float(r['g'])*j for j in (1,float(r['x']),float(r['z']))] for r in rows],axis=0)
    return m,x/m,z/m
def state(b=0,r=0,D=None):
    m,x,z=dry() if D is None else D
    return m+b+r,(m*x-91*b+45*r)/(m+b+r),(m*z-17*b-16*r)/(m+b+r)
def write(file,rows):
    with (here/file).open('w',newline='') as o:
        w=csv.DictWriter(o,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def setup(wing='T10',body='R13',mode='band'):
    global G,polars,config
    config=dict(wing=wing,body=body,mode=mode)
    G=geometry[body]
    folder=here/('../../R12/B' if wing=='B' else '../aero')
    t=G['stations']
    f.support=screen.support=np.vstack((t[:,[0,2]],[[-45,-32 if body=='R13' else -34],[420,2],[417.5,77],[387.5,77],[9,24],[0,3]]))
    f.S=screen.S=.05382
    polars={}
    for v,case in [(1.8,'v1.8'),(2,'v2'),(3,'v3'),(3.75,'model'),(4.5,'v4.5')]:
        path=folder/(case+'.polar')
        p=np.loadtxt(path,skiprows=3)
        assert np.allclose(p[:,2],[2,3.5,5,6.5] if wing=='B' else [2,3,4,5,6,7])
        polars[v]=CubicSpline(p[:,2],p[:,[6,9,22,30,32]])
    f.CO={v:v for v in polars}
    screen.CO={v:np.array([[v]]) for v in polars}
def values(v,a):
    l,d,m,fx,fz=polars[v](a)
    extra=drag(G,v,a,config['mode']) if config['mode']!='old' else {'F':598.4,'M':0}
    dc=extra['F']/A
    if config['mode']!='old':
        fx+=dc*cos(radians(a));fz+=dc*sin(radians(a));m+=extra['M']/(c*A)
    return l,d+dc,m,fx,fz,extra
def moment(v,a,x,z):
    l,d,m,fx,fz,_=values(v,a)
    return m*c+x*fz-z*fx
def nose(a,r=0,D=None):
    m,x,z=state(0,r,D)
    return -m*moment(3.75,a,x,z)/moment(3.75,a,-91,-17)
def trim(x,z,v):
    a=brentq(lambda i:moment(v,i,x,z),1.5,7.6)
    return [a,*values(v,a)[:2]]
def run(p,V=4,h=1.05,method='Aviary',save=None):
    m,x,z=p
    f.trim=trim
    savefile=(here/save) if save else None
    y=f.run(m,x,z,0,V,h,method,savefile)
    if savefile:
        savefile.write_text(savefile.read_text().replace('Wwing_J,Wextra_J','Wtotal_J,unused'))
    y['Wtotal_J']=y.pop('Wwing_J')
    del y['Wextra_J'],y['dc']
    angles=np.array([trim(x,z,v)[0] for v in polars])
    a=y['alpha_deg'];l,d,cm,fx,fz,obj=values(3.75,a)
    sm=-(moment(3.75,a+.01,x,z)-moment(3.75,a-.01,x,z))/(c*(polars[3.75](a+.01)[0]-polars[3.75](a-.01)[0]))
    y.update(config,CL375=l,CD375=d,F375=obj['F'],LD375=l/d,SM=sm,amin=angles.min(),amax=angles.max(),angle_extrap=int(angles.min()<2 or angles.max()>polars[3.75].x.max()))
    return y
def vector(m,x,z,V=4,h=1.05):
    # Interpolate the zero-moment curve, evaluated once for each alpha and speed.
    def t(X,Z,v):
        v=float(v.item())
        ang=np.arange(1.8,7.41,.025)
        l,d,m,fx,fz=np.array([values(v,i)[:5] for i in ang]).T
        A=np.asarray([np.interp(xx,(zz*fx-c*m)/fz,ang) for xx,zz in zip(X,Z)])
        return A,np.interp(A,ang,l),np.interp(A,ang,d)
    screen.trim=t
    return screen.screening(m,x,z,0,V,h)
if __name__=='__main__':
    setup('B','R12','old')
    print('R12 archive',run((31.919332,32.683974,-6.44978)))
    setup('B','R12');print('R12 recalculated',run((31.919332,32.683974,-6.44978)))
    print('dry',dry())
    setup()
    print('new',run(state(nose(4))))
