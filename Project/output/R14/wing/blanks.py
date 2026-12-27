from pathlib import Path
import csv
home=Path(__file__).resolve().parent
# Entire wing. Coordinates are minimum rectangular blank corner in mm, grain parallel to length.
sizes={'B2':(1000,100,9),'B4':(1000,100,13),'Film':(1000,600,13.5)}
plan=[]
def place(s,n,x,y,l,w):
 assert x>=2 and y>=2 and x+l+2<=sizes[s][0] and y+w+2<=sizes[s][1]
 for a,b,c,d,e,f in plan:
  if a==s:assert x>=c+e+2 or x+l+2<=c or y>=d+f+2 or y+w+2<=d
 plan.append([s,n,x,y,l,w])
for i,side in enumerate('RL'):
 label='W'+side+'_'
 for j in range(8):
  x=2+j*106;y=2+12*i
  place('B2',label+'Rib%02dF'%j,x,y,30,10)
  place('B2',label+'Rib%02dA'%j,x+32,y,72,10)
 place('B2',label+'TE',2+362*i,26,360,11)
 place('B4',label+'LE',2+362*i,2,360,8)
 place('B4',label+'Spar',2+362*i,12,360,10)
 for j,q in enumerate(('upper','lower')):
  place('Film','Film'+side+'_'+q,2+382*i,2+132*j,380,130)
with (home/'blanks.csv').open('w',newline='') as f:
 csv.writer(f).writerows([['sheet','part','x_mm','y_mm','length_mm','width_mm'],*plan])
print(sum(v[2] for v in sizes.values()))

