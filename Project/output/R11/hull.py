import csv,json,os,sys,numpy as np
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path('../../Modeling/.kernel').resolve()))
src=Path('../../AG03_V3/07_Source_Code/geometry.py').read_text(encoding='utf8')
exec(src[src.index('from OCP.gp'):src.index('inp=root')])
exec(src[src.index('def pt'):src.index('def save')])
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.TopAbs import TopAbs_FACE
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
def box(x,y,z,L,W,H):return BRepPrimAPI_MakeBox(pt([x,y,z]),L,W,H).Shape()
def read(name):
 r=STEPControl_Reader();assert r.ReadFile(str(name))==IFSelect_RetDone;r.TransferRoots();return r.OneShape()
def export(name,shapes):
 w=STEPControl_Writer()
 for s in shapes:assert w.Transfer(s,STEPControl_AsIs)==IFSelect_RetDone
 assert w.Write(str(name))==IFSelect_RetDone
def items(s,t):
 e=TopExp_Explorer(s,t)
 while e.More():yield e.Current();e.Next()
def props(s):
 g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g,1e-7);return np.array([g.Mass(),*g.CentreOfMass().Coord()])
P={};rows=[]
def add(k,s,mat='Balsa'):
 assert len(solids(s))==1 and BRepCheck_Analyzer(s).IsValid(),k
 file='parts/'+k+'.step';export(file,[s]);t=read(file)
 assert len(solids(t))==1 and BRepCheck_Analyzer(t).IsValid(),k
 v,x,y,z=props(t);assert v>0 and abs(v/props(s)[0]-1)<.001,k
 rows.append([k,mat,v*{'Balsa':134,'MPP':45,'Birch':536}[mat]*1e-6,x,y,z,v]);P[k]=t
def board(k,a,b):
 def wire(x):
  t=min(1,max(0,(x-65)/300));w=12-8*t;z=-7.5+3.5*t;f=-27.5+16.5*t
  y,Y,l,u={'Deck':(-w,w,z-1,z),'Floor':(-w,w,f,f+1),'Port':(-w,1-w,f+1,z-1),'Starboard':(w-1,w,f+1,z-1),'Frame':(1-w,w-1,f+1,z-1)}[k]
  return poly([[x,y,l],[x,Y,l],[x,Y,u],[x,y,u]])
 return loft([wire(x) for x in [a,*[s for s in [65,365] if a<s<b],b]])
def build():
 for k in ['Port','Starboard','Floor','Deck']:
  s=board(k,-133,425)
  if k=='Deck':s=cut(s,box(-128,-9,-12,70,18,8))
  add(k,s)
 for j,x in enumerate([-133,-56,-33,28,63,205,363,423]):
  s=board('Frame',x,x+2)
  if j in (2,3,4):s=cut(s,box(x-1,-7,-23,4,14,11))
  add('Frame%02d'%j,s)
 def nose(x,r):return poly([[x,12*y*r,-17.5+10*z*r] for y,z in [(-1,-1),(1,-1),(1,1),(-1,1)]])
 add('Nose',loft([nose(x,r) for x,r in [(-157,.09),(-156,.32),(-153,.59),(-148,.79),(-141,.94),(-133,1)]]),'MPP')
 add('HookPad',box(-54,-9,-26.5,21,18,2),'Birch')
 add('Hatch',box(-127.8,-8.85,-8.5,69.6,17.7,1))
 for y,k in [(-11,'L'),(7,'R')]:
  add('Ledge'+k,box(-131,y,-10.5,75,4,2))
  add('Guide'+k,box(-131,y,-26.5,75,4,4))
 add('Cassette',cut(box(-108,-6.8,-26.5,30,13.6,16),box(-107,-5.8,-25.5,28,11.6,17)))
 add('Cap',box(-108,-6.8,-10.5,30,13.6,2))
 for x,l,k in [(-131,23,'Front'),(-78,22,'Rear')]:
  add('Stop'+k,box(x,-6.75,-26.5,l,13.5,5),'MPP')
 air=np.loadtxt('../R10/wing/tail.dat',skiprows=1)
 def hs(y):
  t=abs(y)/115;c=54-22*t
  return profile([[365+14*t+c*x,y,c*z] for x,z in air])
 def fin(t):
  c=60-28*t
  return profile([[365+24*t+c*x,-c*z,2+80*t] for x,z in air])
 add('Fin',loft([fin(0),fin(1)]),'MPP')
 add('Keel',box(365,-1,-4,60,2,6))
 for sign,k,path in [(-1,'L','left'),(1,'R','right')]:
  s=loft([hs(sign),hs(sign*115)])
  add('Stab'+k,s,'MPP')
  shoe=box(367,-3 if sign<0 else 1,-4,49,2,4)
  add('Shoe'+k,cut(shoe,s))
  main=read('wing/'+path+'.step')
  seat=box(5,-9 if sign<0 else 7,-7.5,54,2,11)
  add('Seat'+k,cut(seat,main))
  # additional low wedge extending over rising deck, bonded to underside
  t=box(59,-9 if sign<0 else 7,-10,40,2,12)
  t=cut(t,main)
  op=BRepAlgoAPI_Cut(t,P['Deck']);op.Build()
  a=max(solids(op.Shape()),key=lambda q:props(q)[3])
  add('AftSeat'+k,a)
 with open('hull.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow('id material g x y z mm3'.split());w.writerows(rows)
 for k,mat,m,x,y,z,v in rows:print(k,round(m,4),round(x,2),round(z,2))
 print('HULL',sum(r[2] for r in rows),sum(r[2]*r[3] for r in rows))
if __name__=='__main__':build()
