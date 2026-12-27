"""Design demands only. N mm MPa. Source geometry at x=-248, material moduli cancel in ratios."""
from pathlib import Path
import numpy as np, pandas as pd, math
p=Path(__file__).resolve().parent;D=p.parent
sec=pd.read_csv(p/'section_x248.csv')
def section(key,names):
 a=[]
 for k in names:
  d=sec[sec.id==k]; w,h=np.ptp(d.y),np.ptp(d.z)
  a.append((w,h,(d.y.max()+d.y.min())/2,(d.z.max()+d.z.min())/2))
 A=sum(w*h for w,h,y,z in a);zc=sum(w*h*z for w,h,y,z in a)/A
 Iy=sum(w*h*(h*h/12+(z-zc)**2) for w,h,y,z in a)
 Iz=sum(w*h*(w*w/12+y*y) for w,h,y,z in a)
 J=4*(17*18.5)**2/(17+2*18.5+17/2) if key=='A' else (17*2**3+2*19)/3
 return [key,A,zc,Iy,Iz,Iy/max(-6-zc,26+zc),Iz/9,J]
names=['SideL','SideR','Belly','BalanceBed']
result=pd.DataFrame([section('A',names+['DeckSeal']),section('B',names)],columns='key A_mm2 zbar_mm Iy_mm4 Iz_mm4 Wy_min_mm3 Wz_mm3 J_approx_mm4'.split()).set_index('key')
print(result.to_string(),'\nratios\n',result.loc['B']/result.loc['A']);result.to_csv(p/'sections.csv')
inputs=pd.read_csv(next((D/'flight').glob('run_*/load_inputs.csv'))).query('name=="A_t0_d0"').set_index('metric')
a=inputs.loc['average_launch_m_s2','max'];b=inputs.loc['cart_brake_m_s2','max'];v=inputs.loc['touchdown_CG_down_m_s','max']
mA=pd.read_csv(D/'mass/mass_inertia.csv').query('model=="A_trial20" and tail_extra_g==0').ballast_g.max()
mB=pd.read_csv(p/'B_trim.csv').mb.max()
mlid=pd.read_csv(p/'B_increment.csv').loc[lambda t:t.part.str.startswith(('cover','limiter','collar','dog','head','stem','lid_glue','pin_glue'))].g.sum()
print('mA mB lidMax_g',mA,mB,mlid)
g=9.81;cases=[('gravity',g),('launch_mean',a+g*math.sin(math.radians(17.4))),('launch_2x',2*a+g*math.sin(math.radians(17.4))),('brake_follow',b+g*math.sin(math.radians(17.4)))]
for mm in [10,5,2]:cases.append(('landing_%dmm'%mm,g+v**2/(.002*mm)))
cases += [('pitch_100rad_s2',100*.29425),('pitch_10rad_s',100*.29425)]
rows=[]
for case,acc in cases:
 F=mA*acc/1000;B=mB*acc/1000
 # Equal-load comparison uses F, B actual envelope separately. B pin screens use single pin + all removable mass.
 U=(mB+mlid)*acc/1000;S=result.loc['A'];T=result.loc['B']
 rows.append([case,acc,F,B,U,F/240,6*F*6.1/(12*20**2),F*.25/(2*17*18.5),F*16*(-6.5-S.zbar_mm)/(2*S.Iy_mm4),F*16*(-24.5-S.zbar_mm)/(-2*S.Iy_mm4),F*16*(-24.5-T.zbar_mm)/(-2*T.Iy_mm4),F*8/S.Wy_min_mm3,F*8/T.Wy_min_mm3,B/(10*4),B/(18*4),U/(math.pi*4),U/(4*2),U/(2*2*2.8),U/(2*2*1.8),U/(math.pi*(3**2-2.2**2)),U/(2*10*2)])
cols='case a_m_s2 F_A_N F_B_N F_pin_N A_glue_shear_MPa A_glue_edge_MPa A_qT_N_mm A_qdeck_N_mm A_qbed_N_mm B_qbed_equal_N_mm A_sigma_8_MPa B_sigma_8_equal_MPa B_stop_x_MPa B_stop_y_MPa B_pin_shear_MPa B_bearing_MPa B_ligament_MPa B_dog_contact_MPa B_head_MPa B_keeper_wall_MPa'.split()
z=pd.DataFrame(rows,columns=cols);z.to_csv(p/'demand.csv',index=False);print(z.set_index('case').loc[['brake_follow','landing_2mm']].T)
assert abs(S.A_mm2-88)<1e-6 and abs(T.A_mm2-72)<1e-6

