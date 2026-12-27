from hull import *
from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
from OCP.gp import gp_Trsf,gp_Ax1,gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.Bnd import Bnd_Box
from OCP.BRepBndLib import BRepBndLib
def bounds(s):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b,False,False);return [*b.CornerMin().Coord(),*b.CornerMax().Coord()]
def surface(s):
 p=GProp_GProps();BRepGProp.SurfaceProperties_s(s,p,1e-7);return p.Mass()
for r in list(csv.reader(open('hull.csv')))[1:]:
 k=r[0];P[k]=read('parts/'+k+'.step');rows.append([k,r[1],*map(float,r[2:])])
for x,l,k in [(-31,59,'F'),(30,33,'A')]:
 for y,j in [(-11,'L'),(9,'R')]:add('Web'+k+j,box(x,y,-26.5,l,2,18),'Birch')
 add('Pan'+k,box(x,-9,-26.5,l,18,2),'Birch')
rot=gp_Trsf();rot.SetRotation(gp_Ax1(gp_Pnt(0,0,0),gp_Dir(0,1,0)),np.deg2rad(3))
tool=BRepBuilderAPI_Transform(box(28,-49,-10,3.2,98,25),rot,True).Shape()
bridge=[]
for r in list(csv.reader(open('wing/bom.csv')))[1:]:
 k=r[0]
 if k.startswith('Film'):
  s=read('wing/'+('left' if k[-1]=='L' else 'right')+'.step')
  sh=max(items(s,TopAbs_FACE),key=surface);export('parts/'+k+'.step',[sh])
  rows.append([k,'Film',*map(float,r[1:])]);continue
 s=read('wing/parts/'+k+'.step')
 if k.endswith('Spar'):
  part=BRepAlgoAPI_Common(s,tool).Shape();bridge.append(solids(part)[0]);add(k,cut(s,tool))
 else:
  P[k]=s;rows.append([k,'Balsa',*map(float,r[1:])])
add('Joiner',BRepAlgoAPI_Fuse(*bridge).Shape(),'Birch')
with open('structure.csv','w',newline='') as file:
 w=csv.writer(file);w.writerow('id material g x y z mm3'.split());w.writerows(rows)
with open('native/list.csv','w',newline='') as file:
 w=csv.writer(file)
 for k,mat,m,x,y,z,v in rows:
  p='parts/'+k+'.step'
  if not Path(p).exists():p='wing/'+p
  b=bounds(P[k]) if v else [0]*6
  isbox=int(v>0 and abs(v-np.prod(np.subtract(b[3:],b[:3])))<.002)
  w.writerow([k,mat,round(m,7),round(v,5),p,isbox,*[round(j,5) for j in b]])
extras=[['Hook','Estimate',1,-45,0,-30,0],['AdhesiveWing','Allowance',.5,40,0,1,0],['AdhesiveHull','Allowance',.65,50,0,-15,0],['AdhesiveTail','Allowance',.12,390,0,0,0],['Bands','Allowance',.3,-93,0,-17,0],['ID','Allowance',.05,40,0,3,0]]
with open('dry.csv','w',newline='') as file:
 w=csv.writer(file);w.writerow('id material g x y z mm3'.split());w.writerows(rows+extras)
for rr in [rows,rows+extras]:
 a=np.array([r[2:6] for r in rr]);print('MASS',a[:,0].sum(),a[:,0]@a[:,1:]/a[:,0].sum(),len(rr))
export('AG03_R11_structure.step',P.values())
q=read('AG03_R11_structure.step')
print('READBACK',len(solids(q)),bounds(q),BRepCheck_Analyzer(q).IsValid())
export('AG03_R11_outer.step',[p for k,p in P.items() if not k.startswith(('WR_','WL_')) and k!='Joiner']+[read('wing/'+n+'.step') for n in ('left','right')])
