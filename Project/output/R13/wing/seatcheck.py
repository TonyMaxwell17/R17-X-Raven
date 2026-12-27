from wing import *
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
def read(path):
 r=STEPControl_Reader();assert r.ReadFile(str(path))==IFSelect_RetDone;r.TransferRoots();return r.OneShape()
def common(a,b):return BRepAlgoAPI_Common(a,b).Shape()
def check(s,t):
 gap=BRepExtrema_DistShapeShape(s,t).Value()
 v=sum(props(i)[0] for i in items(common(s,t),TopAbs_SOLID))
 contact=sum(props(common(i,j),True)[0] for i in items(s,TopAbs_FACE) for j in items(t,TopAbs_FACE))
 return gap,v,contact
def seat_tool(side,x0=5,x1=85,z0=-7.5,z1=2.,centre=8,width=2):
 """Return underside-trimmed blank for a flat deck. Aft deck requires a further deck cut."""
 from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
 from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
 assert side in ('L','R')
 wing=read(folder/('left.step' if side=='L' else 'right.step'))
 stock=BRepPrimAPI_MakeBox(gp_Pnt(x0,(-1 if side=='L' else 1)*centre-width/2,z0),x1-x0,width,z1-z0).Shape()
 pieces=list(items(BRepAlgoAPI_Cut(stock,wing).Shape(),TopAbs_SOLID))
 return min(pieces,key=lambda i:props(i)[3])
def evaluate():
 R=[]
 for side in 'LR':
  for seat,other in [('Seat',['Rib01F','Spar','Rib01A']),('AftSeat',['Rib01A'])]:
   x=seat+side;a=read(folder.parent/'parts'/(x+'.step'))
   for name in other:
    y='W'+side+'_'+name;b=read(folder/'parts'/(y+'.step'))
    r=[x,y,*check(a,b)];R.append(r);print(r,flush=True)
 with (folder/'interfaces.csv').open('w',newline='') as f:csv.writer(f).writerows([['seat','rib','gap','mm3','area_mm2'],*R])
if __name__=='__main__':evaluate()
