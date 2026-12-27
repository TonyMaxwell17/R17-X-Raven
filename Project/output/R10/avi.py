from solve import *
import solve
from aviary.mission.two_dof.ode.flight_path_eom import FlightPathEOM,Dynamic,Aircraft
from scipy.interpolate import interp1d
M,V=Dynamic.Mission,Dynamic.Vehicle
av=FlightPathEOM(num_nodes=1)
load(base)
def fly(s,d=.008,u=4,h=1.05,extra=0,save=False,rows=B,avi=True):
 A,_,_,_,mass,x,z,*_=run(4.9,side=s,rows=rows)
 m=mass*.001
 p=(pts-[x,z])/1000
 def trim(f):
  a=brentq(lambda i:np.polyval(f,i)@[0,0,1,-z/110,x/110],1,7)
  return [a,*np.polyval(f,a)[:2]]
 table=np.array([trim(f) for f in solve.fits])
 def aero(v):return [np.interp(v,solve.vs,a) for a in table.T]
 def rate(t,y):
  _,_,v,b=y
  a,l,r=aero(v);q=.6*.0748*v*v;L=q*l;D=q*(r*(1+extra)+d)
  if not avi:return v*cos(b),v*sin(b),-D/m-9.80665*sin(b),(L/m-9.80665*cos(b))/v
  o={}
  av.compute({V.MASS:m/.45359237,V.Propulsion.THRUST_TOTAL:0,V.LIFT:L/4.44822161526,V.DRAG:D/4.44822161526,M.VELOCITY:v/.3048,M.FLIGHT_PATH_ANGLE:b,Aircraft.Wing.INCIDENCE:2,V.ANGLE_OF_ATTACK:a+2},o)
  return o[M.DISTANCE_RATE]*.3048,o[M.ALTITUDE_RATE]*.3048,o[M.VELOCITY_RATE]*.3048,o[M.FLIGHT_PATH_ANGLE_RATE]
 def point(y):
  a=y[3]+radians(aero(y[2])[0]);dz=p@[-sin(a),cos(a)]
  return y[1]+min(dz),y[0]+p[np.argmin(dz)]@[-cos(a),-sin(a)]
 def event(t,y):return point(y)[0]
 event.terminal=True
 sol=solve_ivp(rate,[0,8],[0,h,u,radians(17.4)],events=event,max_step=.01,rtol=1e-8,atol=1e-10)
 heights=np.array([point(y)[0] for y in sol.y.T])
 lows=np.where(np.diff(np.sign(np.diff(heights)))>0)[0]+1
 if save:np.savetxt('path'+str(s)+'.csv',np.c_[sol.t,sol.y.T,heights],delimiter=',',header='t,x,h,v,gamma,clearance')
 return np.round([s,mass,x,z,A,u,h,d,extra,point(sol.y[:,-1])[1],min(sol.y[2]),min(heights[lows],default=-1),sol.t[-1]],5)
if __name__=='__main__':
 results=[]
 for s in [6.48916,5.2,4.8,4.7,4.6,4.55]:
  for kw in [dict(save=True),dict(u=3.8),dict(u=4.2),dict(h=1),dict(d=.012),dict(extra=.1),dict(extra=.2)]:
   results.append(fly(s,**kw))
  print(results[-7], [r[9] for r in results[-7:]])
 np.savetxt('cases.csv',results,delimiter=',',header='side,mass,x,z,alpha,u,h,dCD,dragIncrement,contact,minV,localMinClearance,time',fmt='%.5f')
