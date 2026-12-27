from pathlib import Path
import sys,math,xml.etree.ElementTree as ET,numpy as np
root=Path(__file__).resolve().parents[2]/"Modeling"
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
project=root.parent/'output/AG03_UNNC_retrim'; out=project/'02_STEP'; out.mkdir(exist_ok=True)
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

from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.STEPControl import STEPControl_ManifoldSolidBrep
import csv,struct,json
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.gp import gp_Trsf,gp_Ax1,gp_Dir
from OCP.TopAbs import TopAbs_FACE
from OCP.BRepGProp import BRepGProp
from OCP.Interface import Interface_Static
Interface_Static.SetCVal_s("write.step.schema","AP214IS")
ag,na=[np.loadtxt(root.parent/'AG03_V3/03_Airfoils'/n,skiprows=1) for n in ('AG03.dat','NACA0006.dat')]
assert len(na)==201
v2=root
b=(v2/'source.xfl').read_bytes()
g=np.array([struct.unpack_from('>dii24d',b,4242+212*j)[3:] for j in range(32)]).reshape(32,8,3)*1000
def compound(shapes):
 builder=BRep_Builder();q=TopoDS_Compound();builder.MakeCompound(q)
 for sh in shapes:builder.Add(q,sh)
 return q
def box(x,y,z,dx,dy,dz):return BRepPrimAPI_MakeBox(pt((x,y,z)),dx,dy,dz).Shape()
def common(a,b):return BRepAlgoAPI_Common(a,b).Shape()
def rotate(sh,ang):
 t=gp_Trsf();t.SetRotation(gp_Ax1(pt((0,0,0)),gp_Dir(0,1,0)),math.radians(ang));return BRepBuilderAPI_Transform(sh,t,True).Shape()
def section(p,y,ch,offset=0):
 a=np.c_[offset+ch*p[:,0],np.full(len(p),y),ch*p[:,1]]
 k=p[:,0].argmin();w=Wire()
 for e in (spline(a[:k+1]),spline(a[k:]),Edge(pt(a[-1]),pt(a[0])).Edge()):w.Add(e)
 return w.Wire()
def shifted(sh,x):
 t=gp_Trsf();t.SetTranslation(gp_Vec(x,0,0));return BRepBuilderAPI_Transform(sh,t,True).Shape()
wing0=prism(section(ag,-340,110),(0,680,0));wing=rotate(wing0,2)
tail=shifted(rotate(prism(section(na,-140,55,.3),(0,280,0)),-2),340)
fin0=loft([profile(np.c_[340.3+ch*na[:,0],ch*na[:,1],np.full(len(na),z)]) for ch,z in [(55,0),(50,100)]])
fin=cut(fin0,tail)
frames=[tuple(g[0,0])]+[poly(np.vstack([row,row[-2:0:-1]*[1,-1,1]])) for row in g[1:-1]]+[tuple(g[-1,0])]
body=loft(frames)
save(compound([wing,tail,fin0,body]),'AG03_V3_Aero_Envelope',4)
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.BRep import BRep_Tool
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_REVERSED
def integrate(sh,tol=.003):
 BRepMesh_IncrementalMesh(sh,tol,False,.07,True).Perform()
 e=TopExp_Explorer(sh,TopAbs_FACE);tris=[]
 while e.More():
  f=TopoDS.Face(e.Current());loc=TopLoc_Location();m=BRep_Tool.Triangulation_s(f,loc)
  pts=np.array([m.Node(i).Transformed(loc.Transformation()).Coord() for i in range(1,m.NbNodes()+1)])
  ids=np.array([m.Triangle(i).Get() for i in range(1,m.NbTriangles()+1)])-1
  tris.extend(pts[ids[:,::-1] if f.Orientation()==TopAbs_REVERSED else ids]);e.Next()
 a=np.asarray(tris);o=a.mean(axis=(0,1));a-=o
 weights=np.einsum('ij,ij->i',a[:,0],np.cross(a[:,1],a[:,2]))/6
 v=weights.sum();s=a.sum(axis=1);c=np.average(s,axis=0,weights=weights)/4
 moment=(np.einsum('n,ni,nj->ij',weights,s,s)+np.einsum('n,nki,nkj->ij',weights,a,a))/20-v*np.outer(c,c)
 return v,c+o,np.eye(3)*np.trace(moment)-moment
