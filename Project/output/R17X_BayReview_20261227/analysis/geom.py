from pathlib import Path
import numpy as np,pandas as pd
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
from scipy.optimize import linear_sum_assignment
import itertools,json,hashlib,sys
from OCP.STEPControl import STEPControl_Reader,STEPControl_Writer,STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE,TopAbs_EDGE
from OCP.TopoDS import TopoDS,TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.GeomAbs import GeomAbs_Line
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut,BRepAlgoAPI_Section
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Pln,gp_Trsf,gp_Vec,gp_Ax1
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
out=Path(__file__).resolve().parent; D=out.parent; A=D/'cad/A'
C=D/'inputs/output/R17_Raven_Reconcile_20261226_221500/03_CAD_R17_R4_1'
sw=pd.read_csv(C/'sw_parts_audit.csv').set_index('id')
def read(fp):
 r=STEPControl_Reader();assert r.ReadFile(str(fp))==IFSelect_RetDone and r.TransferRoots()>0
 return r.OneShape()
def compound(a):
 b=BRep_Builder();c=TopoDS_Compound();b.MakeCompound(c)
 for sh in a:b.Add(c,sh)
 return c
def write(fp,a):
 w=STEPControl_Writer();assert w.Transfer(compound(a),STEPControl_AsIs)==IFSelect_RetDone
 assert w.Write(str(fp))==IFSelect_RetDone
def sub(s,t,exclude=None):
 it=TopExp_Explorer(s,t) if exclude is None else TopExp_Explorer(s,t,exclude)
 while it.More():yield it.Current();it.Next()
def props(s,surf=False):
 g=GProp_GProps()
 if surf:BRepGProp.SurfaceProperties_s(s,g,1e-9)
 else:BRepGProp.VolumeProperties_s(s,g,1e-9)
 v=g.Mass(); xyz=np.array(g.CentreOfMass().Coord()); M=g.MatrixOfInertia()
 return v,xyz,np.array([[M.Value(i,j) for j in (1,2,3)] for i in (1,2,3)])/v if v else np.zeros((3,3))
def bounds(s):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b,False,False);return np.array(b.CornerMin().Coord()+b.CornerMax().Coord())
def box(x,u,y,v,z,w):return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),u-x,v-y,w-z).Shape()
def cyl(x,y,z,h,r):return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(x,y,z),gp_Dir(0,0,1)),r,h).Shape()
def dz(s,h):
 t=gp_Trsf();t.SetTranslation(gp_Vec(0,0,h));return BRepBuilderAPI_Transform(s,t,True).Shape()
def dist(a,b):
 d=BRepExtrema_DistShapeShape(a,b);assert d.IsDone();return d.Value()
def common(a,b):
 op=BRepAlgoAPI_Common(a,b);assert op.IsDone();return sum(abs(props(s)[0]) for s in sub(op.Shape(),TopAbs_SOLID))
def cut(a,b):
 op=BRepAlgoAPI_Cut(a,b);assert op.IsDone();return op.Shape()
def edges(s):
 seen=set()
 for e in sub(s,TopAbs_EDGE):
  if e in seen:continue
  seen.add(e);a=BRepAdaptor_Curve(TopoDS.Edge(e))
  yield np.array([a.Value(t).Coord() for t in np.linspace(a.FirstParameter(),a.LastParameter(),2 if a.GetType()==GeomAbs_Line else 101)])
def match(s):
 solids=list(sub(s,TopAbs_SOLID));xyz=[props(i)[:2] for i in solids];t=sw.loc[sw.vol_mm3>0]
 cost=np.linalg.norm(np.vstack([a[1] for a in xyz])[:,None,:]-t[['cx_mm','cy_mm','cz_mm']].values[None,:,:],axis=2)
 i,j=linear_sum_assignment(cost)
 assert len(i)==len(solids) and cost[i,j].max()<0.1,(len(i),cost[i,j].max())
 return {t.index[b]:solids[a] for a,b in zip(i,j)}
