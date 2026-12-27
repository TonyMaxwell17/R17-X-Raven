import math, csv, numpy as np
from pathlib import Path
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor
import pypdfium2 as pdf
for name,file in [('A','arial'),('B','arialbd')]:fm.registerFont(TTFont(name,'C:/Windows/Fonts/'+file+'.ttf'))
W,H=1040,670
target=Path('outputs/R17X_Raven_Verification.pdf')
c=canvas.Canvas(str(target),pagesize=(W,H),pageCompression=1)
c.setTitle('R17-X Raven | Box fit and flight sensitivity');c.setAuthor('R17-X engineering review')
ink='#122E44'; aqua='#006F69'; rust='#A33F23'; gray='#405B6D'; tick='#A2B5BF'; pale='#E0E9EA'
def t(x,y,s,sz=13,col=ink,b=False,a='l',limit=None):
 f='B' if b else 'A';c.setFont(f,sz);c.setFillColor(HexColor(col))
 wid=fm.stringWidth(s,f,sz)
 if (limit!=None and wid>limit) or x+wid*{'l':1,'r':0,'c':.5}[a]>W-25:print('excess',wid,limit,s)
 {'l':c.drawString,'r':c.drawRightString,'c':c.drawCentredString}[a](x,H-y,s)
def line(x,y,x2,y2,col=tick,lw=.8,d=[]):
 c.setStrokeColor(HexColor(col));c.setLineWidth(lw);c.setDash(d);c.line(x,H-y,x2,H-y2);c.setDash([])
def box(x,y,w,h,col=tick,lw=.8,d=[]):
 c.setStrokeColor(HexColor(col));c.setLineWidth(lw);c.setDash(d);c.rect(x,H-y-h,w,h,fill=0,stroke=1);c.setDash([])
def head(sec,title,sub,n):
 t(38,30,'AERO1004     /     GROUP 04     /     R17-X RAVEN    R4.1',12,aqua,1)
 t(1002,30,sec+'     /     0'+str(n),12,gray,1,'r')
 t(37,69,title,29,ink,1,limit=964);t(38,95,sub,15,gray,limit=965);line(38,111,1002,111,ink,1.1)
def foot(s):
 line(38,630,1002,630,tick,.7);t(38,651,s,11.2,gray,limit=970)
 c.showPage()
head('GEOMETRY','The 840 mm wing fits the box with the aircraft assembled',
     'A level 45° placement clears each side by 16.3 mm. A 12.8° bank gives more room for build and alignment errors.',1)
data=np.load('work/lines.npz')
x,y=np.radians([-12.8,45]);cs,ss=np.cos(x),np.sin(x);cy,sy=np.cos(y),np.sin(y)
R=np.array([[cy,-sy,0],[sy,cy,0],[0,0,1]])@np.array([[1,0,0],[0,cs,-ss],[0,ss,cs]])
hull=np.load('work/hull.npy')@R.T
offset=(np.array([700,700,250])-hull.max(0)-hull.min(0))/2
Q=data['points']@R.T+offset
def draw(x0,y0,axis,w):
 sc=w/700.; h=[0,700,250][axis]*sc
 box(x0,y0,w,h,ink,1.25)
 dl=offset+hull.min(0); box(x0+dl[0]*sc,y0+dl[axis]*sc,w-2*dl[0]*sc,h-2*dl[axis]*sc,aqua,1,[4,3])
 c.setStrokeColor(HexColor(ink));c.setLineWidth(.46);c.setLineJoin(1)
 path=c.beginPath();k=0
 for size in data['sizes']:
  points=Q[k:k+size];k+=size
  for j,pt in enumerate(points):
   (path.moveTo if j==0 else path.lineTo)(x0+pt[0]*sc,H-y0-h+pt[axis]*sc)
 c.drawPath(path)
def dim(x1,x2,y,label):
 m=(x1+x2)/2; half=fm.stringWidth(label,'B',11)/2+8
 for x,z in [(x1,m-half),(x2,m+half)]:
  line(x,y,z,y,gray);line(x,y-4,x,y+4,gray)
 t(m,y+4,label,11,gray,1,'c')
t(38,139,'Plan view',17,ink,1);t(451,139,'700 × 700 mm clear opening',13,gray,0,'r')
draw(38,153,1,413)
dim(38,451,583,'652.7 mm projected width')
t(245,607,'The dashed line marks the aircraft envelope.',12.5,aqua,0,'c')
t(86,427,'Nose',12.5,aqua,1);line(101,437,82,526,aqua,.9)
t(376,326,'Tail',12.5,aqua,1);line(387,311,386,277,aqua,.9)
t(493,139,'Elevation along a box wall',17,ink,1);t(1002,139,'700 × 250 mm',13,gray,0,'r')
draw(493,153,2,509)
t(747.5,355,'Packed height 192.4 mm, with 28.8 mm above and below',13,aqua,1,'c')
t(493,393,'Minimum clearance to any face (mm)',16,ink,1)
for x,label in [(493,'Placement'),(829,'Nominal'),(911,'±0.5°'),(993,'±1.0°')]:t(x,419,label,12,gray,1,'l' if x==493 else 'r')
line(493,427,1002,427,gray)
for j,r in enumerate([['Level, 45° yaw','16.3','4.6','1.6'],['Slide 24 (−13.43°, 0.83°, 44.77°)','24.4','10.1','4.4'],['−12.8° roll, 0° pitch, 45° yaw','23.7','11.4','7.7']]):
 yy=447+27*j
 for x,s in zip([493,829,911,993],r):t(x,yy,s,13.2,aqua if j==2 else ink,j==2,'l' if x==493 else 'r')
 line(493,yy+8,1002,yy+8,pale)
for i,s in enumerate(['Lower the +Y wing first, then turn the nose toward the lower-left corner.', 'Centre the envelope, keeping the nose 72.6 mm from the left wall and','60.6 mm from the lower wall in plan. Check the finished aircraft in the box.']):t(493,530+i*16,s,12.7,ink,limit=510)
for i,s in enumerate(['Each error case uses 17³ rotations about the box centre, with no repositioning.', 'The bounds include 2.75 mm for build error, 1.83 mm for dihedral, 4 mm for', 'droop and a grid allowance. The team’s target is 5 mm.']):t(493,584+i*15,s,12,gray,limit=510)
foot('AERO1004 launch brief, p. 12.  Geometry from R17_FINAL.step (28,528 edge samples) and sw_pts_raw.csv (3,162 vertices).  All dimensions assume clear internal space.')
if Path('work/results.csv').exists():exec(Path('work/second.py').read_text(encoding='utf8'))
c.save()
doc=pdf.PdfDocument(str(target))
for i,page in enumerate(doc):page.render(scale=1.1).to_pil().save("work/proof%d.png"%(i+1))
print(target, target.stat().st_size)

