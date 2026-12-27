"""C only, 2 mm bent MPP. Imported assess remains unchanged. Outputs g, mm."""
from pathlib import Path
import sys,math,csv
import numpy as np
here=Path(__file__).resolve().parent
if str(here) not in sys.path:sys.path.insert(0,str(here))
from assess import cg,wingrows as base,polar
C=here.parent/'C';fit=polar(C/'model.polar')
rad=math.radians(3);co=math.cos(rad);si=math.sin(rad);dh=math.tan(math.radians(4))
dx=(11-345*dh*si)/co
def section(data):
 x,z=data.T
 cross=x*np.roll(z,-1)-np.roll(x,-1)*z
 return cross.sum()/2,(cross*(x+np.roll(x,-1))).sum()/(3*cross.sum()),(cross*(z+np.roll(z,-1))).sum()/(3*cross.sum())
def pos(t,x,z):
 a=x+t*dx;h=z+t*345*dh
 return a*co+h*si,t*345,h*co-a*si
def integrate():
 root=np.loadtxt(C/'root.dat',skiprows=1)*112
 tip=np.loadtxt(C/'tip.dat',skiprows=1)*68
 rows=[]
 for j in range(101):
  t=j/100;S,x,z=section((1-t)*root+t*tip)
  dv=S*(1+int(j not in (0,100))*(1+2*(j%2)))*345/300
  rows.append([dv,*pos(t,x,z)])
 d=np.array(rows)
 return d[:,0].sum(),*np.average(d[:,1:],axis=0,weights=d[:,0])
panel=integrate()
def wingrows(case='C1',foam=45,hook=1,glue=.65,wingfoam=None):
 idx=int(case[1]);assert 0<=idx<=4
 rows=[]
 for row in base('A0',foam=foam,hook=hook):
  k,mat,m,x,y,z=row
  if k.startswith(('WL_','WR_','Film','Joiner')):continue
  if k=='AdhesiveWing':m=glue+(.10 if idx==4 else 0.)
  if k.startswith(('Web','Pan')):
   if idx==0 or idx==1 and k.startswith(('WebF','PanF')):m/=4;mat='Balsa'
  rows.append([k,mat,m,x,y,z])
 # Main spar front half is the inset 2mm joiner for |y|<=49, after that both halves are balsa.
 for name,sign in [('L',-1),('R',1)]:
  V,x,y,z=panel
  rows.append([name+'MPP','MPP',V*(foam if wingfoam is None else wingfoam)*1e-6,x,sign*y,z])
  spans=[(0,49,2,-1,'Joiner',536),(0,49,2,1,'SparInner',134),(49,345,4,0,'SparOuter',134)]
  if idx==4: spans=[spans[0],(0,176,2,1,'SparBack',536),(49,345,2,-1,'SparFront',134),(176,345,2,1,'SparOuter',134)]
  for a,b,thick,off,id_,density in spans:
   t=(a+b)/690;u=(6.8-2.7*t);m=u*thick*(b-a)*density*1e-6
   t-=(2.7/u)*((b-a)/345)**2/12
   x,y,z=pos(t,31.2+off-dx*t,-.9)
   rows.append([name+id_,'Birch' if density==536 else 'Balsa',m,x,sign*y,z])
  for j,station in enumerate([1,8,64,120,176,232,288,344]):
   t=station/345;c=112-44*t
   # 2 mm rib, combined front and rear halves clear 4 mm spar, width 0.86 chord, curved depth average .025c.
   vol=(.86*c-4)*.025*c*2
   x,y,z=pos(t,.49*c,.012*c)
   rho=536 if j<=1 or (idx>=3 and j<=3) else 134
   rows.append([name+'Rib'+str(j),'Birch' if rho==536 else 'Balsa',vol*rho*1e-6,x,sign*y,z])
 return rows
def ballast(case='C1',b=3.5,xb=-93,zb=-18.5,**kw):
 return cg(wingrows(case,**kw)+[['Ballast','M3_target',b,xb,0,zb]])
def target(case='C1',X=32.66,xb=-93,zb=-18.5,**kw):
 m,x,y,z=cg(wingrows(case,**kw))
 b=m*(x-X)/(X-xb)
 return b,*ballast(case,b,xb,zb,**kw)
def trim(case='C1',alpha=3,xb=-93,zb=-18.5,**kw):
 rows=wingrows(case,**kw)
 m,x,y,z=cg(rows);c=90
 cl,cd,cm,fx,fz=np.polyval(fit,alpha)
 b=-m*(c*cm+fz*x-fx*z)/(c*cm+fz*xb-fx*zb)
 loaded=rows+[['Ballast','M3_target',b,xb,0,zb]]
 M,X,Y,Z=cg(loaded)
 dl,dd,dm,dx_,dz=np.polyval(fit[:-1]*np.array([[3],[2],[1]]),alpha)
 dcm=dm+(dx_*(-Z)+dz*X)/c
 return [case,alpha,m,x,z,b,M,X,Y,Z,dcm,-dcm/dl,cl,cd],loaded
if __name__=='__main__':
 print(panel)
 out=[['case','alpha','dry','xdry','zdry','ballast','total','X','Y','Z','dCm_per_deg','SM','CL','CD']]
 for case in ['C0','C1','C2','C3','C4']:
  print(case,'X32.66',np.round(target(case),4))
  for a in np.arange(0,4.51,.25):
   r,rows=trim(case,a)
   out.append(r)
   if a in (3,4.5):print(a,*np.round(r[2:12],4))
  _,rows=trim(case,3)
  with (here/(case+'.csv')).open('w',newline='') as f:csv.writer(f).writerows([['id','material','g','x','y','z'],*rows])
 with (here/'c_trim.csv').open('w',newline='') as f:csv.writer(f).writerows(out)