def geomcheck():
 f=pd.read_csv(A/'reopen.csv').set_index('id').sort_index()
 assert len(f)==81 and set(f.index)==set(sw.index)
 for k in ('source','before_save','post_export'):
  b=pd.read_csv(A/(k+'.csv')).set_index('id').sort_index()
  assert b.index.equals(f.index) and np.allclose(b.iloc[:,1:],f.iloc[:,1:],atol=1e-8,rtol=1e-9)
 print('native invariance',np.max(abs(sw.sort_index().vol_mm3-f.volume_mm3)))
 for name in ('R17_Body','R17_FINAL'):
  old,new=[read(path/(name+'.step')) for path in [C,A]]
  orig,copy=match(old),match(new)
  assert orig.keys()==copy.keys()
  rows=[]
  for id,u in copy.items():
   v,c,_=props(u); vo,co,_=props(orig[id])
   rows.append([id,v,v-vo,v-f.loc[id].volume_mm3,np.linalg.norm(c-co),np.linalg.norm(c-f.loc[id,['x_mm','y_mm','z_mm']].values.astype(float)),*bounds(u)])
  r=pd.DataFrame(rows,columns='id V dV_originalSTEP dV_SW dCG_originalSTEP dCG_SW x0 y0 z0 x1 y1 z1'.split())
  r.to_csv(out/(name+'_audit.csv'),index=False)
  print(name,len(rows),r.iloc[:,2:6].abs().max())
  assert (r.dV_originalSTEP.abs()<1e-4).all() and r.dCG_originalSTEP.max()<1e-5
  if name=='R17_Body':
   sec=[]
   for id,u in copy.items():
    op=BRepAlgoAPI_Section(u,gp_Pln(gp_Pnt(-248,0,0),gp_Dir(1,0,0)));op.Build()
    for i,pts in enumerate(edges(op.Shape())):
     for p in pts:sec.append([id,i,*p])
   pd.DataFrame(sec,columns='id edge x y z'.split()).to_csv(out/'section_x248.csv',index=False)
   continue
  fr=[]
  for z in [old,new]:
   fr.append(sorted([[a,*c] for a,c,_ in [props(face,True) for face in sub(z,TopAbs_FACE,TopAbs_SOLID)]],key=lambda a:a[2]))
  assert np.allclose(*fr,atol=1e-7) and len(fr[1])==4
  pd.DataFrame(fr[1],columns='area x y z'.split()).to_csv(out/'films.csv',index=False)
  # compare STEP edge samples without relying on a common ordering
  from scipy.spatial import cKDTree
  ep=list(edges(new));p=np.vstack(ep);o=np.vstack(list(edges(old)))
  err=max(cKDTree(a).query(b)[0].max() for a,b in ((p,o),(o,p)))
  print('edge samples',len(p),'bidirectional nearest max',err);assert err<1e-5
  raw=pd.read_csv(C/'sw_pts_raw.csv')
  print(len(raw),len(set(raw.id)),set(sw.index)-set(raw.id))
  np.savez_compressed(out/'lines.npz',p=p,n=np.array(list(map(len,ep))))
  pack(np.vstack([p,raw[['x','y','z']].values]))
def R(a):return Rotation.from_euler('xyz',a,degrees=True).as_matrix()
def pack(points):
 p=points[ConvexHull(points).vertices]; size=np.array([700.,700.,250.]); rows=[]; poses=[]
 for ang in [[0,0,45],[-12.8,0,45]]:
  raw=p@R(ang).T;t=(size-raw.max(0)-raw.min(0))/2;q=raw+t-size/2
  r=np.linalg.norm(q,axis=1).max();gap=size/2-np.abs(q).max(0)
  poses.append(dict(angle=ang,R=R(ang).tolist(),translation=t.tolist(),radius=r,extent=np.ptp(q,axis=0).tolist(),gap=gap.tolist()))
  for d in [.5,1.]:
   grid=np.array(list(itertools.product(np.linspace(-d,d,17),repeat=3)))
   g=[]
   for chunk in np.array_split(grid,17):
    a=q@R(chunk).transpose(0,2,1);g.extend(np.hstack([size/2+a.min(1),size/2-a.max(1)]))
   g=np.array(g);k=np.unravel_index(g.argmin(),g.shape)
   stack=2.75+420*np.deg2rad(.25)+4;guard=3*r*np.deg2rad(d)/16
   rows.append([*ang,d,len(g),*g.min(0),*grid[k[0]],k[1],g.min(),stack,guard,g.min()-stack-guard])
   print(rows[-1])
   pd.DataFrame(np.c_[grid,g],columns='dx dy dz xlo ylo zlo xhi yhi zhi'.split()).to_csv(out/('grid_%g_%g.csv'%(ang[0],d)),index=False)
 print(poses);(out/'pose.json').write_text(json.dumps(poses,indent=2))
 pd.DataFrame(rows,columns='roll pitch yaw delta n xlo ylo zlo xhi yhi zhi wx wy wz face min allowance guard residual'.split()).to_csv(out/'packing.csv',index=False)
if __name__=='__main__':geomcheck()

