import os,sys
from pathlib import Path
here=Path(__file__).resolve().parent
bay=Path(os.environ['BAY'])
arc=next((bay/'flight').glob('run_*'))
code=(bay/'flight/replay_bay.py').read_text(encoding='utf-8').split("simulate('F5',F5params)")[0]
code=code.replace("D.parents[2]","bay/'inputs'").replace("Path.home()/'Documents'/'Codex'/'2026-12-27'/'ppt-pdr'","P/'reference'").replace("assert len(F5check)==349 and prior==F5check","assert len(prior)==349 and F5check and all(prior[k]==v for k,v in F5check.items())")
exec(compile(code,str(here/'baycompare.py'),'exec'))
import math
from scipy.optimize import brentq
archive=np.load(arc/'A_t0_d0.npz')
a_inputs,_=params(True,0.,0.)
assert np.max(np.abs(archive['Q']-a_inputs[0][hold]))<1e-12
print('input array verified')
def launch(p,z,br,geom,B,args):
 return c3.launch_gen(p,z,br,*geom,25.,True,0.0005,8.,B,*args)
def flight(p,z,B,args,y0=None):
 return c3.flight_gen(p,z,B,0.0005,np.zeros(12) if y0 is None else y0,y0 is not None,*args)
i=45
q_i=archive['Q'][i];z_i=archive['Z'][i]
yy,ll,_=launch(q_i,z_i,archive['BRAKES'][i],archive['geom'],archive['B'],rargs)
print("checks fine",flight(q_i,z_i,archive['B'],rargs,yy)-np.load(arc/'A_fine.npz')['fl'][i])
from scipy.integrate import solve_ivp
from scipy.optimize import minimize_scalar
def model(nm,para):
 qarr,zarr,B,geom,args=para
 raven=(nm=='A')
 q0,z0=build_case('R17_V4_FINAL' if raven else 'F5',46.25 if raven else 38.,2.0 if raven else .55,mc=False)[:2]
 p=np.r_[q0[0],qarr[0,52:]];z=z0[0].copy()
 if raven:
  mass_fit,_,cg,In=revise(True,0.)
  p[[0,1,2,3]]=[mass_fit,46.25,cg[2],In[1,1]];p[42]=qarr[0,42]
  z[:3]=In[0,0],In[2,2],In[0,2]
 p[11]=4.;p[12]=17.4;p[13]=1.05;p[15]=-p[53]/RAD;p[16]=0.
 print(nm,"normal",p,z,'median Z7',np.median(zarr[hold,7]))
 z[7]=0.
 def coeff(al,v=4.,q=0.):return aero_gen(p,v,al,q,*args,True)
 print("coeffs",[(i,tuple(round(a,6) for a in coeff(i))) for i in [-8.,-4.,0.,2.,3.,4.,5.,6.,8.,10.,12.]])
 roots=[]
 for u1 in range(-8,12):
  f=lambda a:coeff(a)[2]
  if f(u1)*f(u1+1)<0:
   at=brentq(f,u1,u1+1)
   roots.append((at,coeff(at)))
 print('pitch roots',roots)
 def reach(y):
  th=y[2]
  H=-np.sin(th)*(B[:,0]+.001*p[1])+np.cos(th)*(B[:,2]+.001*p[2])
  xh=np.cos(th)*(B[:,0]+.001*p[1])+np.sin(th)*(B[:,2]+.001*p[2])
  return H.max(),xh[H.argmax()]
 def point(al,vel=4.,gamma=17.4,hh=1.05,typ='fixed'):
  CL,CD,cm,margin=coeff(al,vel);s=p[39];mass=p[0]*.001;g=9.80665
  def fun(t,state):
   x,h,v,ga=state
   cl,cd=(CL,CD) if typ=='fixed' else coeff(al,v)[:2]
   L=.6*v*v*s*cl; D=.6*v*v*s*cd
   return v*np.cos(ga),v*np.sin(ga),-D/mass-g*np.sin(ga),(L/mass-g*np.cos(ga))/v
  def land(t,state):
   return state[1]-reach([state[0],state[1],state[3]+al*RAD])[0]
  land.terminal=True;land.direction=-1
  sol=solve_ivp(fun,[0,6],[0,hh,vel,gamma*RAD],events=land,rtol=1e-10,atol=1.e-12,max_step=.01)
  x,h,v,ga=sol.y[:,-1];off=reach([x,h,ga+al*RAD])[1]
  return np.array([al,CL/CD,cm,x+off,x,h,v,ga/RAD+al,sol.t[-1],sol.y[2].min(),sol.y[2].max()])
 for al in [2.,3.,4.,5.,6.,8.,10.]:
  print("POINT",nm,point(al).round(6))
 print("best ld",point(minimize_scalar(lambda a:-coeff(a)[0]/coeff(a)[1],bounds=(0,12),method='bounded').x))
 print("4 variable",point(4.,typ='var'))
 for al in [4.,p[15]]:
  p2=p.copy();p2[15]=al
  print("DYN FREE",nm,al,flight(p2,z,B,args))
 for vel in [3.6,4.,4.4]:
  p2=p.copy();p2[11]=vel
  launch_y,lc,pn=launch(p2,z,0.1,geom,B,args)
  print('DYN CONTACT',nm,vel,flight(p2,z,B,args,launch_y),'at360',launch_y,'contact',lc[0:2],pn[1,0,5])
 if raven: 
  print("q0derived",coeff(4.)[2]*.6*16*p[39]*p[40]/p[3])
  np.savez(OUT/'nominal.npz',p=p,z=z,B=B,geom=geom)
 return p,z,B,geom,args,point
caseA=model('A',a_inputs)
caseF=model('F5',F5params)
