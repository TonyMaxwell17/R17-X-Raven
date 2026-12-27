import csv
from pathlib import Path
from math import ceil
sheet={'B1a':(1000,100,7.5),'B1b':(1000,100,7.5),'B2':(1000,100,9),'B4':(1000,100,13),'Birch2':(450,450,30),'MPP5':(900,500,12),'Film':(1000,600,13.5)}
mat={i['id']:i['material'] for i in list(csv.DictReader(open('dry.csv')))[:80]}
stock=[]
for k in ['A','F']:
 for j in range(1,7):mat['Core'+k+str(j)]='Birch'
def add(key,n,l,w,part=''):
 assert mat[n]=={'B':'Balsa','Birch2':'Birch','Film':'Film','MPP5':'MPP'}.get(key,'Balsa')
 stock.append([key,n,part,l,w])
for i in csv.DictReader(open('wing/blanks.csv')):
 k=i['part'];l=int(i['length_mm']);w=int(i['width_mm'])
 if k.endswith('Spar'):
  for layer in ['ply1','ply2']:add('Birch2',k,l,w,layer)
 elif k.startswith('Film'):add('Film',k[:5],l,w,k[6:])
 else:add('Birch2' if mat[k]=='Birch' else i['sheet'],k,l,w)
for k in ['Port','Starboard','Floor']:add('B1a',k,605,22)
add('B1b','Deck',605,22);add('B1a','Hatch',67,18)
for j,(l,w) in enumerate([(30,14),(30,15),(30,15),(12,15),(12,15)]): add('B1b','Cassette',l+2,w+2,'face'+str(j))
for j in range(8):add('Birch2' if j in (3,4) else 'B2','Frame%02d'%j,24,20)
for j in 'LR':
 add('B4','Guide'+j,78,6);add('B2','Ledge'+j,78,6)
 add('B2','Shoe'+j,52,6);add('Birch2','Seat'+j,48,14);add('Birch2','AftSeat'+j,48,12)
 add('MPP5','Stab'+j,120,60)
for n,l in [('F',62),('A',62)]:
 for k in ['Web'+n+'L','Web'+n+'R','Pan'+n]:add('Birch2',k,l,20)
for n,l,w in [('HookPad',24,20),('Joiner',102,14)]:add('Birch2',n,l,w)
for n,l,w in [('Cap',33,16),('Keel',64,9)]:add('B2',n,l,w)
for j in range(5):add('MPP5','Nose',33,23,'layer'+str(j))
for n,l,w in [('Fin',85,64),('StopFront',26,16),('StopRear',25,16)]:add('MPP5',n,l,w)
for k in ['A','F']:
 for j in range(1,7):add('Birch2','Core'+k+str(j),58,16)
assert set(i[1] for i in stock)==set(mat)
placed=[]
for k in sheet:
 a,b,c=sheet[k]
 for _,n,p,l,w in sorted([r for r in stock if r[0]==k],key=lambda r:-r[4]):
  prev=[r[3:] for r in placed if r[0]==k]
  x,y=next((x,y) for y in sorted({2,*[r[1]+r[3]+2 for r in prev]}) for x in sorted({2,*[r[0]+r[2]+2 for r in prev]}) if x+l+2<=a and y+w+2<=b and all(x>=u+L+2 or y>=v+W+2 or x+l+2<=u or y+w+2<=v for u,v,L,W in prev))
  placed.append([k,n,p,x,y,l,w])
 print(k,c,len([i for i in placed if i[0]==k]))
print(len(placed),sum(i[2] for i in sheet.values()))
with open('layout.csv','w',newline='') as f:csv.writer(f).writerows([['stock','name','detail','x','y','length','width'],*placed])
