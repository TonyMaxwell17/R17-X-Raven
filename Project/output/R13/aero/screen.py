from pathlib import Path
import numpy as np,csv
with open('screen.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('name Re n a8 d8 cm8 gap8 a9 d9 cm9 gap9 maxcl nconv'.split())
 for t in ['AG03','M10','M15','M20','M25','F10','F15','F20','F25','R5','R10','R15','R20','T5','T10','T15','T20']:
  line=[]
  for re,n in [(19500,9),(15000,9),(19500,5),(15000,5)]:
   p=Path('../../R12/aero2d/' if t=='AG03' else '.')/f'{t}_{re}_{n}_alpha/polar.txt'
   if not p.exists() or len(p.read_text().splitlines())<=12:continue
   a=np.loadtxt(p,skiprows=12,ndmin=2)
   if not len(a):continue
   r=[t,re,n]
   for cl in [.8,.9]:
    for u,v in zip(a,a[1:]):
     if u[1]<=cl<=v[1] and u[1]<v[1]:
      y=u+(v-u)*(cl-u[1])/(v[1]-u[1])
      r.extend(np.round([*y[[0,2,4]],v[1]-u[1]],5));break
    else:r.extend([float('nan')]*4)
   w.writerow([*r,max(a[:,1]),len(a)])
   line.append('%.4f %.4f %.3f %.3f'%(r[4],r[8],r[5],max(a[:,1])))
  print(t,' | '.join(line))

