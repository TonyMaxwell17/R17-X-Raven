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
stations=[(-128,20,-28.5,-10.5),(88,20,-28.5,-10.5),(175,9,-14.5,-6.5),(230,8,-12,-5),(415,7,-11,-4),(468,7,-11,-4)]
front=[(-158,.035,0),(-157.5,.225,0),(-156,.430,.01),(-153,.64,.05),(-149,.796,.11),(-144,.91,.27),(-138,.97,.52),(-133,.994,.84),(-128,1,1)]
def dimensions(x):
 return [np.interp(x,*[np.array(stations)[:,j] for j in (0,i)]) for i in [1,2,3]]
def board(k,a,b):
 def wire(x):
  width,f,z=dimensions(x);w=width/2
  y,Y,l,u={'Deck':(-w,w,z-1,z),'Floor':(-w,w,f,f+1),'Port':(-w,1-w,f+1,z-1),'Starboard':(w-1,w,f+1,z-1),'Frame':(1-w,w-1,f+1,z-1),'Envelope':(-w,w,f,z)}[k]
  return poly([[x,y,l],[x,Y,l],[x,Y,u],[x,y,u]])
 return loft([wire(x) for x in [a,*[s[0] for s in stations if a<s[0]<b],b]])
def nose(x,r,k):
 w=Wire()
 for s in range(4):
  arr=[]
  for t in np.linspace(0,1,9):
   a=np.pi*(s/2-.25+.5*t);y,z=np.cos(a),np.sin(a)
   h=r*(1-k+k/max(abs(y),abs(z)))
   arr.append([x,10*h*y,-19.5+9*h*z])
  w.Add(spline(arr) if k<1 else Edge(pt(arr[0]),pt(arr[-1])).Edge())
 return w.Wire()
def area(s):
 g=GProp_GProps();BRepGProp.SurfaceProperties_s(s,g,1e-7);return g.Mass()
def build():
 Path('parts').mkdir(exist_ok=True)
 for k in ['Port','Starboard','Floor','Deck']:
  s=board(k,-128,468)
  if k=='Deck':s=cut(s,box(-123,-8,-14,64,16,9))
  add(k,s)
 for j,x in enumerate([-128,-56,-33,27,86,175,413,466]):
  s=board('Frame',x,x+2)
  if j in (2,3,4):s=cut(s,box(x-1,-6,-24.5,4,12,10))
  add('Frame%02d'%j,s,'Birch' if j in (3,4) else 'Balsa')
 add('Nose',loft([nose(*r) for r in front]),'MPP')
 add('HookPad',box(-54,-9,-27.5,21,18,2),'Birch')
 add('Hatch',box(-122.8,-7.85,-11.5,63.6,15.7,1))
 for y,k in [(-9,'L'),(7,'R')]:
  add('Ledge'+k,box(-126,y,-13.5,70,2,2))
  add('Guide'+k,box(-126,y,-27.5,70,2,4))
 add('Cassette',cut(box(-106,-6.8,-27.5,30,13.6,14),box(-105,-5.8,-26.5,28,11.6,16)))
 add('Cap',box(-106,-6.8,-13.5,30,13.6,2))
 for x,k in [(-126,'Front'),(-76,'Rear')]:
  add('Stop'+k,box(x,-6.75,-27.5,20,13.5,5),'MPP')
 air=np.loadtxt('../R10/wing/tail.dat',skiprows=1)
 def hs(y):
  t=abs(y)/102;c=47-18*t
  return profile([[415+11*t+c*x,y,c*z] for x,z in air])
 def fin(t):
  c=53-25*t
  return profile([[415+21*t+c*x,-c*z,2+77*t] for x,z in air])
 add('Fin',loft([fin(0),fin(1)]),'MPP')
 add('Keel',box(415,-1,-4,53,2,6))
 for sign,k,path in [(-1,'L','left'),(1,'R','right')]:
  s=loft([hs(sign),hs(sign*102)])
  add('Stab'+k,s,'MPP')
  shoe=box(417,-3 if sign<0 else 1,-4,43,2,4)
  add('Shoe'+k,cut(shoe,s))
  main=read('wing/'+path+'.step')
  for label,x,length in [('Seat',5,44),('AftSeat',49,43)]:
   seat=box(x,-9 if sign<0 else 7,-10.5,length,2,13.5)
   for tool in [main,P['Deck']]:
    op=BRepAlgoAPI_Cut(seat,tool);op.Build()
    seat=min(solids(op.Shape()),key=lambda q:props(q)[3])
   add(label+k,seat,'Birch')
 with open('stations.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow('x_mm width_mm zbot_mm ztop_mm'.split());w.writerows([[x,r*20,-19.5-9*r,-19.5+9*r] for x,r,k in front[:-1]]+stations)
 wet=area(P['Nose'])+area(board('Envelope',-128,468))-720
 seatv=sum(props(s)[0] for k,s in P.items() if 'Seat' in k)
 info=dict(wet_mm2=wet,nose_exposed_mm2=area(P['Nose'])-360,seat_volume_mm3=seatv,seat_exposed_mm2=sum(area(s) for k,s in P.items() if 'Seat' in k)-87*2*2*2-2*2*seatv/(174*2),seat_average_height_mm=seatv/(174*2))
 Path('shell.json').write_text(json.dumps(info,indent=2))
 print(info)
 with open('hull.csv','w',newline='') as f:
  w=csv.writer(f);w.writerow('id material g x y z mm3'.split());w.writerows(rows)
 print('HULL',sum(r[2] for r in rows),sum(r[2]*r[3] for r in rows))
if __name__=='__main__':build()
