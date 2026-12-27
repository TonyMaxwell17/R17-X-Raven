from pathlib import Path
import sys,math,xml.etree.ElementTree as ET,numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root/'.kernel'))
from OCP.gp import gp_Pnt,gp_Vec
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge as Edge,BRepBuilderAPI_MakeWire as Wire,BRepBuilderAPI_MakeFace as Face,BRepBuilderAPI_MakePolygon as Polygon,BRepBuilderAPI_MakeVertex
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections as Loft
from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut, BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.collections import HArray1_gp_Pnt as TColgp_HArray1OfPnt
from OCP.STEPControl import STEPControl_Writer, STEPControl_Reader, STEPControl_AsIs
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopExp import TopExp_Explorer
from OCP.TopoDS import TopoDS,TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.IFSelect import IFSelect_RetDone
inp=root.parent/'Airfoil'
out=root/'AG03_SW'; out.mkdir(exist_ok=True)
def pt(v):return gp_Pnt(*map(float,v))
def spline(a):
 arr=TColgp_HArray1OfPnt(1,len(a))
 for i,v in enumerate(a):arr.SetValue(i+1,pt(v))
 h=GeomAPI_Interpolate(arr,False,1e-7);h.Perform()
 return Edge(h.Curve()).Edge()
def profile(a):
 w=Wire()
 w.Add(spline(a))
 w.Add(Edge(pt(a[-1]),pt(a[0])).Edge())
 return w.Wire()
def poly(a):
 w=Polygon()
 for v in a:w.Add(pt(v))
 w.Close()
 return w.Wire()
def prism(w,vec):return BRepPrimAPI_MakePrism(Face(w).Face(),gp_Vec(*vec)).Shape()
def loft(seq):
 f=Loft(True,True,1e-7);f.CheckCompatibility(False)
 for v in seq:
  if isinstance(v,tuple): f.AddVertex(BRepBuilderAPI_MakeVertex(pt(v)).Vertex())
  else:f.AddWire(v)
 f.Build()
 assert f.IsDone()
 return f.Shape()
def vol(shape):
 p=GProp_GProps();BRepGProp.VolumeProperties_s(shape,p)
 return p.Mass()
def solids(sh):
 e=TopExp_Explorer(sh,TopAbs_SOLID);l=[]
 while e.More():l.append(e.Current());e.Next()
 return sorted(l,key=vol,reverse=True)
def cut(a,b):
 op=BRepAlgoAPI_Cut(a,b);op.Build();assert op.IsDone()
 q=solids(op.Shape());print('CUT',list(map(vol,q)),flush=True)
 return q[0]
def save(sh,name,count=1):
 assert BRepCheck_Analyzer(sh).IsValid(),name
 assert len(solids(sh))==count and vol(sh)>0
 w=STEPControl_Writer();w.Transfer(sh,STEPControl_AsIs)
 file=str(out/(name+'.step'))
 assert w.Write(file)==IFSelect_RetDone
 r=STEPControl_Reader();assert r.ReadFile(file)==IFSelect_RetDone
 r.TransferRoots();q=r.OneShape()
 print('CHECK',name,len(solids(q)),vol(sh),vol(q),BRepCheck_Analyzer(q).IsValid(),flush=True)
 assert BRepCheck_Analyzer(q).IsValid() and len(solids(q))==count and abs(vol(q)-vol(sh))<max(.002,vol(sh)*.0001)
def ref(n):return np.loadtxt(inp/'Tail_fit_AG03/01_XYZ_mm'/ (n+'.txt'))
ag=np.loadtxt(inp/'AG03.dat',skiprows=1)
s,c=math.sin(math.radians(2)),math.cos(math.radians(2))
x,z=(ag@np.array([[c,-s],[s,c]])*110).T
wing=prism(profile(np.c_[x,x*0-340,z]),(0,680,0))
h=ref('H_55_midplane')
tail=prism(profile(h-[0,140,0]),(0,280,0))
fin_blank=loft([profile(ref('V_55_root_blank')),profile(ref('V_50_tip'))])
fin=cut(fin_blank,tail)
g=np.array([[[float(v)*1000 for v in t.text.split(',')]for t in f.findall('point')] for f in ET.parse(inp/'UNNC_AG03_Fuselage_550_v2.xml').findall('.//frame')])
frames=[tuple(g[0,0])]
for row in g[1:-1]:frames.append(poly(np.vstack([row,row[-2:0:-1]*[1,-1,1]])))
frames.append(tuple(g[-1,0]))
body0=loft(frames)
body=cut(body0,wing)
seat0=prism(poly([(345,-1.8,-1.65+5/35*.25),(375,-1.8,-1.4),(390,-1.8,-.95),(390,-1.8,1.7),(345,-1.8,1.0)]),(0,3.6,0))
seat=cut(seat0,tail)
parts={'01_Fuselage':body,'02_AG03_Wing':wing,'03_Horizontal':tail,'04_Fin':fin,'05_Saddle':seat}
builder=BRep_Builder();allparts=TopoDS_Compound();builder.MakeCompound(allparts)
for n,sh in parts.items():
 save(sh,n);builder.Add(allparts,sh)
save(allparts,'Glider_Reference',5)
for n,sh in parts.items():
 for m,other in parts.items():
  if n>=m:continue
  op=BRepAlgoAPI_Common(sh,other);op.Build();assert op.IsDone()
  overlap=vol(op.Shape());print('PAIR',n,m,overlap);assert abs(overlap)<.001
