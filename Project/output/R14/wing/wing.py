from pathlib import Path
import sys,math,csv,numpy as np
folder=Path(__file__).resolve().parent
root=folder.parents[2]
sys.path.insert(0,str(root/'Modeling/.kernel'))
from OCP.gp import gp_Pnt,gp_Vec,gp_Trsf,gp_Ax1,gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeEdge as Edge,BRepBuilderAPI_MakeWire as Wire,BRepBuilderAPI_MakePolygon as Polygon,BRepBuilderAPI_Transform
from OCP.BRepOffsetAPI import BRepOffsetAPI_ThruSections
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.GeomAPI import GeomAPI_Interpolate
from OCP.collections import HArray1_gp_Pnt
from OCP.STEPControl import STEPControl_Writer, STEPControl_Reader, STEPControl_AsIs
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.IFSelect import IFSelect_RetDone
foil=np.loadtxt(folder/'main.dat',skiprows=1)
span=347.;cr=100.;ct=72.;inc=5.;dih=4.;sweep=(7-span*math.tan(math.radians(dih))*math.sin(math.radians(inc)))/math.cos(math.radians(inc))
rot=gp_Trsf();rot.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,1,0)),math.radians(inc))
def installed(s):return BRepBuilderAPI_Transform(s,rot,True).Shape()
def section(y):
 t=abs(y)/span;c=cr+(ct-cr)*t
 points=[gp_Pnt(float(c*x+t*sweep),y,float(c*z+abs(y)*math.tan(math.radians(dih)))) for x,z in foil]
 a=HArray1_gp_Pnt(1,len(points))
 for i,v in enumerate(points):a.SetValue(i+1,v)
 h=GeomAPI_Interpolate(a,False,1e-8);h.Perform();w=Wire()
 w.Add(Edge(h.Curve()).Edge());w.Add(Edge(points[-1],points[0]).Edge())
 return w.Wire()
def loft(a,b):
 f=BRepOffsetAPI_ThruSections(True,True,1e-7);f.CheckCompatibility(False)
 f.AddWire(a);f.AddWire(b);f.Build();assert f.IsDone()
 return f.Shape()
def items(s,t):
 e=TopExp_Explorer(s,t)
 while e.More():yield e.Current();e.Next()
def props(s,face=False):
 p=GProp_GProps()
 (BRepGProp.SurfaceProperties_s if face else BRepGProp.VolumeProperties_s)(s,p,1e-8)
 return [p.Mass(),*p.CentreOfMass().Coord()]
def save(s,dst):
 dst=str(dst)
 assert len(list(items(s,TopAbs_SOLID)))==1 and BRepCheck_Analyzer(s).IsValid(),dst
 w=STEPControl_Writer();w.Transfer(s,STEPControl_AsIs);assert w.Write(dst)==IFSelect_RetDone
 r=STEPControl_Reader();assert r.ReadFile(dst)==IFSelect_RetDone;r.TransferRoots();q=r.OneShape()
 assert len(list(items(q,TopAbs_SOLID)))==1 and BRepCheck_Analyzer(q).IsValid(),dst
 assert abs(props(q)[0]/props(s)[0]-1)<1e-4,dst
 print('valid',dst,props(q),flush=True)
 return q
def exterior():
 for fn,k in [('left',-1),('right',1)]:
  blank=loft(section(0),section(k*span))
  shell=installed(blank)
  save(shell,folder/(fn+'.step'))
  print([props(f,True) for f in items(shell,TopAbs_FACE)])
if __name__=='__main__':exterior()


