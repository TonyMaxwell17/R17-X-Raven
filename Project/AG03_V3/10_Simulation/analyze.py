import numpy as np,csv
from pathlib import Path
root=Path(__file__).resolve().parent
mass=next(row for row in csv.DictReader((root.parent/'05_Mass_and_CG/Mass_CG.csv').open(encoding='utf-8-sig')) if row['Group']=='Dry_total')
qS=.5*1.199*4**2*.0748
target=float(mass['Mass_g'])*.00980665/qS
with (root/'Sweep.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['run','alpha_deg','CL','CD','Cm','LD','lift_N','drag_N','pitch_Nm'])
 for case in ['.','refined']:
  raw=np.loadtxt(root/case/'model.polar',skiprows=3)
  a,l,d,m=raw[:,[2,6,9,22]].T
  assert len(a)==13 and np.all(np.diff(l)>0)
  for row in zip(a,l,d,m,l/d,l*qS,d*qS,m*qS*.11):w.writerow([case,*row])
  mask=(a>=0)&(a<=5)
  slope=np.polyfit(l[mask],m[mask],1)[0]
  print(case,'CLreq',target,'alpha',np.interp(target,l,a),'Cm',np.interp(target,l,m),'Cm min max',min(m),max(m),'dCm/dCL',slope,'NPmm',float(mass['X_mm'])-110*slope,'LDpeak',max(l/d),a[np.argmax(l/d)])
