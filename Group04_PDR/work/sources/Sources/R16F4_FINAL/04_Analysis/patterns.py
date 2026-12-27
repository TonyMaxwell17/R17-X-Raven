from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.units import mm
from math import hypot
c=Canvas("../02_Manufacturing/R16F4_1to1.pdf",pagesize=(594*mm,420*mm))
c.scale(mm,mm);c.setLineWidth(.15)
d=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']
def ent(*u):d.extend(map(str,u))
def note(x,y,t,h=3):
 c.setFont('Helvetica',h);c.drawString(x,y,t)
def poly(seq,layer='B1'):
 for (x,y),(a,b) in zip(seq,seq[1:]+seq[:1]):
    c.line(x,y,a,b);ent(0,'LINE',8,layer,10,x,20,y,11,a,21,b)
def slot(x,y,w,h):
 pts=[(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)]
 poly(pts,'INNER')
 if 'items' in globals():items[-1][-1].append(pts)
def rect(x,y,w,h,n,l='B1'):
 poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],l);note(x,y-4,n,2.7)
note(22,395,'R16-F4   /   STRAIGHT FUSELAGE     +     A2   /   1:1   /   mm',7)
note(22,384,'Print at 100%. No kerf compensation. B1, B2, B4 = balsa thickness. P2 = birch ply. Separate stock before cutting. Grain along X.',3.5)
for y in [345,312]:
 poly([(x+350,y+z+26) for x,z in [(-326,-20),(-312,-26),(200,-26),(200,-6),(-268,-6),(-316,-12),(-326,-16)]])
 note(24,y-5,'B1   SIDE    526 x 20    /    unperforated, port and starboard.')
rect(24,280,512,16,'B1    BELLY    512 x 16')
rect(24,250,232,16,'B1    DeckSeal   Glue after weighing')
rect(270,250,236,16,'B1   DECK AFT')
rect(24,216,80,16,'B1   BALANCE BED')
note(120,224,'Block centre X -220. Bond on bed after trial.',3)
for i,(x,w) in enumerate([(300,hypot(14,6)),(330,hypot(10,4)),(360,hypot(48,6))]):rect(x,216,w,16,'B1 Bow '+str(i))
rect(270,177,30.1,14,'B1 Lap L')
rect(310,177,30.1,14,'B1 Lap R')
rect(350,177,10,22,'B1 FinKey')
rect(378,177,11.193,12.392,'B2 TailWeb','B2')
rect(412,177,6.695,7.144,'B2 KeyWeb','B2')
note(455,181,'Hand notch key web 1 wide to Z -8.')
rect(435,216,36,16,'P2 Hook base','P2')
c.line(451,224,455,224);c.line(453,222,453,226);ent(0,'LINE',8,'MARK',10,451,20,224,11,455,21,224,0,'LINE',8,'MARK',10,453,20,222,11,453,21,226)
for i,h in enumerate([12.625,16.75,18,18,18,18,18,18,18]):rect(24+i*25,177,16,h,'B2 F'+str(i),'B2')
rect(253,177,16,2,'B2 End','B2')
for j in range(2):
 x=24+180*j
 L=hypot(154.75,6)
 poly([(x,136),(x+L,153),(x+L,159),(x,156)])
 note(x,131,'B1   Tail side   /   bevel to fit')
 for y,dz in ([(99,3),(67,17)] if j==0 else []):
    L=hypot(154.75,dz)
    poly([(x,y),(x+L,y+6),(x+L,y+10),(x,y+16)])
    if dz==3:slot(x+121*L/154.75,y+8,10*L/154.75,1)
    note(x,y-5,'B1   Tail '+('deck' if dz==3 else 'floor')+'   /   bevel to fit')
note(395,148,'BOOM   /   X 200 to 354.75',4)
note(395,137,'Outside 18 x 20 to 6 x 6. Dry-fit around temporary formers.')
note(395,128,'Bevel the 1 mm panel edges before bonding. Taper is a shell in STEP.')
note(395,119,'All joints bonded. No holes or mechanical fasteners.')
note(395,110,'School hook only. MARK lines are not cuts.')
note(395,101,'Group 04 on side at X75. Keep text inside 42 x 10 mm.')
note(395,92,'P2 base X -6 to 30. Confirm fit on actual hook.')
note(24,42,'Frame leading X   -311 / -278 / -175 / -37 / 45.5 / 124 / 181 + drive 1 / 21. From wing root LE, aft positive.',3.4)
c.line(24,24,124,24);c.line(24,22,24,26);c.line(124,22,124,26);note(132,23,'100 mm   SCALE CHECK')
c.showPage();ent(0,'ENDSEC',0,'EOF');pass
import numpy as np
from math import tan,cos,radians
c.scale(mm,mm);c.setLineWidth(.14)
d=['0','SECTION','2','HEADER','9','$INSUNITS','70','4','0','ENDSEC','0','SECTION','2','ENTITIES']
note(20,395,'R16-F4    /    WING + TAIL    /    A2    /    100%     /     mm',6)
note(20,384,'B1/2/4 balsa. P2 ply. M5 foam blanks. Shape and bevel after cutting. Separate layers by material. No kerf offset.',3)
a=np.loadtxt('negative/main.dat',skiprows=1)*155;i=a[:,0].argmin()
def rib(x,y,l,r):
 u,v=(42.035,50.035) if j%9==0 else (44.035,48.035)
 def curve(l,r,b):
  return [(x+t-4,y+np.interp(t,*b.T)) for t in np.linspace(l,r,1+int(abs(l-r)))]
 poly(curve(4,u,a[i::-1])+[(x+u-4,y+.3),(x+v-4,y+.3)]+curve(v,145,a[i::-1])+curve(145,4,a[i:]),'B2')
