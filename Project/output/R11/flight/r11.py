"""R11. Positive X aft and Z up in mm; times s; velocities m/s; distances m."""
from pathlib import Path
import sys,csv
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[3]/'tmp/avenv/Lib/site-packages'))
from math import sin,cos,radians,degrees,hypot
import numpy as np
from scipy.integrate import solve_ivp
from aviary.mission.two_dof.ode.flight_path_eom import FlightPathEOM,Dynamic,Aircraft
import aviary
av=FlightPathEOM(num_nodes=1)
M=Dynamic.Mission
VH=Dynamic.Vehicle
g=9.80665
S=.0621
# candidate body lower and upper support vertices and launcher hook, x,z mm
support=np.array([[-157,-18.4],[-156,-20.7],[-153,-23.4],[-148,-25.4],[-141,-26.9],[-133,-27.5],[-45,-34],[65,-27.5],[425,-11],[425,0],[421,82],[389,82],[11,24],[0,3]])
def load():
    co={}
    for v,n in [(2,'v2'),(3,'v3'),(3.75,'model'),(4.5,'v4.5')]:
        path=HERE/'../aero'/(n+'.polar')
        if not path.exists(): raise FileNotFoundError(path)
        if path.exists():
            p=np.loadtxt(path,skiprows=3,ndmin=2)
            assert np.allclose(p[:,2],[2,3.5,5,6.5])
            co[v]=np.polyfit(p[:,2],p[:,[6,9,22,30,32]],3)
    return co
CO=load()
def poly(a,f):return ((f[0]*a+f[1])*a+f[2])*a+f[3]
def trim(x,z,f):
    k=(f[:,2]+x*f[:,4]/90-z*f[:,3]/90)
    a=4.
    for _ in range(5):
        a-=poly(a,k)/((3*k[0]*a+2*k[1])*a+k[2])
    return [a,*poly(a,f)[:2]]
def design(a,dry=20.5,xd=65,zd=-4,xb=-112,zb=-17):
    cl,cd,cm,fx,fz=poly(a,CO[3.75])
    def moment(x,z):return cm*90+x*fz-z*fx
    b=-dry*moment(xd,zd)/moment(xb,zb)
    return dry+b,(dry*xd+b*xb)/(dry+b),(dry*zd+b*zb)/(dry+b)
def run(m_g,x_mm,z_mm,dc=.006,V=4,h=1.05,method='Aviary',save=None,scale=1.0):
    p=(support-[x_mm,z_mm])/1000
    m=m_g*.001
    vs=list(CO)
    T=np.array([trim(x_mm,z_mm,f) for f in CO.values()])
    assert method in ('SI','Aviary')
    def aero(v):
        j=next((k for k,r in enumerate(vs) if r>=v),len(vs)-1)
        if j==0:return T[0]
        w=min(1,(v-vs[j-1])/(vs[j]-vs[j-1]))
        return T[j-1]+w*(T[j]-T[j-1])
    def rates(t,y):
        _,_,u,b,_,_=y
        a,l,d=aero(u)
        q=.6*S*u*u;L=q*l;D=q*(scale*d+dc)
        if method=='Aviary':
            o={}
            av.compute({VH.MASS:m/.45359237,VH.Propulsion.THRUST_TOTAL:0,VH.LIFT:L/4.44822161526,VH.DRAG:D/4.44822161526,M.VELOCITY:u/.3048,M.FLIGHT_PATH_ANGLE:b,Aircraft.Wing.INCIDENCE:3,VH.ANGLE_OF_ATTACK:a+3},o)
            r=[o[M.DISTANCE_RATE]*.3048,o[M.ALTITUDE_RATE]*.3048,o[M.VELOCITY_RATE]*.3048,o[M.FLIGHT_PATH_ANGLE_RATE]]
        else:r=[u*cos(b),u*sin(b),-D/m-g*sin(b),(L/m-g*cos(b))/u]
        return [*r,q*scale*d*u,q*dc*u]
    def point(y):
        a=y[3]+radians(aero(y[2])[0]);dz=p@[-sin(a),cos(a)]
        i=np.argmin(dz)
        return y[1]+dz[i],y[0]+p[i]@[-cos(a),-sin(a)]
    def event(t,y):return point(y)[0]
    event.terminal=True
    sol=solve_ivp(rates,[0,9],[0,h,V,radians(17.4),0,0],events=event,max_step=.01,rtol=1e-8,atol=1e-10)
    if sol.status!=1:raise RuntimeError(sol.message)
    heights=np.array([point(y)[0] for y in sol.y.T])
    lows=np.where(np.diff(np.sign(np.diff(heights)))>0)[0]+1
    if save:
        np.savetxt(HERE/save,np.c_[sol.t,sol.y.T,heights],delimiter=',',header='t_s,xCG_m,hCG_m,v_mps,gamma_rad,Wwing_J,Wextra_J,clearance_m',comments='')
    x,ht,u,ga,w1,w2=sol.y[:,-1]
    E0=m*(V**2/2+g*h);Ef=m*(u**2/2+g*ht)
    frac=np.sum(np.diff(sol.t)*((sol.y[2,1:]<vs[0])|(sol.y[2,1:]>vs[-1])))/sol.t[-1]
    return dict(method=method,m_g=m_g,x_mm=x_mm,z_mm=z_mm,dc=dc,V=V,h=h,drag_scale=scale,alpha_deg=T[vs.index(3.75),0],contact_m=point(sol.y[:,-1])[1],xCG_m=x,time_s=sol.t[-1],hmax_m=max(sol.y[1]),vmin=min(sol.y[2]),vmax=max(sol.y[2]),outside_speed_frac=frac,angle_extrap=int(T[:,0].min()<2 or T[:,0].max()>6.5),last_min_clearance_m=heights[lows[-1]] if len(lows) else np.nan,finalV=u,gammaF_deg=degrees(ga),E0_J=E0,Ef_J=Ef,Wwing_J=w1,Wextra_J=w2,residual_J=E0-Ef-w1-w2)
def write(file,recs):
    with (HERE/file).open('w',newline='') as f:
        w=csv.DictWriter(f,list(recs[0]));w.writeheader();w.writerows(recs)
if __name__=='__main__':
    print('Aviary',aviary.__version__,'speed grid',list(CO))
    print(run(*design(3.5)))

