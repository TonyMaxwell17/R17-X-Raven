"""Conditional stock allowance for rejected comparison B, never add to A cost or cut list.
No source scripts executed. Existing A blank extents are retained except DeckSeal.
"""
from pathlib import Path
from collections import Counter
from itertools import combinations
import csv,math
D=Path(__file__).resolve().parent
def read(f):
    with f.open(encoding='utf-8-sig') as h:return list(csv.DictReader(h))
def dist(r,z):
    x,y,w,h=r;a,b,c,d=z
    return math.hypot(max(0,x-a-c,a-x-w),max(0,y-b-d,b-y-h))
a=read(D/'blanks.csv');s=read(D/'budget.csv')
prices=sum(float(r['cost_RMB']) for r in s)
b={r['part'] for r in read(D.parent/'analysis/B_increment.csv') if not r['part'].endswith('_glue')}
dims={r['sheet']:(float(r['length_mm']),float(r['width_mm'])) for r in s}
out=[]
def add(board,name,x,y,w,h,note):
    out.append(dict(board=board,items=name,x_mm=x,y_mm=y,blank_U_mm=w,blank_V_mm=h,notes=note))
deck=next(r for r in a if r['part']=='DeckSeal')
add('B1','rest',float(deck['x_mm']),float(deck['y_mm']),190,18,'取代原整封板所在毛坯，成件 188×16')
add('B1','cover',520,74,48,18,'成件 43.4×15.4，沉孔余边未放行')
for j,k in enumerate(('xfront','xaft','left','right')):
    add('B2',k,750+25*j,3,22,7,'修至止挡宽度，最薄 1.6')
for j in range(3):add('B2','limiter',750+20*j,15,16,12,'三层修至 4.8，胶重另核')
for j in range(2):
    add('P2','keeper'+str(j),220+24*j,3,19,20,'试开槽，检查孔边')
    add('P2','collar'+str(j),220+24*j,28,14,17,'沉头孔底局部薄壁待核')
    add('P2','dog'+str(j),220+24*j,50,14,8,'横舌与销杆胶接待核')
    add('D6','head'+str(j)+'+stem'+str(j),10+40*j,0,30,6,'假定同根车削，长度含夹持，直径无修正余量，须确认设备和试样')
assert {k for r in out for k in r['items'].split('+')}==b
for sk in ['B1','B2','P2','D6']:
    def rect(r):return tuple(float(r[k]) for k in ('x_mm','y_mm','blank_U_mm','blank_V_mm'))
    pos=[rect(r) for r in a+out if r['board']==sk and r.get('part')!='DeckSeal']
    assert min(dist(r,z) for r,z in combinations(pos,2))>=2.5
    if sk=='D6':assert all(x>=0 and x+w<=1000 and h==6 for x,y,w,h in pos)
    else:
        W,H=dims[sk]
        assert all(min(x,y,W-x-w,H-y-h)>=2 for x,y,w,h in pos)
with (D/'B_rejected_allowance.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.DictWriter(f,fieldnames=list(out[0]));w.writeheader();w.writerows(out)
print('B conditional cost RMB',prices+3,'including one D6 dowel')

