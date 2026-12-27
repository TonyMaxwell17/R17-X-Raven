from pathlib import Path
import os
os.chdir(Path(__file__).resolve().parent)
src=Path('../../R4/flight/glide.py').read_text().split('print(trim(3)')[0]
src=src.replace("os.chdir(Path(__file__).resolve().parent)","").replace("'../aero'","'../../R4/aero'").replace("'../BOM.csv'","'../../R4/BOM.csv'").replace("'xz.csv'","'../../R4/flight/xz.csv'").replace("if use_av and dc==.008:","if False:")
exec(src)
M0,x0,z0=m*1000,x,z
pts=p+[x/1000,z/1000]
def place(delta):
 global m,x,z,p
 m=(M0-delta)/1000;x=(x0*M0+79*delta)/(1000*m);z=(z0*M0+15*delta)/(1000*m)
 p=pts-[x/1000,z/1000]
def goal(dc):
 return run(dc,True)[-1]-10
with open('aviary.csv','w',newline='') as out:
 w=csv.writer(out);w.writerow('remove_g mass_g X Z alpha3.75 range008 range012 range016 Vmin008 Vmax008'.split())
 for delta in [0,.5,.8,1,1.1,1.2,1.3,1.4,1.5,1.6,1.7,1.8]:
  place(delta)
  r=run(.008,True)
  row=[delta,m*1000,x,z,trim(3.75)[0],r[-1],run(.012,True)[-1],run(.016,True)[-1],r[6],r[7]]
  print(*np.round(row,4),flush=True);w.writerow(row)
for delta in [0,1.5,1.8]:
 place(delta);print('threshold DC',delta,brentq(goal,-.015,.025,xtol=.00001),flush=True)
