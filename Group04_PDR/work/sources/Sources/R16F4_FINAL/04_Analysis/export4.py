from hull import *
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
planes={}
for name,path in [('F4',Path('.')),]:
 if not path.exists():continue
 pts=[];ids=[]
 for r in csv.reader(open(path/'native/list.csv')):
  k=r[0];shape=read(path/r[4])
  if name=='F4':
   planes[k]=shape
   assert BRepCheck_Analyzer(shape).IsValid(),k
  BRepMesh_IncrementalMesh(shape,.03,False,.1,False)
  for ft in items(shape,TopAbs_FACE):
   l=TopLoc_Location();q=BRep_Tool.Triangulation_s(TopoDS.Face(ft),l)
   for j in range(1,q.NbNodes()+1):
    pts.append(q.Node(j).Transformed(l.Transformation()).Coord());ids.append(k)
 if name!='F4':
  pts.append([-295.58,0,25.17] if name=='C' else [38.5,0,-40]);ids.append('HookREF')
 np.savez(name+'pts.npz',p=pts,id=ids)
 print(name,len(pts),flush=True)
wing=[k for k in planes if k.startswith(('W','Joiner','Seat','Film','Shoe','Pad'))]
ht=['Stab','TailSpar'];vt=['FinKey','Fin','FinCollar'];body=[k for k in planes if k not in wing+ht+vt]
for name,subs in [('FINAL',list(planes)),('Body',body),('Wing',wing),('HT',ht),('VT',vt),('HookREF',['HookBase','HookREF'])]:
 path='../01_CAD/R16F4_'+name+'.step'
 export(path,[planes[k] for k in subs]);s=read(path)
 print('STEP',name,len(solids(s)),bounds(s),BRepCheck_Analyzer(s).IsValid(),flush=True)
