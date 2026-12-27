from pathlib import Path
import os,numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq
root=next((Path(os.environ['BAY'])/'flight').glob('run_*'))
B=np.load(root/'A_fine.npz')['B']+[.04625,0,.00203872]
g=9.80665
def fly(n,S,m,al,cl,cd,ga=19,d=1,rho=1.225,h=1.02):
 def f(t,y):
  x,z,v,a=y;k=.5*rho*S*v*v/m
  return v*np.cos(a),v*np.sin(a),-k*cd*d-g*np.sin(a),(k*cl-g*np.cos(a))/v
 sol=solve_ivp(f,[0,3.8],[0,h,4,np.deg2rad(ga)],rtol=1e-10,atol=1e-11,dense_output=True,max_step=.005)
 def pos(t):
  x,z,v,a=sol.sol(t);th=a+np.deg2rad(al);c=np.cos(th);s=np.sin(th)
  if n=='C':b=np.array([.228,0,0])
  else:b=B[np.argmax(-s*B[:,0]+c*B[:,2])]
  return x,z,v,np.rad2deg(th),x+c*b[0]+s*b[2],z+s*b[0]-c*b[2]
 def touch(fn):return brentq(fn,0,3.8)
 t=touch(lambda t:pos(t)[5])
 print(n,al,ga,d,'cg @3cm,0',*[round(pos(touch(lambda t:pos(t)[1]-z))[0],4) for z in [.03,0]],'tip',round(t,5),np.round(pos(t),5),'minv',sol.y[2,sol.t<t].min())
 if n=='C' and ga==19 and d==1:print('2.75',pos(2.75))
for ga,d in [(19,1),(0,1),(19,1.2),(17.4,1)]:
 fly('C',.091073,.05013,4.139,.56244,.05295,ga,d)
 for a in ([4,4.139,5,6] if (ga,d)==(19,1) else [4]):
  fly('R',.114525,.041816178,a,.42227139417+(a-4)*(.5465399907433334-.42227139417)/2,.07487718016932+(a-4)*(.09959188219944-.07454188219944)/2,ga,d)
