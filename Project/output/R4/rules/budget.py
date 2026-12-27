"""R4 rectangular blank allowance, mm and RMB. Not laser contours."""
from pathlib import Path
import csv,itertools
out=Path(__file__).parent
boards={'B1':(1000,100,7.5),'B2':(1000,100,9),'B4':(1000,100,13),'MPP5':(900,500,12),'Birch2':(450,450,30),'Film':(1000,600,13.5)}
cuts=[]
def add(b,name,x,y,l,w):
    L,W,_=boards[b]
    assert 2<=x<=L-l-2 and 2<=y<=W-w-2,(name,x,y)
    for k,n,u,v,a,c in cuts:
        if b==k:assert x+l+2<=u or u+a+2<=x or y+w+2<=v or v+c+2<=y,(name,n)
    cuts.append((b,name,x,y,l,w))
for name,y,w in [('Deck',2,20),('Floor',24,20),('SideL',46,25),('SideR',73,25)]:
    add('B1',name,2,y,560,w)
add('B2','TE',2,2,690,11)
for i in range(18):
    x=2+i%6*107
    y=15+i//6*12
    add('B2',f'Rib{i:02}_Front',x,y,31,10)
    add('B2',f'Rib{i:02}_Rear',x+33,y,70,10)
for i in range(14):add('B2',f'Former{i:02}',2+i*24,52,22,22)
for i in range(2):
    add('B2',f'WingSeat{i}',340+i*100,52,98,8)
add('B4','Saddle',2,22,58,8)
add('B2','Tray',545,52,35,20)
add('B4','Spar',2,2,690,9)
add('B4','LE',2,13,690,6)
add('MPP5','Horizontal_Stabilizer',2,2,290,65)
add('MPP5','Vertical_Stabilizer',294,2,110,65)
for i,n in enumerate(('NoseClosure','TailClosure')):add('MPP5',n,410+i*22,2,20,20)
add('Birch2','hatch',2,2,20,12)
for i in range(2):add('Film',f'wing{i}',2,2+i*152,720,150)
for j in range(2):
    add('B1',f'box_cap{j}',570,2+j*16,26,14)
    add('B1',f'box_side{j}',600,2+j*16,26,9)
    add('B1',f'box_end{j}',630,2+j*16,12,9)
assert len(cuts)==74
with (out/'blanks.csv').open('w',encoding='utf-8-sig',newline='') as f:
    writer=csv.writer(f)
    writer.writerow(['stock','part','x_mm','y_mm','length_mm','width_mm'])
    writer.writerows(cuts)
cost=sum(z[2] for z in boards.values())
print('RMB',cost,'margin',100-cost,'cover g',20*12*2*536e-6)
for s,(l,w,p) in boards.items():
    print(s,p,round(sum(a*b for t,_,_,_,a,b in cuts if t==s)/(l*w)*100,1))
for b in [('B1',),('B2',),('B4',),('B1','B2')]:
    print(b,cost+sum(boards[k][2] for k in b))


