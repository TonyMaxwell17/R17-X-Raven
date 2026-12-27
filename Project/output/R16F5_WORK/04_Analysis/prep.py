from pathlib import Path
import numpy as np
s=Path('../../R16F_Final/mass.py').read_text().replace("'HookFrame'","'DriveFrame','TailWeb','KeyWeb'").replace('-280','12').replace('T=40','T=38').replace('state.txt','state4.txt').replace('mass.json','mass4.json').replace('BOM.csv','../03_Assembly/BOM.csv').replace('TailBond\',.39','TailBond\',.49').replace('A=[]','A=[];vol={}').replace(' A.append([k,mat',' vol[k]=float(v)\n A.append([k,mat').replace("Iyz'.split","Iyz stock_mm mm3 kg_m3 film_net_mm2'.split").replace('I[1,2]])',"""I[1,2],tag[-1] if tag in ('B1','B2','B4','P2','M5') else '',vol.get(k,''),m*1e6/vol[k] if vol.get(k) else '',m/.000063 if tag=='60gsm' else ''])""")
Path('mass4.py').write_text(s)
def read(path):
 t=np.atleast_2d(np.loadtxt(path+'/model.polar',skiprows=3))
 d=Path(path+'/model.lod').read_text().split('AoA_')[1:];assert len(d)==len(t)
 arr=[]
 for r,b in zip(t,d):
  rows=[l.split() for l in b.splitlines() if l.startswith('15 ')]
  wing=[float(x[11]) for x in rows if x[1]=='1'];tail=[float(x[11]) for x in rows if x[1]=='2']
  assert len(wing)==56 and len(tail)==32,(len(wing),len(tail))
  arr.append([r[6],r[7]*(4/3.75)**.4,r[8],r[22],r[32],np.mean(tail),max(wing),*wing])
 return t[:,2],np.array(arr)
a,b=read('polar4');c,d=read('slope4')
e=(d-b[np.searchsorted(a,c)])/.3
r=np.array([np.interp(a,c,col) for col in e.T]).T
np.savez('new.npz',a=a,b=b,r=r)
u=np.load('F4pts.npz');p=u['p'];print(p.min(0),p.max(0))
for k in ['ShoeR','SeatR','WR_LE','WR_TE','HookREF','Frame0','End','Fin','PadR']:
 q=p[u['id']==k];print(k,q.min(0),q.max(0))

