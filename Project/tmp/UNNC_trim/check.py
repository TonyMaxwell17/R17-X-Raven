from pathlib import Path
import sys,csv,itertools
project=Path(__file__).resolve().parents[2]
root=project/'output/AG03_UNNC_retrim'
sys.path.insert(0,str(project/'Modeling/.kernel'))
src=(project/'AG03_V3/07_Source_Code/contacts.py').read_text(encoding='utf8')
exec(src[src.index("from OCP.STEPControl"):src.index("with (rep/'Joint_Check")])
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepBndLib import BRepBndLib
def bbox(sh):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(sh,b,False,False);return b
check={k:bbox(p) for k,p in parts.items()}
n=0;errors=[];near=[]
for a,b in itertools.combinations(parts,2):
 if check[a].IsOut(check[b]):continue
 n+=1
 op=BRepAlgoAPI_Common(parts[a],parts[b])
 if not op.IsDone():errors.append((a,b,'failed'));continue
 v=sum(abs(vol(q)) for q in entities(op.Shape(),TopAbs_SOLID))
 if v>1e-4:errors.append((a,b,v))
 if a.startswith(('WingSeat','TailSeat')) or b.startswith(('WingSeat','TailSeat')):near.append([a,b,BRepExtrema_DistShapeShape(parts[a],parts[b]).Value()])
print('Intersections',n,errors,near)
print('Shape count',len(list(entities(read('AG03_V3'),TopAbs_SOLID))))
print('Tray',(check['Tray'].CornerMin().Coord(),check['Tray'].CornerMax().Coord()))
for k in ['Deck','Floor','Spar','TE','LE','TailSeat1','WingSeat0','Former13']:print(k,(check[k].CornerMin().Coord(),check[k].CornerMax().Coord()))

