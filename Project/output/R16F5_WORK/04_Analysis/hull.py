import csv,json,os,sys,numpy as np
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path('../../../Modeling/.kernel').resolve()))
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
 rows.append([k,mat,v*{'Balsa':134,'MPP':45,'Birch':536,'Ballast':800000/v}[mat]*1e-6,x,y,z,v]);P[k]=t

from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Trsf,gp_Ax1,gp_Dir
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.BRepPrimAPI import BRepPrimAPI_MakeCylinder
from OCP.gp import gp_Ax2
def bounds(s):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b,False,False);return [*b.CornerMin().Coord(),*b.CornerMax().Coord()]
def area(s):
 g=GProp_GProps();BRepGProp.SurfaceProperties_s(s,g,1e-8);return g.Mass()
def installed(s,deg=2,origin=0):
 rot=gp_Trsf();rot.SetRotation(gp_Ax1(pt([origin,0,0]),gp_Dir(0,1,0)),np.deg2rad(deg))
 return BRepBuilderAPI_Transform(s,rot,True).Shape()
data=Path('negative')
foil,tail=[np.loadtxt(data/(s+'.dat'),skiprows=1) for s in ['main','tail']]
d=np.deg2rad(3);C=np.cos(d);H=np.sin(d)
def section(y):return profile([[155*x,y*C,155*z+abs(y)*H] for x,z in foil])
def wing(side,sign):
 blank=loft([section(0),section(sign*347)])
 full=installed(blank);face=max(items(full,TopAbs_FACE),key=area)
 k='Film'+side
 export('parts/'+k+'.step',[face])
 p=GProp_GProps();BRepGProp.SurfaceProperties_s(face,p,1e-8)
 rows.append([k,'Film',p.Mass()*63e-6,*p.CentreOfMass().Coord(),0])
 def part(name,a,b,x1,x2):
  block=box(x1,min(a*sign,b*sign)*C,-10,x2-x1,(b-a)*C,50)
  op=BRepAlgoAPI_Common(blank,block);q=solids(op.Shape());assert len(q)==1
  add('W'+side+'_'+name,installed(q[0]))
 part('LE',0,347,-2,4);part('TE',0,347,145,156)
 for j,t in enumerate([7,49,91,132,160,206,253,300,346]):
  part('Rib%02dF'%j,t-1,t+1,4,42.035 if j==0 else 44.035)
  part('Rib%02dA'%j,t-1,t+1,50.035 if j==0 else 48.035,145)
 add('W'+side+'_Spar',installed(prism(poly([[x,0,z] for x,z in [(44.035,-1.38),(48.035,-1.38),(48.035,7.62),(44.035,7.62)]]),[0,sign*347*C,347*H])))
 # Gluing faces follow the lower skin at the root rib and roller rib.
 y=sign*7
 add('Seat'+side,cut(box(6,y-1,-6,133,2,6),full))
 y=sign*160*C
 # Structure lands on the spar and nearby ribs. Use a contoured contact top.
 y0=sign*160-8
 # Lower face is a translated copy of the wing underside, 1 mm below.
 tr=gp_Trsf();tr.SetTranslation(gp_Vec(0,0,-1))
 low=BRepBuilderAPI_Transform(full,tr,True).Shape()
 clip=box(36,y0,-3,94,16,10)
 pad=solids(BRepAlgoAPI_Common(clip,low).Shape())[0]
 add('Pad'+side,cut(pad,full))
 slope=np.tan(np.deg2rad(11.45))
 def sole(x):return -13+(124-x)*slope
 def yzpoly(ps,y0,w):return prism(poly([[x,y0,z] for x,z in ps]),[0,w,0])
 shoe=yzpoly([(100,sole(100)),(124,-13),(124,-11),(100,sole(100)+2)],y0,16)
 add('Shoe'+side,shoe)
 web=yzpoly([(36,8),(130,8),(130,1),(124,-11),(100,sole(100)+2),(36,1)],y-1,2)
 # clip only lower portion
 op=BRepAlgoAPI_Cut(web,low);add('Web'+side,min(solids(op.Shape()),key=lambda q:props(q)[3]))
 for j,t in enumerate([-1,1]):
  def gus(x):
   z=sole(x)+2
   return poly([[x,y+t,z],[x,y+t*7,z],[x,y+t,z+9]])
  add('Gus'+side+str(j),loft([gus(111),gus(113)]))
 return full
def join():
 for k,x in [('F',42.035),('A',48.035)]:
  add('Joiner'+k,installed(prism(poly([[x,y*C,z+abs(y)*H] for y,z in [(-36,-1.08),(0,-1.08),(36,-1.08),(36,7.32),(0,7.32),(-36,7.32)]]),[2,0,0])),'Birch')
def write():
 with open('native/list.csv','w',newline='') as f,open('mass_audit.csv','w',newline='') as b:
  w=csv.writer(f);u=csv.writer(b);u.writerow('id material g x y z volume'.split())
  for r in rows:
   k,mat,m,x,y,z,v=r;bb=bounds(P[k]) if v else [0]*6
   rect=int(v>0 and abs(np.prod(np.subtract(bb[3:],bb[:3]))-v)<1e-5)
   w.writerow([k,mat,round(m,8),round(v,7),'parts/'+k+'.step',rect,*[round(a,8) for a in bb]]);u.writerow(r)
if __name__=='__main__':
 wing('R',1);wing('L',-1);join();write()



