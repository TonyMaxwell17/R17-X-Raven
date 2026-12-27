"""Parameterized rectangular trial in A; updates dry BOM with measured glue only.
Writes a NEW result CSV for the chosen parameters. Geometry source remains untouched.
"""
import csv,sys,math,os,itertools
from pathlib import Path
import numpy as np
h=Path(__file__).resolve().parent
if len(sys.argv)!=3: raise SystemExit('python block_model.py filled_register.csv output_name.csv')
def read(file):
    with open(file,encoding='utf-8-sig') as f: return list(csv.DictReader(f))
dest=h/Path(sys.argv[2]).name
if dest.suffix.lower()!='.csv': raise SystemExit('Output must be a new CSV')
ledger=[r for r in read(h/'mass_ledger.csv') if r['model']=='A_CAD' and float(r['target_mm'])==46.25 and float(r['tail_extra_g'])==0. and r['part'] not in ['BlockBond','ballast']]
def pa(x): return np.dot(x,x)*np.eye(3)-np.outer(x,x)
lines=[]
for r in read(sys.argv[1]):
    keys='L_mm W_mm H_mm xb_mm yb_mm gap_mm squeeze_mm mb_g BlockBond_g BlockBond_x_mm BlockBond_y_mm BlockBond_z_mm'.split()
    try: L,W,H,x,y,g,s,m,mg,gx,gy,gz=vals=[float(r[k]) for k in keys]
    except (ValueError,TypeError,KeyError): raise SystemExit('HOLD: complete registration including BlockBond mass and centroid')
    if not all(map(math.isfinite,vals)) or min(L,W,H,m,mg)<=0 or x>=45.75: raise SystemExit('Invalid physical parameters')
    if r['uniform_box'].strip().lower()!='yes': raise SystemExit('HOLD: this model requires a homogeneous axis-aligned rectangular trial')
    a=[(float(v['mass_g']),np.array([float(v[i+'_mm']) for i in 'xyz']),np.array([[float(v['specific_I'+i+j+'_mm2']) for j in 'xyz'] for i in 'xyz'])) for v in ledger]
    a.append((mg,np.array([gx,gy,gz]),np.zeros((3,3))))
    z=-24.+g+H/2
    c=np.array([x,y,z])
    Js=np.diag([W**2+H**2,L**2+H**2,L**2+W**2])/12.
    M=sum(w for w,p,j in a);Q=sum(w*p for w,p,j in a)
    for t in (None,45.75,46.25,46.50):
        b=m if t is None else (Q[0]-M*t)/(t-x)
        if b<=0: raise SystemExit('HOLD: nonpositive target block')
        cg=(Q+b*c)/(M+b)
        I=sum(w*(j+pa(p-cg)) for w,p,j in a+[(b,c,Js)])*1e-9
        dat=dict(run_id=r['run_id'],status='CAD_PREDICTION_HOLD',target_mm=t if t is not None else 'entered_mass',
            m_g=b,total_g=M+b,CGx_mm=cg[0],CGy_mm=cg[1],CGz_mm=cg[2],rho_required_g_cm3=1000*b/(L*W*H),
            stock_envelope_ok=L<=20 and W<=12 and H<=11.8 and .1<=g<=.3 and 0<=s<=.25 and abs(x+248)<=.25 and abs(y)<=.25,
            front_seat_margin_mm=x-L/2+259-s,side_nominal_clear_mm=8-abs(y)-W/2-s,deck_nominal_clear_mm=17-g-H)
        dat.update({'I'+i+j+'_kg_m2':I[u,v] for u,i in enumerate('xyz') for v,j in enumerate('xyz')})
        lines.append(dat)
if not lines: raise SystemExit('Blank register')
with dest.open('x',newline='',encoding='utf-8-sig') as f:
    w=csv.DictWriter(f,fieldnames=list(lines[0]))
    w.writeheader();w.writerows(lines)
print('HOLD | CAD dry BOM except BlockBond and block |',dest)
