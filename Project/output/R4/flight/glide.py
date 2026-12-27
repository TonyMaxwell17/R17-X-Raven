from pathlib import Path
import os,sys,csv
os.chdir(Path(__file__).resolve().parent)
sys.path[:0]=[str(Path('../../../../tmp/avenv/Lib/site-packages').resolve()),'../aero']
from fit import coeff
from math import sin,cos,radians,degrees
import numpy as np, aviary
from aviary.mission.two_dof.ode.flight_path_eom import FlightPathEOM,Dynamic,Aircraft
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
from scipy.spatial import ConvexHull
M,V=Dynamic.Mission,Dynamic.Vehicle
av=FlightPathEOM(num_nodes=1)
a=np.array([r[4:] for r in list(csv.reader(open('../BOM.csv',encoding='utf-8-sig')))[1:]],float)
m=a[:,0].sum()/1000
x,y,z=np.average(a[:,1:],axis=0,weights=a[:,0])
p=np.vstack([np.loadtxt('xz.csv',delimiter=','),[-57.2,-32]])
p=(p[ConvexHull(p).vertices]-[x,z])/1000
g=9.80665
print(aviary.__version__,m,x,y,z)
def trim(v):
    v=min(4,max(3,v))
    alpha=brentq(lambda i:coeff(i,x,z,v)[2],2,5)
    return alpha,*coeff(alpha,x,z,v)[:2]
def run(dc,use_av):
    def rates(t,s):
        _,_,v,b,_,_=s
        alpha,cl,cd=trim(v)
        q=.5*1.2*.0748*v*v
        L,D=q*cl,q*(cd+dc)
        if use_av:
            o={}
            av.compute({V.MASS:m/.45359237,V.Propulsion.THRUST_TOTAL:0,V.LIFT:L/4.44822161526,V.DRAG:D/4.44822161526,M.VELOCITY:v/.3048,M.FLIGHT_PATH_ANGLE:b,Aircraft.Wing.INCIDENCE:2,V.ANGLE_OF_ATTACK:alpha+2},o)
            r=[o[M.DISTANCE_RATE]*.3048,o[M.ALTITUDE_RATE]*.3048,o[M.VELOCITY_RATE]*.3048,o[M.FLIGHT_PATH_ANGLE_RATE]]
        else:r=[v*cos(b),v*sin(b),-D/m-g*sin(b),(L/m-g*cos(b))/v]
        return [*r,q*v*cd,q*v*dc]
    def contact(t,s):
        theta=s[3]+radians(trim(s[2])[0])
        return s[1]+min(p@[-sin(theta),cos(theta)])
    contact.terminal=True
    sol=solve_ivp(rates,(0,10),[0,1.05,4,radians(17.4),0,0],events=contact,max_step=.01,rtol=1e-9,atol=1e-11)
    assert sol.status==1
    d,h,v,b,wa,wb=sol.y[:,-1]
    E0=m*(8+g*1.05); Ef=m*(v*v/2+g*h)
    if use_av and dc==.008:
        np.savetxt('trajectory.csv',np.column_stack((sol.t,sol.y.T)),delimiter=',',header='t_s,xCG_m,hCG_m,V_mps,gamma_rad,Wsurface_J,Wextra_J',comments='')
    theta=b+radians(trim(v)[0]); pt=p[np.argmin(p@[-sin(theta),cos(theta)])]; dx=pt@[-cos(theta),-sin(theta)]; return [dc,'Aviary' if use_av else 'SI',d,sol.t[-1],h,v,min(sol.y[2]),max(sol.y[2]),max(sol.y[1]),degrees(b),wa,wb,E0,Ef,E0-Ef-wa-wb,d+dx]
print(trim(3),trim(4))
with open('result.csv','w',newline='') as f:
    w=csv.writer(f)
    w.writerow('dCD method xCG_m t_s hCG_m Vf Vmin Vmax hmax gammaF_deg Wsurface_J Wextra_J E0_J Ef_J residual_J contact_x_m'.split())
    for dc in [.008,0,.016]:
        for mode in [True,False]:
            r=run(dc,mode);w.writerow(r);print(*[round(float(i),7) if type(i)!=str else i for i in r])
