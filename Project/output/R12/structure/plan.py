"""Bin-pack R11 envelope blanks, preserving wing root joints. A2/B1 same stock."""
from assess import *
sizes={'B1a':(1000,100,7.5),'B1b':(1000,100,7.5),'B2':(1000,100,9),'B4':(1000,100,13),'Birch2':(450,450,30),'MPP5':(900,500,12),'Film':(1000,600,13.5)}
for case in ('A2','B1','B2'):
 mat={row[0]:row[1] for row in wingrows(case)}
 items=[]
 for row in csv.DictReader((r11/'layout.csv').open()):
  n=row['name'];k=row['stock']
  if k=='Birch2' and mat[n]=='Balsa':k='B2'
  items.append((k,n,row['detail'],int(row['length']),int(row['width'])))
 plan=[]
 for k,(a,b,c) in sizes.items():
  for _,n,p,l,w in sorted([i for i in items if i[0]==k],key=lambda i:-i[-1]):
   prev=[i[3:] for i in plan if i[0]==k]
   x,y=next((x,y) for y in sorted({2,*[r[1]+r[3]+2 for r in prev]}) for x in sorted({2,*[r[0]+r[2]+2 for r in prev]}) if x+l+2<=a and y+w+2<=b and all(x>=u+L+2 or x+l+2<=u or y>=v+W+2 or y+w+2<=v for u,v,L,W in prev))
   plan.append([k,n,p,x,y,l,w])
 print(case,len(plan),sum(sizes[k][2] for k in set(r[0] for r in plan)))
 with (here/(case+'_stock.csv')).open('w',newline='') as f:csv.writer(f).writerows([['stock','name','detail','x','y','length','width'],*plan])
