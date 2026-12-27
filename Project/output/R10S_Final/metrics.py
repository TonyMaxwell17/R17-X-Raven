import csv
from pathlib import Path
with open('polar.csv','w',newline='') as allf,open('screening.csv','w',newline='') as out:
 w=csv.writer(out);full=csv.writer(allf)
 w.writerow('foil Re Ncrit converged peak alpha_peak CD_at_0.60 max_abs_delta_cl max_abs_delta_cm alpha_jump'.split())
 full.writerow('foil Re Ncrit alpha Cl Cd Cdp Cm topXtr bottomXtr'.split())
 for p in sorted(Path('xf').glob('*/*/*/polar.txt')):
  f,re,n=p.parts[1:4];a=sorted([list(map(float,l.split()[:7])) for l in p.read_text().splitlines()[12:] if l.strip()])
  for x in a:full.writerow([f,re,n]+x)
  pairs=[(x,y) for x,y in zip(a,a[1:]) if y[0]-x[0]==.5]
  near=[(x,y) for x,y in pairs if x[1]<=.6<=y[1] and y[1]-x[1]<.15]
  cd='NA'
  if near:
   x,y=near[0];cd=round(x[2]+(.6-x[1])*(y[2]-x[2])/(y[1]-x[1]),5)
  peak=max(a,key=lambda r:r[1])
  jump=max((abs(y[1]-x[1]),y[0]) for x,y in pairs)
  row=[f,re,n,len(a),peak[1],peak[0],cd,round(jump[0],4),round(max(abs(y[4]-x[4]) for x,y in pairs),4),jump[1]]
  w.writerow(row)
  if re=='18000' or f=='naca6405':print(*row)
