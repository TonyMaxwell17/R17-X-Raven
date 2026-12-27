from pathlib import Path
import sys,csv,numpy as np
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root.parent/'Modeling/.kernel'))
from OCP.STEPControl import STEPControl_Reader,STEPControl_Writer,STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID,TopAbs_FACE
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common,BRepAlgoAPI_Cut
from OCP.BRepExtrema import BRepExtrema_DistShapeShape
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
rep=root/'06_Aerodynamic_Validation';out=root/'02_STEP'
def read(n):
 r=STEPControl_Reader();assert r.ReadFile(str(out/(n+'.step')))==IFSelect_RetDone;r.TransferRoots();return r.OneShape()
def entities(s,t):
 e=TopExp_Explorer(s,t)
 while e.More():yield e.Current();e.Next()
def bounds(s):
 b=Bnd_Box();BRepBndLib.Add_s(s,b);return b
def area(s):
 p=GProp_GProps();BRepGProp.SurfaceProperties_s(s,p);return p.Mass()
def vol(s):
 p=GProp_GProps();BRepGProp.VolumeProperties_s(s,p);return p.Mass()
def faces(s):return [(f,bounds(f)) for f in entities(s,TopAbs_FACE)]
def contacts(a,b):
 return sum(area(BRepAlgoAPI_Common(x,y).Shape()) for x,i in faces(a) for y,j in faces(b) if not i.IsOut(j))
ref=list(entities(read('AG03_V3_Aero_Envelope'),TopAbs_SOLID));rows=list(csv.DictReader((root/'05_Mass_and_CG/Solid_BOM.csv').open(encoding='utf-8-sig')))
parts={r['Name'][8:]:read(r['Name']) for r in rows}
with (rep/'Joint_Check.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['A','B','Minimum_gap_mm','Coincident_face_area_mm2'])
 for x,y in [('Horizontal_Stabilizer','Vertical_Stabilizer'),('Horizontal_Stabilizer','TailSeat0'),('Horizontal_Stabilizer','TailSeat1'),('TailSeat0','Deck'),('TailSeat1','Deck'),('WingSeat0','Deck'),('WingSeat1','Deck'),('WingSeat0','Spar'),('WingSeat1','Spar'),('Spar','Rib08_Front'),('Former05','SideL')]:
  a,b=parts[x],parts[y];w.writerow([x,y,BRepExtrema_DistShapeShape(a,b).Value(),contacts(a,b)]);f.flush()
with (rep/'Body_Envelope_Check.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['Component','Outside_reference_mm3'])
 for r in rows:
  if r['Group'] in ('01_Fuselage','05_Joints_and_Saddles'):
   sh=parts[r['Name'][8:]];w.writerow([r['Name'],vol(BRepAlgoAPI_Cut(sh,ref[-1]).Shape())]);f.flush()
# Surface-only STEP; each face is a separate sheet and contributes area only.
sh=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(sh)
for face in entities(ref[0],TopAbs_FACE):builder.Add(sh,face)
writer=STEPControl_Writer();writer.Transfer(sh,STEPControl_AsIs)
file=out/'AG03_V3_EasyCoat_Surface.step';assert writer.Write(str(file))==IFSelect_RetDone
rshape=read(file.stem);assert len(list(entities(rshape,TopAbs_SOLID)))==0
print('Covering faces',len(list(entities(rshape,TopAbs_FACE))),'area',area(rshape))

