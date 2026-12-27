from pathlib import Path
import sys
sys.path.insert(0,str(Path('../../../Modeling/.kernel').resolve()))
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_VERTEX
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
r=STEPControl_Reader();r.ReadFile('../R4.step');r.TransferRoots()
e=TopExp_Explorer(r.OneShape(),TopAbs_VERTEX)
pts=set()
while e.More():
 p=BRep_Tool.Pnt_s(TopoDS.Vertex(e.Current()))
 pts.add((round(p.X(),4),round(p.Z(),4)));e.Next()
print(min(pts),max(pts),min(pts,key=lambda t:t[1]))
Path('xz.csv').write_text(''.join(f'{x},{z}\n' for x,z in sorted(pts)))
