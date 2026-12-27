from wing import *
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
import itertools
def read(p):
 r=STEPControl_Reader();assert r.ReadFile(str(p))==IFSelect_RetDone
 r.TransferRoots();return r.OneShape()
def bounds(s):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b,False,False);return np.array([*b.CornerMin().Coord(),*b.CornerMax().Coord()])
def exportfilm():
 for side,model in [('L','left'),('R','right')]:
  half=read(folder/(model+'.step'))
  skin=max(items(half,TopAbs_FACE),key=lambda f:props(f,True)[0])
  A=props(skin,True)[0]
  dest=folder/('Film'+side+'.step')
  w=STEPControl_Writer();assert w.Transfer(skin,STEPControl_AsIs)==IFSelect_RetDone;assert w.Write(str(dest))==IFSelect_RetDone
  q=read(dest);assert BRepCheck_Analyzer(q).IsValid() and len(list(items(q,TopAbs_SOLID)))==0
  assert abs(props(q,True)[0]-A)<.001
  print('film',side,A,flush=True)
def check():
 shapes={s.stem:read(s) for s in (folder/'parts').glob('*.step')};assert len(shapes)==38
 boxes={k:bounds(s) for k,s in shapes.items()}
 pairs=[]
 for a,b in itertools.combinations(shapes,2):
  l,r=boxes[a],boxes[b]
  if min(np.minimum(l[3:],r[3:])-np.maximum(l[:3],r[:3]))<=1e-5:continue
  op=BRepAlgoAPI_Common(shapes[a],shapes[b]);assert op.IsDone()
  v=sum(props(s)[0] for s in items(op.Shape(),TopAbs_SOLID))
  pairs.append([a,b,v])
 with (folder/'overlap.csv').open('w',newline='') as f:csv.writer(f).writerows([['a','b','mm3'],*pairs])
 print('interference',len(pairs),max([i[-1] for i in pairs]))
if __name__=='__main__':
 exportfilm()
 check()
