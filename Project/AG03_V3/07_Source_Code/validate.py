from pathlib import Path
import sys,csv,hashlib,struct,math
import numpy as np
root=Path(__file__).resolve().parents[1];ws=root.parent;sys.path.insert(0,str(ws/'Modeling/.kernel'))
from OCP.STEPControl import STEPControl_Reader
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.IFSelect import IFSelect_RetDone
from OCP.XCAFDoc import XCAFDoc_DocumentTool as DT,XCAFDoc_ColorGen
from OCP.TDataStd import TDataStd_Name
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as E
from OCP.Quantity import Quantity_Color,Quantity_TOC_RGB
from OCP.TopLoc import TopLoc_Location
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE
from OCP.TopExp import TopExp_Explorer
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeVertex
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.Interface import Interface_Static
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.TopoDS import TopoDS
from OCP.BRep import BRep_Tool
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from PIL import Image,ImageDraw
out=root/'02_STEP';rep=root/'06_Aerodynamic_Validation';v2=Path.home()/'Documents/1/3'
def read(f):
 r=STEPControl_Reader();assert r.ReadFile(str(f))==IFSelect_RetDone;r.TransferRoots();return r.OneShape()
def entities(s,typ):
 e=TopExp_Explorer(s,typ)
 while e.More():yield e.Current();e.Next()
def write(f,headers,rows):
 with f.open('w',encoding='utf-8-sig',newline='') as dest:
  w=csv.writer(dest);w.writerow(headers);w.writerows(rows)
rows=list(csv.DictReader((root/'05_Mass_and_CG/Solid_BOM.csv').open(encoding='utf-8-sig')))
models={r['Name']:read(out/(r['Name']+'.step')) for r in rows}
def archive(rs,name,protocol):
 doc=TDocStd_Document(E('XmlXCAF'));st=DT.ShapeTool_s(doc.Main());ct=DT.ColorTool_s(doc.Main());top=st.NewShape();groups={}
 def label(l,n):TDataStd_Name.Set_s(l,E(n))
 label(top,name)
 for r in rs:
  group=r['Group'];n=r['Name']
  if group not in groups:
   groups[group]=st.NewShape();label(groups[group],group);label(st.AddComponent(top,groups[group],TopLoc_Location()),group)
  l=st.AddShape(models[n],False);label(l,n);label(st.AddComponent(groups[group],l,TopLoc_Location()),n)
  ct.SetColor(l,Quantity_Color(*((.85,.65,.42) if r['Material']=='Balsa' else (.67,.86,.96)),Quantity_TOC_RGB),XCAFDoc_ColorGen)
 if name=='AG03_V3':
  surface=read(out/'AG03_V3_EasyCoat_Surface.step');layer=st.NewShape();label(layer,'06_Covering');label(st.AddComponent(top,layer,TopLoc_Location()),'06_Covering')
  film=st.AddShape(surface,False);label(film,'AG03_V3_EasyCoat');label(st.AddComponent(layer,film,TopLoc_Location()),'AG03_V3_EasyCoat')
  ct.SetColor(film,Quantity_Color(.68,.84,.98,Quantity_TOC_RGB),XCAFDoc_ColorGen)
 st.UpdateAssemblies();writer=STEPCAFControl_Writer();Interface_Static.SetCVal_s('write.step.schema',protocol)
 assert writer.Transfer(doc)
 file=out/(name+('_AP242' if protocol=='AP242DIS' else '')+'.step')
 assert writer.Write(str(file))==IFSelect_RetDone
 s=read(file);assert len(list(entities(s,TopAbs_SOLID)))==len(rs) and BRepCheck_Analyzer(s).IsValid()
for protocol in ['AP214IS','AP242DIS']:archive(rows,'AG03_V3',protocol)
archive([r for r in rows if r['Group'] in ('01_Fuselage','05_Joints_and_Saddles')],'AG03_V3_Fuselage','AP214IS')
# Independently interrogate the STEP envelope at the requested chord fractions.
refs=list(entities(read(out/'AG03_V3_Aero_Envelope.step'),TopAbs_SOLID))
measurements=[];angles=np.deg2rad(2);c=np.cos(angles);s=np.sin(angles)
for key,pname,ch,idx in [('Main','AG03',110,0),('Horizontal','NACA0006',55,1),('FinTip','NACA0006',50,2)]:
 a=np.loadtxt(root/'03_Airfoils'/(pname+'.dat'),skiprows=1);k=a[:,0].argmin()
 for f in [.01,.1,.3,.5,.9,1]:
  for side,curve in [('Upper',a[:k+1][::-1]),('Lower',a[k:])]:
   h=ch*np.interp(f,curve[:,0],curve[:,1]);x=f*ch
   if idx==0:point=(x*c+h*s,62.1,-x*s+h*c)
   elif idx==1:x+=.3;point=(340+x*c-h*s,47.1,x*s+h*c)
   else:point=(340.3+x,h,100.)
   vert=BRepBuilderAPI_MakeVertex(gp_Pnt(*point)).Vertex()
   # Restrict to lateral skin (cap at fin tip would hide a profile error).
   distances=[]
   for face in entities(refs[idx],TopAbs_FACE):
    p=GProp_GProps();BRepGProp.SurfaceProperties_s(face,p)
    if idx==2 and abs(p.CentreOfMass().Z()-100)<.001:continue
    d=BRepExtrema_DistShapeShape(vert,face);distances.append(d.Value())
   measurements.append([key,f,side,*point,min(distances)])
