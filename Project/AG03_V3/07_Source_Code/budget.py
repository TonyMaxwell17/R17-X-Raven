from pathlib import Path
import csv,sys,math,struct,hashlib
import numpy as np
from pypdf import PdfReader
root=Path(__file__).resolve().parents[1];ws=root.parent;rep=root/'06_Aerodynamic_Validation';v2=Path.home()/'Documents/1/3'
def read(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
def tab(f,headers,data):
 with f.open('w',newline='',encoding='utf-8-sig') as dest:
  w=csv.writer(dest);w.writerow(headers);w.writerows(data)
pdf=next((ws/'Materials').glob('*sheet 04*'));(rep/'Course_Materials.txt').write_text('\n'.join(p.extract_text() for p in PdfReader(pdf).pages),encoding='utf-8')
old=read(v2/'bom.csv');oldfus=set(x[3:] for x in (v2/'fuselage_parts.txt').read_text().split());of=[r for r in old if r['name'] in oldfus]
om=sum(float(r['grams']) for r in of);ox=sum(float(r['grams'])*float(r['x_mm']) for r in of)/om
mass=read(root/'05_Mass_and_CG/Mass_CG.csv');f,t=mass[0],mass[2];np0=61.656
comparisons=[['Dry_mass_g',22.468,float(t['Mass_g'])],['Dry_XCG_mm',105.08,float(t['X_mm'])],['Fuselage_mass_g',om,float(f['Mass_g'])],['Fuselage_XCG_mm',ox,float(f['X_mm'])]]
tab(root/'05_Mass_and_CG/V2_V3.csv',['Measure','V2','V3','Delta'],[v+[v[2]-v[1]] for v in comparisons])
a=np.loadtxt(root/'03_Airfoils/NACA0006.dat',skiprows=1);area=abs(np.sum(a[:,0]*np.roll(a[:,1],-1)-a[:,1]*np.roll(a[:,0],-1)))/2
g=np.loadtxt(v2/'stations.csv',delimiter=',',skiprows=1).reshape(-1,8,3)
geom=[('Wing_area_mm2',74800),('Wing_AR',680**2/74800),('MAC_mm',110),('Wing_incidence_deg',2),('Tail_incidence_deg',-2),('Decalage_deg',4),('Horizontal_area_mm2',15400),('Fin_projected_mm2_untrimmed',5250),('Body_max_width_mm',2*g[:,:,1].max()),('Body_max_height_mm',np.ptp(g[:,:,2],axis=1).max()),('Horizontal_section_polygon_mm2',area*55**2),('Horizontal_polygon_volume_mm3',area*55**2*280),('Fin_untrimmed_integral_mm3',area*100*(55**2+55*50+50**2)/3),('Horizontal_TE_mm',55*(a[0,1]-a[-1,1])),('Horizontal_max_point_thickness_mm',55*np.ptp(a[:,1])),('Horizontal_quarter_chord_arm_mm',340.3+55/4-110/4),('Vh_quarter_chord',15400*(340.3+55/4-110/4)/74800/110),('Vv_quarter_chord',5250*(340.3+(2/3*55*(1+50/55+(50/55)**2)/(1+50/55))/4-110/4)/74800/680),('Historical_XFL_NP_mm',np0),('Historical_XFL_Cm',.000113),('Indicative_SM_using_historical_NP',(np0-float(t['X_mm']))/110)]
tab(rep/'Design_Parameters.csv',['Parameter','Value'],geom)
# Unfold the outer faces of the two side sheets about vertical bend axes.
st=np.array([[r[0,0],min(r[2,1],r[5,1])*.96,r[5,2]+.05,r[2,2]-.05] for r in g[1:-1]])
xs=np.array(sorted(set([-141.,402.99]+[float(x) for x in st[:,0] if -140.999<x<402.989])))
def vals(x):return np.array([np.interp(x,st[:,0],st[:,j]) for j in (1,2,3)])
ww=np.array([vals(x) for x in xs]);dist=np.r_[0,np.cumsum(np.hypot(np.diff(xs),np.diff(ww[:,0])))]
out=[]
def loop(points):
 out.extend(['0','POLYLINE','8','CUT','66','1','70','1'])
 for x,y in points:out.extend(['0','VERTEX','8','CUT','10',str(x),'20',str(y),'30','0'])
 out.extend(['0','SEQEND'])
for offset in [0,36]:
 loop(list(zip(dist,ww[:,1]+offset))+list(zip(dist[::-1],ww[::-1,2]+offset)))
 for x,y in [(-94,-64),(-52,-18),(123,169),(183,229),(243,289)]:
  vals0=[vals(k) for k in [x,y,*xs[(xs>x)&(xs<y)]]];lo=max(v[1] for v in vals0)+2;hi=min(v[2] for v in vals0)-2
  if hi>lo+1:
   l,r=np.interp([x,y],xs,dist);loop([(l,lo+offset),(r,lo+offset),(r,hi+offset),(l,hi+offset)])
(root/'04_Manufacturing_DXF/SidePair_unfolded_mm.dxf').write_text('\n'.join(['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES',*out,'0','ENDSEC','0','EOF'])+'\n')
print(comparisons,geom[-1])
