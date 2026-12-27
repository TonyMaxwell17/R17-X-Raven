import json,csv,numpy as np,os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
p=json.load(open('aircraft.yaml',encoding='utf-8-sig'))
def compute(rho,film,extra,xb,detail=False):
 rows=[]
 for g,k,t,q,x,y,z in json.load(open('parts.json',encoding='utf8')):
  if k.startswith('TailSeat') or k=='Deck':continue
  if k.startswith('WingSeat'):y=np.sign(y)*p['seat_y']
  if 'Stabilizer' in k:
   a=np.radians(p['tail']+2);c,s=np.cos(a),np.sin(a)
   x,z=340+(x-340)*c+z*s,z*c-(x-340)*s
  rows.append([g,k,t,q,q*{'MPP':rho/1000,'轻木':p['wood']/1000,'热缩膜':film}[t],x,y,z])
 for k,(q,x,y,z) in json.load(open('delta.json')).items():
  rows.append([k,k,'夹板' if k=='Lid' else '轻木',q,q*(.536 if k=='Lid' else p['wood']/1000),x,y,z])
 f=next(r for r in rows if r[1]=='EasyCoat')
 assert f[1]=='EasyCoat'
 rows.append(['搭接','Seams','热缩膜',f[3]*extra,f[4]*extra,*f[5:]])
 for k,r in p['extra_g_xyz'].items():rows.append(['留量',k,'假设','',*r])
 def cg():
  m,*mom=np.sum([[m,m*x,m*y,m*z] for *_,m,x,y,z in rows],axis=0)
  return m,*np.divide(mom,m)
 m,x,y,z=cg();zb=p['ballast_z']
 def moment(x,z):return -110*.11511775+x*.5259894-z*.0280767
 b=-m*moment(x,z)/moment(xb,zb)
 rows.append(['调重','M3','目标','',b,xb,0,zb])
 M,X,Y,Z=cg()
 if detail:
  print('dry',m,x,y,z,'ballast',b,'total',M,X,Y,Z)
  for g in dict.fromkeys(i[0] for i in rows):print(g,round(sum(i[4] for i in rows if i[0]==g),4))
  with open('BOM.csv','w',newline='',encoding='utf-8-sig') as out:
   csv.writer(out).writerows([['组','ID','材料','cm3或膜m2','g','Xmm','Ymm','Zmm'],*rows])
 return [rho,film,extra,xb,m,x,b,M,X,Y,Z]
compute(p['foam'],p['film'],p['overlap'],p['ballast_x'],True)
with open('trade.csv','w',encoding='utf8',newline='') as out:
 csv.writer(out).writerows([['rho','film','overlap','Xb','dry','Xdry','b','M','X','Y','Z'],*[compute(r,f,d,x) for r in (45,60) for f in (55,60,65) for d in (.03,.05,.08) for x in (-80,-79,-78)]])
