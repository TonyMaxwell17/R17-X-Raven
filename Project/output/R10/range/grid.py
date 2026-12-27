from pathlib import Path
import os,sys,csv
os.chdir(Path(__file__).resolve().parent)
sys.path[:0]=[str(Path('../../../../tmp/avenv/Lib/site-packages').resolve()),'../../R4/aero']
from fit import coeff
import numpy as np
from scipy.spatial import ConvexHull
from scipy.optimize import brentq
raw=np.vstack([np.loadtxt('../../R4/flight/xz.csv',delimiter=','),[-57.2,-32]])
raw=raw[ConvexHull(raw).vertices]
z=-6.201923932
mass,alpha=np.meshgrid(np.r_[26:40.1:.5,32.260408],np.arange(2.1,5,.1))
mass,alpha=mass.ravel(),alpha.ravel()
m=mass/1000
x=np.array([brentq(lambda t:coeff(i,t,z)[2],-10,45) for i in alpha])
px=(raw[:,0,None]-x)/1000
pz=(raw[:,1,None]-z)/1000
def ac(v):
 a=np.array([brentq(lambda t:coeff(t,q,z,v)[2],2,5) for q in x])
 return np.array([[t,*coeff(t,q,z,v)[:2]] for t,q in zip(a,x)]).T
low,mid,hi=map(ac,[3,3.75,4])
def trim(v):
 return mid+(hi-mid)*np.clip((v-3.75)*4,0,1)+(low-mid)*np.clip((3.75-v)/.75,0,1)
def run(dc):
 def f(s):
  _,_,v,b=s
  _,cl,cd=trim(v)
  q=.6*.0748*v*v/m
  return np.array([v*np.cos(b),v*np.sin(b),-q*(cd+dc)-9.80665*np.sin(b),(q*cl-9.80665*np.cos(b))/v])
 def clearance(s):
  theta=s[3]+np.deg2rad(trim(s[2])[0])
  return s[1]+np.min(-px*np.sin(theta)+pz*np.cos(theta),axis=0)
 s=np.broadcast_to(np.array([0,1.05,4,np.deg2rad(17.4)])[:,None],(4,len(x))).copy()
 d=np.full_like(x,np.nan);step=.01;prev=clearance(s)
 for j in range(600):
  k=f(s);l=f(s+k*step/2);n=f(s+l*step/2);p=f(s+n*step)
  t=s+step/6*(k+2*l+2*n+p);cur=clearance(t);i=(cur<=0)&np.isnan(d)
  if i.any():
   u=s[:,i]+(t[:,i]-s[:,i])*prev[i]/(prev[i]-cur[i])
   a=np.deg2rad(trim(np.where(i,t[2],4))[0,i])+u[3]
   q=np.argmin(-px[:,i]*np.sin(a)+pz*np.cos(a),axis=0)
   d[i]=u[0]-px[q,np.nonzero(i)[0]]*np.cos(a)-pz[q,0]*np.sin(a)
  s=t;prev=cur
  if np.isfinite(d).all():return d
 raise ValueError()
r=[run(dc) for dc in [.008,.004,0,-.004,-.008]]
with open('grid.csv','w',newline='') as fh:
 w=csv.writer(fh);w.writerow(['g','a','X','008','004','000','-004','-008']);w.writerows(zip(mass,alpha,x,*r))
for i,d in enumerate(r):
 for flag in [np.ones(len(x),bool),mass==32.260408,np.isclose(alpha,3.5)&(mass==32.260408)]:
  k=np.argmax(np.where(flag,d,-1))
  print(i,*np.round([mass[k],alpha[k],x[k],d[k]],5))

