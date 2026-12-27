from pathlib import Path
import os,sys,csv
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path('../../../tmp/avenv/Lib/site-packages').resolve()))
from scipy.integrate import solve_ivp
from scipy.spatial import ConvexHull
from scipy.optimize import brentq
from math import *
import numpy as np
B=list(csv.reader(open('../R4/BOM.csv',encoding='utf-8-sig')))[1:]
pts=np.vstack([np.loadtxt('../R4/flight/xz.csv',delimiter=','),[-57.2,-32]])
pts=pts[ConvexHull(pts).vertices]
def load(names):
 global fits,vs
 vs=list(names)
 fits=[]
 for n in names.values():
  r=np.loadtxt(n+'.polar',skiprows=3,ndmin=2)
  fits.append(np.polyfit(r[:,2],r[:,[6,9,22,30,32]],2))
def run(A,dc=.008,V=4,h=1.05,c=110,b=680,rows=B,scale=1,side=None):
 data=np.array([r[4:] for r in rows if r[1]!='M3'],float)
 M,X,Y,Z=np.sum(data[:,0,None]*np.column_stack((np.ones(len(data)),data[:,1:])),axis=0)
 def moment(f,x,z):
  return f[2]*c+x*f[4]-z*f[3]
 ref=fits[vs.index(3.75)]
 f=np.polyval(ref,A)
 if side is None:side=-moment(f,X/M,Z/M)*M/moment(f,-79,-15)
 x,z=(X-side*79)/(M+side),(Z-side*15)/(M+side)
 m=(M+side)/1000
 p=(pts-[x,z])/1000
 states=[]
 for fit in fits:
  t=brentq(lambda a:moment(np.polyval(fit,a),x,z),1,7)
  cl,cd=np.polyval(fit,t)[:2]
  states.append([t,cl,cd])
 def interp(v):
  j=next((k for k,r in enumerate(vs) if r>=v),len(vs)-1)
  if j==0:return states[0]
  w=min(1,(v-vs[j-1])/(vs[j]-vs[j-1]))
  return [a+w*(b-a) for a,b in zip(states[j-1],states[j])]
 def rates(t,s):
  _,_,v,g=s
  a,l,d=interp(v);q=.6*v*v/m
  return v*cos(g),v*sin(g),-q*(d*scale*c*b/1e6+dc*.0748)-9.80665*sin(g),(q*l*c*b/1e6-9.80665*cos(g))/v
 def point(s):
  a=radians(interp(s[2])[0])+s[3]
  dz=p@[-sin(a),cos(a)]
  return min(dz),p[np.argmin(dz)]@[-cos(a),-sin(a)]
 def touch(t,s):return s[1]+point(s)[0]
 touch.terminal=True
 sol=solve_ivp(rates,[0,8],[0,h,V,radians(17.4)],events=touch,max_step=.015,rtol=1e-8,atol=1e-10)
 assert sol.status==1
 pos=sol.y[:,-1]
 return np.round([states[vs.index(3.75)][0],dc,V,side,1000*m,x,z,pos[0]+point(pos)[1],min(sol.y[2]),max(sol.y[2]),max(sol.y[1]),min(t[0] for t in states),max(t[0] for t in states)],5)
base={2:'v2',3:'../R4/aero/v3',3.75:'../R4/aero/model',4:'../R4/aero/v4',4.6:'v4.6'}
head='angle,extra,V,side_g,total_g,X,Z,range,vmin,vmax,hmax,amin,amax'
if __name__=='__main__':
 load(base)
 out=[run(a,d) for a in np.arange(2.1,5.01,.1) for d in [.008,.004,.012]]
 np.savetxt('trim.csv',out,delimiter=',',header=head,comments='',fmt='%.5f')
 for r in out[::9]:print(r[:10])
 for d in [.004,.008,.012]:print(max((r for r in out if r[1]==d),key=lambda r:r[7]))