parts={};rows=[];props={}
def add(n,sh,stock,group,mat='Balsa'):
 n='AG03_V3_'+n;save(sh,n);parts[n]=sh
 v,ctr,I=integrate(sh);d=160 if mat=='Balsa' else 50;mass=v*d*1e-6
 rows.append([n,group,mat,stock,1,d,v,mass,*ctr,*[I[i,j]*d*1e-6 for i,j in [(0,0),(1,1),(2,2),(0,1),(0,2),(1,2)]]])
def segment(x1,x2,y,w):return rotate(common(wing0,box(x1,y,-15,x2-x1,w,30)),2)
for n,a,b1,t in [('LE',-1,3,3),('Spar',31,34,3),('TE',101,111,2)]:add(n,segment(a,b1,-340,680),t,'02_Main_Wing')
for i,y in enumerate([-339,-297,-255,-213,-171,-129,-87,-45,-6,6,45,87,129,171,213,255,297,339]):
 for n,a,b1 in [('Front',3,31),('Rear',34,101)]:add('Rib%02d_'%i+n,segment(a,b1,y-1,2),2,'02_Main_Wing')
add('Horizontal_Stabilizer',tail,5,'03_Horizontal_Stabilizer','MPP')
add('Vertical_Stabilizer',fin,5,'04_Vertical_Stabilizer','MPP')
# Inscribed faceted box. Use row 2/5 limiting widths and vertical elevations.
stations=[]
for row in g[1:-1]:
 x=row[0,0];half=min(row[2,1],row[5,1])*.96
 stations.append([x,half,row[5,2]+.05,row[2,2]-.05])
st=np.array(stations)
def limits(x):return [np.interp(x,st[:,0],st[:,i]) for i in (1,2,3)]
def board(a,b,kind):
 def frame(x):
  w,low,high=limits(x)
  if kind=='Floor': y0,y1,z0,z1=-w+1,w-1,low,low+1
  elif kind=='Deck': y0,y1,z0,z1=-w+1,w-1,high-1,high
  elif kind=='SideL': y0,y1,z0,z1=-w,-w+1,low,high
  elif kind=='SideR': y0,y1,z0,z1=w-1,w,low,high
  elif kind=='Tray':y0,y1,z0,z1=-w+1,w-1,low+1,low+3
  else:y0,y1,z0,z1=-w+1,w-1,low+1,high-1
  return poly([(x,y0,z0),(x,y1,z0),(x,y1,z1),(x,y0,z1)])
 return loft([frame(x) for x in [a,*st[(st[:,0]>a+.001)&(st[:,0]<b-.001),0],b]])
cfg=json.loads((v2/'fuselage.json').read_text());bulk=cfg['bulkheads'][:-1]+[400]
for kind in ['Floor','Deck','SideL','SideR']:
 sh=board(-141,402.99,kind)
 if kind.startswith('Side'):
  for a,b1 in [(-94,-64),(-52,-18),(123,169),(183,229),(243,289)]:
   vals=[limits(x) for x in [a,b1,*st[(st[:,0]>a)&(st[:,0]<b1),0]]];lo=max(v[1] for v in vals)+2; hi=min(v[2] for v in vals)-2
   if hi>lo+1:sh=cut(sh,box(a,-25,lo,b1-a,50,hi-lo))
 if kind=='Deck':sh=cut(sh,box(-137,-1.4,-40,30,2.8,80))
 add(kind,common(sh,body),1,'01_Fuselage')
