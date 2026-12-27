import math as ma, numpy as np, csv, json, re, hashlib
from pathlib import Path
b=Path(__file__).resolve().parent
p=b.parents[1]
v=p/'AG03_V3'
def loadcsv(f):
 with open(f,encoding='utf-8-sig') as fp:return list(csv.DictReader(fp))
bom=loadcsv(v/'05_Mass_and_CG/BOM.csv')
def mrow(c):
 m=sum(float(t['Mass_g']) for t in c)
 return [m,sum(float(t['Mass_g'])*float(t['X_mm']) for t in c)/m]
dry,xc=mrow(bom)
parts=[mrow([t for t in bom if t["Group"][:2] in g]) for g in [['06'],['02'],['01','05'],['03'],['04']]]
tray=float(next(t for t in bom if t['Name'].endswith('_Tray'))['X_mm'])
assert abs(dry-21.36632690)<1e-6
raw=np.loadtxt(v/'10_Simulation/refined/model.polar',skiprows=3)
a,cl,cd,cm=raw[:,[2,6,9,22]].T
hist=(v/'10_Simulation/refined/model.history').read_text()
pairs=np.array([[float(t) for t in l.split()] for l in hist.splitlines() if re.match(r'^\s+(11|12)\s+0.0010000',l)])
assert np.allclose(pairs[1::2,[6,9,22]],raw[:,[6,9,22]])
print('max 11-12 absolute deltas CL CD Cm',np.abs(pairs[1::2,[6,9,22]]-pairs[::2,[6,9,22]]).max(axis=0))
slope=np.polyfit(cl[2:8],cm[2:8],1)[0]
np0=xc-110*slope
xt=np0-11
bal=dry*(xc-xt)/(xt-tray)
g=9.80665
m=(dry+bal)/1000
s=.0748
rho=1.199
v0=4
cl0=m*g/(.5*rho*v0**2*s)
cd0=np.interp(cl0,cl,cd)
cmt=np.interp(cl0,cl,cm)+(xt-xc)/110*cl0
print('parts',parts,'dry,x,SM,NP',dry,xc,-100*slope,np0)
print('xtrial tray,bal,m,cl0,cd0,alpha,cmt,LD,steadyR',xt,tray,bal,m,cl0,cd0,np.interp(cl0,cl,a),cmt,cl0/cd0,1.05*cl0/cd0)
# Constant CL, CD in still air. Height references a point mass, no pitch dynamics.
def range_case(extra,h=.001):
 def deriv(z):
  x,y,vv,t=z
  gq=.5*rho*vv**2*s/m
  return np.array([vv*ma.cos(t),vv*ma.sin(t),-gq*(cd0+extra)-g*ma.sin(t),(gq*cl0-g*ma.cos(t))/vv])
 z=np.array([0.,1.05,4.,ma.radians(17.4)])
 points=[z.copy()]
 for i in range(8000):
  q1=deriv(z);q2=deriv(z+h*q1/2);q3=deriv(z+h*q2/2);q4=deriv(z+h*q3)
  y=z+h*(q1+2*q2+2*q3+q4)/6
  if y[1]<=0:
   f=z[1]/(z[1]-y[1]);points.append(z+f*(y-z));break
  points.append(y);z=y
 ar=np.array(points)
 return ar
series=[]
for ex in [0,.01,.02]:
 data=range_case(ex)
 x=data[-1,0]
 assert abs(range_case(ex,.002)[-1,0]-x)<1e-3
 print('range case',ex, x,'peak height',max(data[:,1]),'min speed',min(data[:,2]),'terminal speed',data[-1,2])
 xx=np.r_[np.arange(0,x,.2),x]
 series.append({'x':xx.round(5).tolist(),'y':np.interp(xx,data[:,0],data[:,1]).round(5).tolist()})
w=m*g/2
for w1 in [3.2,4.0]:
 d=6.8
 I=w1*d**3/12
 print('Spar',w1,'mass',w1*d*680*.00016,'I',I,'M',w*170,'stress',w*170*d/2/I,'deflection',w*340**3/(8*3260*I))
foils=[]
for f in sorted((p/'Airfoil/Wing_compare_6').glob('*_29333/polar.txt')):
 arr=np.loadtxt(f,skiprows=12)
 def sample(k):
  for i,q in enumerate(arr[:-1]):
   r=arr[i+1]
   if q[1]<=k<=r[1] and r[0]-q[0]<.126:
    tmp=q+(r-q)*(k-q[1])/(r[1]-q[1]);return [k/tmp[2],tmp[0],tmp[2],tmp[4]]
 name=f.parent.name.split('_29333')[0]
 vals=[sample(k) for k in [.292,.36,.872]]
 print(name,'cl.292,.36,.872',vals)
 foils.append([name,*vals])
print('source equivalence')
for ff in [p/'Airfoil/AG03.dat',p.parent/'airfoils/ag35.dat',p.parent/'airfoils/clarky_117_orig.dat',p.parent/'airfoils/NACA2412.dat']:
 pair=p/'Airfoil/Wing_compare_6'/(ff.stem+'_29333')/'foil.dat'
 print(ff.name,ff.read_text()==pair.read_text(),pair.read_text()[:32])
(b/'physics.json').write_text(json.dumps(dict(aoa=a.tolist(),cl=cl.tolist(),cd=cd.tolist(),cm=cm.tolist(),ld=(cl/cd).tolist(),parts=parts,traj=series,airfoils=foils)),encoding='utf8')
