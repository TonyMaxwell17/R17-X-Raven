from pathlib import Path
import sys,csv
root=Path(__file__).resolve().parents[1];sys.path.insert(0,str(root.parent/'Modeling/.kernel'))
from OCP.STEPControl import STEPControl_Reader
from OCP.GProp import GProp_GProps
from OCP.BRepGProp import BRepGProp
r=STEPControl_Reader();r.ReadFile(str(root/'02_STEP/AG03_V3_EasyCoat_Surface.step'));r.TransferRoots();p=GProp_GProps();BRepGProp.SurfaceProperties_s(r.OneShape(),p,1e-9);I=p.MatrixOfInertia();c=p.CentreOfMass().Coord()
with (root/'05_Mass_and_CG/Covering.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow('Name Material Qty Area_mm2 ArealDensity_g_m2 Mass_g X_mm Y_mm Z_mm Ixx_gmm2 Iyy_gmm2 Izz_gmm2 Ixy_gmm2 Ixz_gmm2 Iyz_gmm2'.split());w.writerow(['AG03_V3_EasyCoat','Easy Coat',1,p.Mass(),60,p.Mass()*.00006,*c,*[I.Value(i,j)*.00006 for i,j in [(1,1),(2,2),(3,3),(1,2),(1,3),(2,3)]]])