for i,x in enumerate(bulk):add('Former%02d'%i,board(x,min(x+2,402.99),'Former'),2,'01_Fuselage')
add('Tray',board(-137,-110,'Tray'),2,'01_Fuselage')
# Saddles grow from deck stations and follow lower wing/tail envelope.
for n,a,b1,foil in [('WingSeat',6,98,wing),('TailSeat',342,393,tail)]:
 for j,sgn in enumerate([-1,1]):
  # Parallel vertical plates located inside the narrowest deck.
  seat=1 if n=='TailSeat' else 2
  yy=min(limits(x)[0] for x in np.linspace(a,b1,100))-1.05
  y=(yy-seat if sgn==1 else -yy)
  def frame(x):
   z=limits(x)[2];return poly([(x,y,z),(x,y+seat,z),(x,y+seat,8),(x,y,8)])
  blank=loft([frame(x) for x in [a,*st[(st[:,0]>a+.001)&(st[:,0]<b1-.001),0],b1]])
  split=solids(BRepAlgoAPI_Cut(blank,foil).Shape())
  def cz(sh):
   p=GProp_GProps();BRepGProp.VolumeProperties_s(sh,p);return p.CentreOfMass().Z()
  add(n+str(j),min(split,key=cz),seat,'05_Joints_and_Saddles')
# Carved nose and tail closures, each cut from a 5 mm foam blank along X.
for n,x,tip,nose in [('NoseClosure',-141,g[0,0],True),('TailClosure',402.99,g[-1,0],False)]:
 w,l,h=limits(x)
 rim=poly([(x,-w,l),(x,w,l),(x,w,h),(x,-w,h)])
 cap=loft([tuple(tip),rim] if nose else [rim,tuple(tip)])
 add(n,common(cap,body),5,'01_Fuselage','MPP')
fusel=[parts[r[0]] for r in rows if r[1] in ('01_Fuselage','05_Joints_and_Saddles')]
save(compound(fusel),'AG03_V3_Fuselage',len(fusel))
save(compound(parts.values()),'AG03_V3',len(parts))
def table(file,head,data):
 with file.open('w',newline='',encoding='utf-8-sig') as f:
  writer=csv.writer(f);writer.writerow(head.split());writer.writerows(data)
head='Name Group Material Stock_mm Qty Density_kg_m3 Volume_mm3 Mass_g X_mm Y_mm Z_mm Ixx_gmm2 Iyy_gmm2 Izz_gmm2 Ixy_gmm2 Ixz_gmm2 Iyz_gmm2'
table(project/'05_Mass_and_CG/Solid_BOM.csv',head,rows)
faces=[];e=TopExp_Explorer(wing,TopAbs_FACE)
while e.More():faces.append(e.Current());e.Next()
p=GProp_GProps();BRepGProp.SurfaceProperties_s(compound(faces),p,1e-9)
film=p.Mass()*.00006;fc=p.CentreOfMass().Coord()
def subtotal(rs):
 masses=np.array([r[7] for r in rs]);centers=np.array([r[8:11] for r in rs]);return [masses.sum(),*np.average(centers,axis=0,weights=masses)]
solid=subtotal(rows);total=solid[0]+film
table(project/'05_Mass_and_CG/Mass_CG.csv','Group Mass_g X_mm Y_mm Z_mm',[['Fuselage_with_seats',*subtotal([r for r in rows if r[1] in ('01_Fuselage','05_Joints_and_Saddles')])],['Wing_film_including_tips_and_TE',film,*fc],['Dry_total',total,*((np.array(solid[1:])*solid[0]+np.array(fc)*film)/total)],['Glue','TBD','','','']])
print(total,solid,film,fc);sys.exit(0)
cfd=body
for obj in [wing,tail,fin0]:cfd=BRepAlgoAPI_Fuse(cfd,obj).Shape()
save(cfd,'AG03_V3_CFD')





