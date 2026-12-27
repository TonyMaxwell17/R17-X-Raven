from pathlib import Path
import csv,random
items=[]
def capture(seq,layer):
 if layer in ("JIG","INNER"):return
 x,y=zip(*seq);items.append((layer,min(x),min(y),max(x)-min(x),max(y)-min(y),seq,[]))
def holes(x,y):
 candidates=[r for r in items if r[1]<x<r[1]+r[3] and r[2]<y<r[2]+r[4]]
 candidates[-1][-1].append((x,y))
exec(Path('patterns.py').read_text().replace('def poly(seq,layer=\'B1\'):','def poly(seq,layer="B1"):\n capture(seq,layer)').replace(' c.circle(x,y,.95)',' holes(x,y);c.circle(x,y,.95)'))

partnames={
'B1':'SideL SideR Belly DeckSeal DeckWing BalanceBed Bow0 Bow1 Bow2 LapL LapR FinKey TaperSideL TaperDeck TaperFloor TaperSideR PadR PadL'.split(),
'B2':'Frame0 Frame1 Frame2 Frame3 Frame4 Frame5 Frame6 DriveFrameF DriveFrameA End TailWeb KeyWeb'.split()+['W'+k+'_Rib%02d'%j for k in 'RL' for j in range(9)]+['WR_TE','SeatR','WL_TE','SeatL'],
'B4':'WR_Spar WR_LE ShoeR WL_Spar WL_LE ShoeL TailSpar Saddle'.split(),'M5':['Fin','FinCollar','Stab'],'P2':['HookBase','JoinerF','JoinerA']}
R=random.Random(16);audit=[]
for layer,W,H in [('B1',1000,100),('B2',1000,100),('B4',1000,100),('M5',900,500),('P2',460,457)]:
 group=[i for i in items if i[0]==layer]
 for trial in range(400):
  gap=1.2
  placed=[]
  for obj in sorted(group,key=lambda t:-(t[3]*t[4] if trial==0 else (t[3]+1)**.75*t[4]*R.uniform(.6,1.4))):
   _,u,v,w,h,seq,holeset=obj
   spots=[]
   for x in {1.5,*[round(a+o[3]+gap,6) for a,b,o in placed]}:
    if x+w>W-1.5:continue
    y=1.5
    for a,b,o in sorted(placed,key=lambda r:r[1]):
     if x<a+o[3]+gap-1e-5 and x+w+gap>a+1e-5 and y+h+gap>b+1e-5:y=max(y,b+o[4]+gap)
    if y+h<=H-1.5:spots.append((y,x))
   if not spots:break
   y,x=min(spots);placed.append((x,y,obj))
  if len(placed)==len(group):break
 def area(poly):return abs(sum(a*f-b*e for (a,b),(e,f) in zip(poly,poly[1:]+poly[:1])))/2
 print(layer,len(placed),len(group),trial,100*sum(area(t[-2])-sum(map(area,t[-1])) for t in group)/W/H)
 assert len(placed)==len(group)
 d=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']
 def line(x,y,a,b,l='CUT'):ent(0,'LINE',8,l,10,x,20,y,11,a,21,b)
 lines=[]
 for x,y,(_,u,v,w,h,seq,holeset) in placed:
  lines.append(" ".join(f"{x+a-u:.3f},{y+b-v:.3f}" for a,b in seq))
  audit.append([layer,x,y,w,h,partnames[layer][next(j for j,i in enumerate(group) if i[5] is seq)]])
  for hole in holeset:
   for (a,b),(e,f) in zip(hole,hole[1:]+hole[:1]):line(x+a-u,y+b-v,x+e-u,y+f-v,'INNER')
  for (a,b),(e,f) in zip(seq,seq[1:]+seq[:1]):line(x+a-u,y+b-v,x+e-u,y+f-v)
  if layer=='P2' and w==36:
   line(x+16,y+8,x+20,y+8,'MARK');line(x+18,y+6,x+18,y+10,'MARK')
 Path('../02_Manufacturing/'+layer+'.svg').write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#f8f3e6" stroke="#ac986d"/><g transform="translate(0 {H}) scale(1 -1)" stroke="#124e53" stroke-width=".6" fill="#b4d9d2">'+''.join('<polygon points="'+linepts+'"/>' for linepts in lines)+'</g></svg>')
 ent(0,'ENDSEC' ,0,'EOF')
 Path('../02_Manufacturing/'+layer+'.dxf').write_text('\n'.join(d)+'\n')
with open('../02_Manufacturing/layout.csv','w',newline='') as f:csv.writer(f).writerows([['stock','x','y','width','height','part'],*audit])

