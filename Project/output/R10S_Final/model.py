import csv,numpy as np,math,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
def aero():
 out=[]
 for t in [-8,-6,-4,-2,0]:
  d=Path('aero')/str(t)
  if not (d/'model.polar').exists():continue
  polar=np.loadtxt(d/'model.polar',skiprows=3)
  lod=(d/'model.lod').read_text().split('AoA_')[1:]
  assert len(polar)==len(lod)==17
  for a,block in zip(polar,lod):
   def strip(k):
    return [float(l.split()[11]) for l in block.splitlines() if l.split()[:2]==['15',str(k)]]
   assert len(strip(1))==56 and len(strip(2))==32
   out.append([t,*a[[2,6,9,22,30,32]],max(strip(1)),np.mean(strip(2))])
 np.savetxt('aero/data.csv',out,delimiter=',',header='tail,alpha,CL,CD,Cm,CFx,CFz,cl_peak,CLt',comments='')
 return np.array(out)
def mass(arm=300,b=200,c=40,front=0,side=0,save=False):
 rows=[]
 P=np.loadtxt('6405.dat',skiprows=1)*100
 film=np.linalg.norm(np.diff(P,axis=0),axis=1).sum()*.00068*60
 area=abs(np.trapezoid(P[:,1],P[:,0]))
 for g,k,mat,vol,w,x,y,z in list(csv.reader(open('../R4/BOM.csv',encoding='utf-8-sig')))[1:]:
  w,x,z=map(float,[w,x,z]);j=0
  if k.startswith('Rib'):w=(area-4*4)*2*.000134/2;x=42;j=600
  if k.startswith('Former') or k in ['Deck','Floor','SideR','SideL','Cassette','Tray']:w*=1.25
  if k in ['Deck','Floor','SideR','SideL']:w*=(arm+220)/550;x*=.91;j=12500
  if k in ['LE','TE']:w*=.7;x*=.91
  if k=='Spar':w=4*4*680*.000134;x=31
  if k in ['EasyCoat','Seams']:w=film*(1 if k=='EasyCoat' else .05);x=50;j=835
  if k=='Horizontal_Stabilizer':w*=b/280*(c/55)**2;x=25+arm+.175*c;j=c*c/16
  elif x>300:x+=arm-325
  if k=='Vertical_Stabilizer':j=480;w*=75/97.5*(40/52.5)**2;z=37.5
  if k=='ForwardM3':w=front
  if k=='M3':w=side
  rows.append([k,w,x,z,j])
 m=sum(r[1] for r in rows);x,z=[sum(r[1]*r[i] for r in rows)/m for i in [2,3]]
 I=sum(w*((u-x)**2+(v-z)**2+j) for _,w,u,v,j in rows)*1e-9
 if save:
  with open('BOM_estimate.csv','w',newline='') as f:csv.writer(f).writerows([['id','g','x','z','local_k2']]+rows)
 return m,x,z,I
if __name__=='__main__':
 print(mass(save=True));a=aero()
 for r in a[a[:,1]==2]:print(r.round(4))
