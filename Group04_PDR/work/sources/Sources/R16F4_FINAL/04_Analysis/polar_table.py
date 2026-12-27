from pathlib import Path
import numpy as np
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
