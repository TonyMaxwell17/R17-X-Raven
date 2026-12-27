"""R11 -> R12 estimates. grams and mm. Non-destructive, no CAD or solver writes."""
import numpy as np,csv
from pathlib import Path
here=Path(__file__).resolve().parent
r11=here.parents[1]/'R11'
src=list(csv.DictReader((r11/'BOM.csv').open(encoding='utf-8-sig')))
def polar(file):
 d=np.loadtxt(file,skiprows=3)
 return np.polyfit(d[:,2],d[:,[6,9,22,30,32]],3)
aero={'A':polar(r11/'aero/model.polar'),'B':polar(here.parent/'B/model.polar')}
def wingrows(case='A1',foam=45.,film=60.,hook=1.,seam=.04):
 # 0 R11 ply material assignment. 1 web+pan balsa, 2 also Rib00 balsa, 3 also aft seat balsa
 r=[]
 for line in src:
  k=line['id'];mat=line['material'];m,x,y,z=(float(line[j]) for j in ('g','x','y','z'))
  if k=='Ballast': continue
  if k=='Hook':m=hook
  if mat=='MPP':m*=foam/45
  if mat=='Film':m*=film/60*(1+seam)/1.04
  code=int(case[1])
  if (code>=1 and k.startswith(('Web','Pan'))) or (code>=2 and 'Rib00' in k) or (code>=3 and k.startswith('AftSeat')):
   assert mat=='Birch';m*=134/536;mat='Balsa'
  if case[0]=='B':
   if k.startswith(('WL_','WR_','Film')) or k in ('AdhesiveWing','Joiner','ID'):
    t=abs(y)/345; ratio=(96-36*t)/(112-44*t)
    x=(x-11*t)*ratio+9*t
    z+=(x*(1/ratio-1))*np.sin(np.radians(3))
    if 'Rib' in k:m*=ratio**2
    elif k.startswith('Film'):m*=78/90
    elif k.endswith(('LE','TE','Spar')) or k=='Joiner':m*=ratio
   if k.startswith(('Seat','AftSeat')):x*=96/112;m*=96/112
   if k.startswith('Stab'):
    m*=(104/114)*(48**2+48*30+30**2)/(54**2+54*32+32**2)
    x=365+(x-365)*39/43;y*=104/114
   if k=='Fin':
    m*=75/80*(55**2+55*30+30**2)/(60**2+60*32+32**2)
    x=365+(x-365)*85/92;z=2+(z-2)*75/80
   if k.startswith('Shoe'):m*=48/54;x=365+(x-365)*48/54
   if k=='Keel':m*=55/60;x=365+(x-365)*55/60
  r.append([k,mat,m,x,y,z])
 return r
def cg(rows):
 d=np.array([r[2:] for r in rows],float);return d[:,0].sum(),*np.average(d[:,1:],axis=0,weights=d[:,0])
def trim(case,alpha=5,xb=-93,zb=-18.5,**kw):
 rows=wingrows(case,**kw)
 m,x,y,z=cg(rows);c={'A':90,'B':78}[case[0]]
 cl,cd,cm,fx,fz=np.polyval(aero[case[0]],alpha)
 b=-m*(c*cm+fz*x-fx*z)/(c*cm+fz*xb-fx*zb)
 loaded=rows+[['Ballast','M3_target',b,xb,0,zb]]
 M,X,Y,Z=cg(loaded)
 dl,dd,dm,dx,dz=np.polyval(aero[case[0]][:-1]*np.array([[3],[2],[1]]),alpha)
 dcm=dm+(dx*(-Z)+dz*X)/c
 return [case,alpha,m,x,z,b,M,X,Y,Z,dcm,-dcm/dl,cl,cd],loaded
if __name__=='__main__':
 head='case alpha dry xdry zdry ballast total X Y Z dCm_per_degree SM CL CD_wingtail'.split()
 out=[]
 print('R11 actual',cg(wingrows('A0')+[['Ballast','M3_target',3.5,-93,0,-18.5]]))
 for case in ('A0','A1','A2','A3','B0','B1','B2','B3'):
  for a in [3.5,4,4.5,5,5.285,5.5,6,6.5]:
   r,bom=trim(case,a);out.append(r)
   if a==5:
    print(case,*np.round(r[1:12],4))
    with (here/(case+'.csv')).open('w',newline='') as f:csv.writer(f).writerows([['id','material','g','x','y','z'],*bom])
 with (here/'trim.csv').open('w',newline='') as f:csv.writer(f).writerows([head,*out])
 out=[]
 for case in ['A1','A2','B1','B2']:
  for f in [45,60]:
   for g in [60,65]:
    for h in [1,1.5]:
     r,_=trim(case,5,foam=f,film=g,hook=h)
     out.append([f,g,h,*r])
 with (here/'sensitivity.csv').open('w',newline='') as f:csv.writer(f).writerows([['foam','film','hook',*head],*out])
