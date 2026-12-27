"""Reconcile each STEP solid with the SW audit and compute oriented stock demand in mm.
No source scripts executed. Use Python 3.12 with numpy and OCP from Modeling/.kernel.
"""
from pathlib import Path
from math import sin,cos,radians,atan2,degrees
import sys, csv,hashlib,json
D=Path(__file__).resolve().parent
P=D.parents[2]
R=D.parent/'inputs/output/R17_Raven_Reconcile_20261226_221500'
C=R/'03_CAD_R17_R4_1'
sys.path.insert(0,str(P/'Modeling/.kernel'))
import numpy as np
import OCP
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.gp import gp_Pln,gp_Dir,gp_Pnt
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.TopAbs import TopAbs_FACE
from OCP.gp import gp_Trsf
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepBndLib import BRepBndLib
from OCP.BRepGProp import BRepGProp
from OCP.Bnd import Bnd_Box
from OCP.GProp import GProp_GProps

def readcsv(f):
    with f.open(encoding='utf-8-sig') as h: return list(csv.DictReader(h))
def writecsv(name,rows):
    with (D/name).open('w',encoding='utf-8-sig',newline='') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def rot(axis,a):
    i=(axis+1)%3;j=(axis+2)%3
    c,s=cos(radians(a)),sin(radians(a))
    r=np.eye(3);r[i,i]=r[j,j]=c;r[j,i]=s;r[i,j]=-s
    return r
def bounds(s,R=np.eye(3)):
    t=gp_Trsf();t.SetValues(*np.c_[R,[0,0,0]].ravel())
    a=BRepBuilderAPI_Transform(s,t,True).Shape()
    b=Bnd_Box();BRepBndLib.AddOptimal_s(a,b,False,False)
    return np.subtract(b.CornerMax().Coord(),b.CornerMin().Coord())
def basis(name):
    # local rows are length (grain), width and sheet-normal axes, sign irrelevant
    x,y,z=np.eye(3)
    sign=1 if 'R' in name else -1
    wing=rot(0,-3*sign)@rot(1,-2)
    if name.endswith('_TE') or name.endswith('_LE'):
        # Sight down the swept edge axis between root and tip. Adjust for TE washout rise.
        te=name.endswith('_TE')
        sweep=degrees(atan2((-31.5 if te else 13.5),420))
        return (rot(2,sign*sweep)@rot(0,sign*(-0.46 if te else 0))@wing)[[1,0,2]]
    if name.endswith('_Spar') or name.startswith('Doubler'):return wing[[1,2,0]]
    if name.startswith('Joiner'):return rot(1,-2)[[1,2,0]]
    if name.startswith('Pad'):return np.array([y,x,z])
    if name.startswith('ShoeCap'):return rot(1,-7.59)
    if name.startswith('Shoe'):return np.array([x,z,y])
    if name.startswith('Side') or name=='BoomGusset' or name.startswith('Seat') or name=='Saddle':return np.array([x,z,y])
    if name.startswith('Lap'):return np.array([x,z,y])
    if name=='FinKey' or name=='Fin':return np.array([z,x,y])
    if name.startswith(('DriveFrame','Frame')) or name in ('End','KeyWeb','TailWeb'):return np.array([y,z,x])
    if name=='TailSpar':return rot(1,-2)[[1,2,0]]
    if name=='Stab':return rot(1,-2)[[1,0,2]]
    if name.startswith('Bow'):
        dz,dx={'Bow0':(-6,14),'Bow1':(4,10),'Bow2':(6,48)}[name]
        return rot(1,degrees(atan2(dz,dx)))
    if '_Rib' in name:return rot(1,-2)[[0,2,1]]
    return np.eye(3)
def main():
    rd=STEPControl_Reader()
    assert rd.ReadFile(str(C/'R17_FINAL.step'))==IFSelect_RetDone
    assert rd.TransferRoots()>0
    exp=TopExp_Explorer(rd.OneShape(),TopAbs_SOLID)
    sw={d['id']:d for d in readcsv(C/'sw_parts_audit.csv') if d['material']!='Film'}
    rows=[];seen=set()
    while exp.More():
        s=exp.Current();exp.Next()
        g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g,1e-7)
        xyz=np.array(g.CentreOfMass().Coord())
        e={k:np.linalg.norm(xyz-[float(d['c'+i+'_mm']) for i in 'xyz']) for k,d in sw.items()}
        k=min(e,key=e.get);d=sw[k]
        assert k not in seen and e[k]<0.2,(k,e[k])
        seen.add(k)
        v=g.Mass();dv_pct=100*(v/float(d['vol_mm3'])-1)
        assert abs(dv_pct)<1,(k,dv_pct)
        r=basis(k)
        a,b,t=bounds(s,r)
        rows.append(dict(id=k,stock_material=d['material'],volume_step_mm3=round(v,6),
                     dV_pct=round(dv_pct,6),dCG_norm_mm=round(e[k],6),
                     U_mm=round(a,5),V_mm=round(b,5),T_mm=round(t,5),
                     axes_UVT_CAD=json.dumps(r.round(8).tolist(),separators=(',',':'))))
    assert set(sw)==seen
    exp=TopExp_Explorer(rd.OneShape(),TopAbs_FACE,TopAbs_SOLID)
    film=TopoDS_Compound();builder=BRep_Builder();builder.MakeCompound(film)
    count=0
    while exp.More():
        builder.Add(film,exp.Current());exp.Next();count+=1
    gp=GProp_GProps();BRepGProp.SurfaceProperties_s(film,gp,1e-7)
    sw_area=sum(float(d['area_mm2']) for d in readcsv(C/'sw_parts_audit.csv') if d['material']=='Film')
    assert abs(gp.Mass()/sw_area-1)<0.002,(gp.Mass(),sw_area)
    print('Film only',count,'faces, area STEP/SW',gp.Mass(),sw_area)
    sections=[]
    for sign,side in [(1,'R'),(-1,'L')]:
        for region,ys in [('in',np.linspace(0.05,164.72,14)),('out',np.linspace(164.82,419.37,20))]:
            for y in ys:
                plane=gp_Pln(gp_Pnt(0,sign*y,0),gp_Dir(0,1,0))
                section=BRepAlgoAPI_Section(film,plane)
                assert section.IsDone()
                a=GProp_GProps();BRepGProp.LinearProperties_s(section.Shape(),a,True)
                assert 200<a.Mass()<320,(side,y,a.Mass())
                sections.append(dict(id='Film'+side+'_'+region,y_CAD_mm=round(sign*y,5),wrap_mm=round(a.Mass(),5)))
    writecsv('film_sections.csv',sections)
    rows.sort(key=lambda d:d['id'])
    writecsv('STEP_extents.csv',rows)
    print('OCP',OCP.__version__,'matched',len(rows),'solids, max centroid deviation mm',max(d['dCG_norm_mm'] for d in rows))
    for d in rows:print(d['id'],d['U_mm'],d['V_mm'],d['T_mm'])
if __name__=='__main__':main()