write(rep/'Geometry_Comparison.csv',['Element','x_over_c','Surface','X_mm','Y_mm','Z_mm','Distance_to_STEP_mm'],measurements)
# R12 polylines for foam profile gauges; millimetre coordinates.
for name,ch in [('Horizontal_55',55),('Fin_root_55',55),('Fin_tip_50',50)]:
 a=np.loadtxt(root/'03_Airfoils/NACA0006.dat',skiprows=1)*ch
 data=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES','0','POLYLINE','8','PROFILE','66','1','70','1']
 for x,y in a:data+=['0','VERTEX','8','PROFILE','10',str(x),'20',str(y),'30','0']
 data+=['0','SEQEND','0','ENDSEC','0','EOF'];(root/'04_Manufacturing_DXF'/(name+'_gauge_mm.dxf')).write_text('\n'.join(data)+'\n')
# Triangulated views from validated geometry, keeping projection scales identical within each view.
mesh=[]
for r in rows:
 sh=models[r['Name']];BRepMesh_IncrementalMesh(sh,.05,False,.15,True).Perform()
 for f in entities(sh,TopAbs_FACE):
  loc=TopLoc_Location();m=BRep_Tool.Triangulation_s(TopoDS.Face(f),loc)
  pts=np.array([m.Node(i).Transformed(loc.Transformation()).Coord() for i in range(1,m.NbNodes()+1)])
  ids=np.array([m.Triangle(i).Get() for i in range(1,m.NbTriangles()+1)])-1
  mesh.append((r,pts[ids]))
for title,dx,dy in [('Isometric',[.78,-.62,0],[-.28,-.35,.89]),('Top',[0,1,0],[-1,0,0]),('Front',[0,1,0],[0,0,1]),('Side',[1,0,0],[0,0,1]),('Exploded',[.78,-.62,0],[-.28,-.35,.89])]:
 mat=np.array([dx,dy,np.cross(dx,dy)]).T;tri=[];colors=[]
 for r,t in mesh:
  exploded=np.array([0,0,0.])
  if title=='Exploded':
   group=r['Group'];n=r['Name']
   exploded[2]={'01_Fuselage':0,'02_Main_Wing':70,'03_Horizontal_Stabilizer':70,'04_Vertical_Stabilizer':110,'05_Joints_and_Saddles':30}[group]
   if group=='02_Main_Wing':exploded[0]=-25 if n.endswith('LE') else 25 if n.endswith('TE') else 0
   if 'Side' in n:exploded[1]=25 if n.endswith('R') else -25
  proj=(t+exploded)@mat;tri.extend(proj);colors.extend([np.array([205,160,98]) if r['Material']=='Balsa' else np.array([125,186,213])]*len(t))
 t=np.array(tri);z=t[:,:,2].mean(axis=1);n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);shade=.5+.48*np.abs(n@np.array([.2,.4,.895]))/np.maximum(1e-12,np.linalg.norm(n,axis=1))
 xy=t[:,:,:2]*[1,-1];lo=xy.min(axis=(0,1));hi=xy.max(axis=(0,1));scale=min(1150/(hi[0]-lo[0]),710/(hi[1]-lo[1]))
 xy=(xy-(hi+lo)/2)*scale+[600,400];im=Image.new('RGB',(1200,800),'white');draw=ImageDraw.Draw(im)
 for i in np.argsort(z):draw.polygon([tuple(p) for p in xy[i]],fill=tuple((colors[i]*shade[i]).astype(int)))
 im.save(root/'08_Preview'/(title+'.png'))
inventory=[]
for base in [ws/'Modeling',ws/'VSP6',ws/'Airfoil',ws/'Materials',ws/'ASTRA_SW_Rebuild',v2]:
 for f in sorted(base.rglob('*')):
  if f.is_file():inventory.append([str(f),f.stat().st_size,hashlib.file_digest(f.open('rb'),'sha256').hexdigest()])
write(rep/'Source_Inventory.csv',['Source','Bytes','SHA256'],inventory)


