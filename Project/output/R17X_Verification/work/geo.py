import sys,os,json,itertools
from pathlib import Path
import numpy as np,pandas as pd
from scipy.spatial import ConvexHull
from scipy.spatial.transform import Rotation
p=Path(os.environ["REC"])
c=p/'03_CAD_R17_R4_1'
sys.path.insert(0,str(p.parent/'R17_RANS_20261226_113500/tools/gmsh_sdk/gmsh-4.13.1-Windows64-sdk/lib'))
import gmsh as g
g.initialize(['gmsh','-nopopup'],readConfigFiles=False)
g.option.setNumber('General.Terminal',0)
g.option.setNumber("Geometry.OCCBoundsUseStl",1)
mo=g.model; o=mo.occ
o.importShapes(str(c/'R17_FINAL.step'),highestDimOnly=False)
o.synchronize()
print("OCC entities", [len(mo.getEntities(d)) for d in range(4)])
solids=mo.getEntities(3)
other=set(mo.getEntities(2))-set(mo.getBoundary(solids,combined=False,oriented=False))
print("independent faces",len(other),"sum area",sum(o.getMass(*e) for e in other))
print("OCC total volume",sum(o.getMass(*e) for e in solids))
sw=pd.read_csv(c/'sw_parts_audit.csv')
print("SW vol",sw.vol_mm3.sum(),"vol-refs",sw.query("material!='Reference'").vol_mm3.sum(), "histogram",sw.groupby('material').mass_g.agg(['count','sum']))
print("independent faces by position",[(round(o.getMass(*e),1),np.round(o.getCenterOfMass(*e),2)) for e in sorted(other,key=lambda e:-o.getMass(*e))[:5]])
raw=pd.read_csv(c/'sw_pts_raw.csv')
print('SW points',len(raw),raw.id.nunique(),'missing',set(sw.id)-set(raw.id))
P=raw[['x','y','z']].values
def R(a):return Rotation.from_euler('xyz',a,degrees=True).as_matrix()
box=np.array([700.,700.,250.])
ver=json.loads((c/'cad_r4_1_verification.json').read_text())
a=ver['cad_box_17_3']['ang']
t=np.array(ver['cad_box_17_3']['t'])
def brief(p,ang,trans=None,ids=None):
 q=p@R(ang).T
 if trans is None:trans=(box-q.min(0)-q.max(0))*.5
 q+=trans
 print("ang",np.round(ang,5),"widths",np.round(np.ptp(q,axis=0),5),"lower/upper",q.min(0).round(4),(box-q.max(0)).round(4),"trans",np.round(trans,3))
 if ids is not None:
  for j in np.r_[q.argmin(0),q.argmax(0)]: print(ids[j],np.round(p[j],2),np.round(q[j],2))
 return q-box/2
print("SW envelope + GAP")
for A in [[0,0,0],[0,0,45],[-13.4,.8,44.8],[-13,1,45],a]:
 brief(P,A,ids=raw.id if A==a else None)
print("OCC point check")
pts=[]
for d,j in mo.getEntities(1):
 lo,hi=mo.getParametrizationBounds(1,j)
 pts.append(mo.getValue(1,j,np.linspace(lo[0],hi[0],101 if mo.getType(1,j)!='Line' else 2)).reshape(-1,3))
pts=np.concatenate(pts)
print(len(pts),np.ptp(pts,0))
brief(pts,a,t)
np.save('work/occ_edges.npy',pts)
print("OCC triangulated bounds rotated")
for ax,ang in zip(np.eye(3).tolist(),a):
 o.rotate(solids+list(other),0.,0.,0.,*ax,np.deg2rad(ang))
o.synchronize()
print('bounds',np.array(mo.getBoundingBox(-1,-1)).reshape(-1,3)+t)
g.finalize()
def robust(ps,A,T,deg,n):
 q=ps@R(A).T+T-box/2
 q=q[ConvexHull(q).vertices]
 r=np.linalg.norm(q,axis=1).max()
 ar=np.linspace(-deg,deg,n)
 extreme=np.zeros(3)
 for b in ar:
  D=R(np.array([[b,v,w] for v in ar for w in ar]))
  extreme=np.maximum(extreme,np.abs(q@D.transpose(0,2,1)).max((0,1)))
 discrete=box/2-extreme
 stack=2.75+np.ptp(ps[:,1])/2*np.deg2rad(.25)+4
 bound=r*3*np.deg2rad(deg)/(n-1)
 print('robust',n,deg,'gaps',discrete,'r',r,'stack',stack,'grid',bound,'net',discrete.min()-stack-bound)
for deg in [.5,1.]:
 robust(P,a,t,deg,17)
allp=np.vstack((P,pts))
h=allp[ConvexHull(allp).vertices]
np.save('work/hull.npy',h)
print("combined",len(h))
for deg in [.5,1.]:
 robust(h,a,t,deg,33)
bm=pd.read_csv(c/'r4_1_corrected_bom.csv')
m=bm.mass_g
print('BOM',m.sum(),np.average(bm.iloc[:,2:5],weights=m,axis=0))
print('wing area, AR, m/S g/dm2,CLneeded',.33*.15+.51*(.15+.105)/2,.84**2/.114525,m.sum()/11.4525,m.sum()*.00981/(.5*1.225*16*.114525))
m0=m[:-1].sum();xbar=np.average(bm.x_mm[:-1],weights=m[:-1]);print("unballasted,ballast",m0,xbar,[m0*(xbar-x)/(248+x) for x in (45.75,46.25,46.50)])
print('matrix',np.array([.25,.15,.20,.15,.15,.10])@np.array([[2,2,3.5,3.2,4.4,4.8],[2,1,4.7,3,3.3,4],[2,2,3,3.5,3.8,4.2],[3,2,4.2,3.4,3,4.5],[4,3,4.7,3.7,4,4.6],[4,3,4.5,4,3.5,5]]))

