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
R=[]
for side in 'LR':
 for seat,other in [('Seat',['Rib01F','Spar','Rib01A']),('AftSeat',['Rib01A'])]:
  x=seat+side;a=read(folder.parent/'parts'/(x+'.step'))
  for name in other:
   y='W'+side+'_'+name;b=read(folder/'parts'/(y+'.step'))
   r=[x,y,*check(a,b)];R.append(r);print(r,flush=True)
with (folder/'interfaces.csv').open('w',newline='') as f:csv.writer(f).writerows([['seat','rib','gap','mm3','area_mm2'],*R])
