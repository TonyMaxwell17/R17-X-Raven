from c_mass import *
from assess import r11
sizes={'B1a':(1000,100,7.5),'B1b':(1000,100,7.5),'B2':(1000,100,9),'B4':(1000,100,13),'Birch2':(450,450,30),'MPP5':(900,500,12),'MPP2':(900,500,6)}
for case in ('C2','C3','C4'):
 items=[]
 for row in csv.DictReader((r11/'layout.csv').open()):
  n=row['name'];k=row['stock']
  if k=='Film' or n.endswith(('_TE','_LE')):continue
  if 'Rib0' in n and case in ('C3','C4') and n[7] in '23':k='Birch2'
  if case=='C4' and n.endswith('_Spar'):continue
  items.append((k,n,row['detail'],int(row['length']),int(row['width'])))
 for side in 'LR':
  items.append(('MPP2',side+'MPP','',380,150))
  if case=='C4':items.extend([('B2',side+'SparFront','',310,10),('Birch2',side+'SparBack','',186,10),('B2',side+'SparOuter','',180,10)])
 plan=[]
 for k,(a,b,c) in sizes.items():
  for _,n,p,l,w in sorted([i for i in items if i[0]==k],key=lambda i:-i[-1]):
   prev=[i[3:] for i in plan if i[0]==k]
   x,y=next((x,y) for y in sorted({2,*[r[1]+r[3]+2 for r in prev]}) for x in sorted({2,*[r[0]+r[2]+2 for r in prev]}) if x+l+2<=a and y+w+2<=b and all(x>=u+L+2 or x+l+2<=u or y>=v+W+2 or y+w+2<=v for u,v,L,W in prev))
   plan.append([k,n,p,x,y,l,w])
 print(case,len(plan),sum(sizes[k][2] for k in set(r[0] for r in plan)))
 with (here/(case+'_stock.csv')).open('w',newline='') as f:csv.writer(f).writerows([['stock','name','detail','x','y','length','width'],*plan])