for j in range(18):
 x=21+(j//9)*163;y=365-14*(j%9)
 rib(x,y,4,145)
note(20,240,'B2    2 banks of 9 ribs. Top row = 8 mm root slots. Cut others 4 mm. Fit bridge under spar.',3)
for j in range(2):
 y=216-15*j
 rect(20,y,347,7.5,'B4 main spar','B4')
 rect(20,180-11*j,347,5.2,'B4 leading edge blank','B4')
 rect(20,147-17*j,347,10,'B2 trailing edge blank','B2')
 rect(20,103-23*j,95,16.5,'B1 underwing pad','B1')
 rect(123,103-23*j,19,17,'B4 shoe','B4')
 x=162;w=36*cos(radians(3));z=36*np.sin(radians(3));y=103-23*j
 poly([(x+w+t,y+b+abs(t)*tan(radians(3))) for t,b in [(-w,0),(0,0),(w,0),(w,7.2),(0,7.2),(-w,7.2)]],'P2')
 note(x,y-4,'P2 V joiner')

 rect(390,223-13*j,133,5,'B2 wing seat blank','B2')
rect(20,70,286,2,'B4 tail spar','B4')
poly([(386,244),(442,244),(434,356),(386,356)],'M5')
note(386,239,'M5 fin')
rect(455,265,46,4,'B4 saddle blank','B4')
rect(455,285,41,5,'M5 fin collar','M5')
rect(280,10,286,52,'M5 horizontal tail / slot spar before closing','M5')
slot(423,35.25,1,10)
note(20,35,'Pads, shoes, fin collar and B4 rails are oversize blanks. Sand to STEP.',3)
note(20,27,'Film cut separately. Two panels 365 x 330. Check 100 mm.',3)
c.line(20,20,120,20);c.showPage()
c.scale(mm,mm);c.setLineWidth(.13)
note(20,394,'R16-F4    /    JIG BOARD    +    SANDING GAUGES    /    1:1    /    A2',6)
def jig(x,y,ps):
 poly([(x+u,y+v) for u,v in ps],'JIG')
for x,y,w,ang,label in [(20,344,347,3,'Half span / reverse for LH'),(20,306,155,2,'Wing chord'),(200,306,208,.55,'HT chord extension x4'),(420,306,120,8.1,'Shoe sole')]:
 h=w*np.sin(radians(ang));b=w*cos(radians(ang))
 jig(x,y,[(0,0),(b,0),(b,10+h),(0,10)])
 note(x,y-6,f'{label}   {ang} deg   rise {h:.3f}')
for j,(data,L,title) in enumerate([('negative/main.dat',155,'AG03'),('polar4/HT.dat',52,'HT 3.80'),('negative/tail.dat',56,'Fin root'),('negative/tail.dat',48,'Fin tip')]):
 x=[20,210,330,460][j]
 jig(x,274,np.loadtxt(data,skiprows=1)*L);note(x,262,title)
note(20,242,'Panel plan / LE at bottom. Rib centrelines. Reverse on light table for LH. Set dihedral after panel cure.',3.5)
jig(20,74,[(0,0),(347,0),(347,155),(0,155)])
for h in [4,44.035,48.035,145]:c.line(20,74+h,367,74+h)
for u in [7,49,91,132,160,206,253,300,346]:
 c.line(20+u,74,20+u,229);note(17+u,68,str(u))
for j,t in enumerate([0,62,120,154.75]):
 w=16-12*t/154.75;h=18-14*t/154.75;x=395+j*44
 jig(x,200,[(0,0),(w,0),(w,h),(0,h)]);note(x,192,f'X {200+t:g}')
note(395,227,'Inside boom spacers / remove temporary forms')
jig(398,73,[(0,0),(70,0),(0,105)]);note(398,65,'Fin square / 90 deg')
jig(490,75,[(0,0),(18,0),(18,20),(0,20)])
note(490,67,'Body check 18 x 20')
note(20,45,'Use removable card or offcuts. Transfer the chord lines to the gauges. Do not bond jigs to the aircraft.',3.4)
c.line(20,20,120,20);note(125,19,'100 mm');c.save()


