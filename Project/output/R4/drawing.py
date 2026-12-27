from pathlib import Path
import os,sys,numpy as np,csv
os.chdir(Path(__file__).resolve().parent)
sys.path.insert(0,str(Path('../../Modeling/.kernel').resolve()))
from OCP.STEPControl import STEPControl_Reader
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_EDGE
from OCP.TopoDS import TopoDS
from OCP.BRepAdaptor import BRepAdaptor_Curve
from PIL import Image,ImageDraw,ImageFont
r=STEPControl_Reader();r.ReadFile('R4.step');r.TransferRoots()
e=TopExp_Explorer(r.OneShape(),TopAbs_EDGE)
im=Image.new('RGB',(2140,1730),'white');d=ImageDraw.Draw(im)
def label(x,y,s,n=30):d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n),fill='#103755')
label(60,30,'AG03    /    R4      双舱试制方案     ·     三视图与机头布置',48)
label(60,112,'翼展 680     全长 550     主翼 +2°     平尾 −1.4°     单位 mm     线框投影，未消隐')
views=[(0,1,315,940,1.72,'PLAN'),(0,2,1490,440,1.38,'SIDE'),(1,2,1560,790,1.39,'FRONT')]
out=open('views.dxf','w');out.write('0\nSECTION\n2\nHEADER\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n')
seen=set()
while e.More():
 edge=TopoDS.Edge(e.Current());e.Next()
 if hash(edge) in seen:continue
 seen.add(hash(edge))
 c=BRepAdaptor_Curve(edge)
 pts=np.array([c.Value(float(t)).Coord() for t in np.linspace(c.FirstParameter(),c.LastParameter(),2 if 'Line' in str(c.GetType()) else 19)])
 for i,j,x,y,k,name in views:
  a=pts[:,[i,j]]
  if np.ptp(a,axis=0).max()<.001:continue
  d.line([tuple(t) for t in a*[k,-k]+[x,y]],fill='#145774',width=2)
  out.write(f'0\nLWPOLYLINE\n8\n{name}\n90\n{len(a)}\n70\n0\n')
  for u,v in a+[0 if name=='PLAN' else 800, -300 if name=='FRONT' else 0]:out.write(f'10\n{u:.4f}\n20\n{v:.4f}\n')
 if pts[:,0].min()<-50 :
  d.line([tuple(t) for t in pts[:,[0,2]]*[8,-8]+[2220,1000]],fill='#286581',width=2)
out.write('0\nENDSEC\n0\nEOF\n');out.close()
label(70,190,'01   俯视');label(1300,190,'02   侧视');label(1300,530,'03   正视')
label(1090,910,'04   机头局部    /    橙框为前舱量规，非实体配重')
d.rectangle((1212,1076,1308,1140),outline='#db6626',width=5)
d.ellipse((346,929,366,951),fill='#db6626')
label(1070,1320,'前舱    X −120    2.50 g     上装，夹板盖配压带')
label(1070,1390,'侧舱    X −79      6.49 g     侧装，盒外 26 × 14 × 11')
label(1070,1460,'挂钩    X −57.2   仅质量占位，接口待学校提供')
label(1070,1530,'重心    X +23.74    Y ≈ 0    Z −6.20    估算')
label(1070,1600,'原点在翼根前缘，X 向尾，Y 向右，Z 向上')
im.save('views.png');im.resize((642,519)).save('small.png')


