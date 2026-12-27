from hull import *
from OCP.TopAbs import TopAbs_EDGE
from OCP.BRepAdaptor import BRepAdaptor_Curve
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Dir
from PIL import Image,ImageDraw,ImageFont
im=Image.new('RGB',(2400,1680),'#f7f9f8');draw=ImageDraw.Draw(im)
ink='#133345';teal='#007870';orange='#bf4b1d';gray='#587182'
def label(x,y,t,n=31,c=ink,b=False):
 draw.text((x,y),t,font=ImageFont.truetype('C:/Windows/Fonts/msyh'+('bd' if b else '')+'.ttc',n),fill=c)
draw.rectangle((0,0,2400,180),fill=ink)
label(72,32,'AG03     /     R11      加强型室内滑翔机',55,'white',True)
label(76,113,'AERO1004     •     SOLIDWORKS  2026      /      结构投影与首触预测      /      尺寸 mm',28,'#a6d5db')
label(1820,44,'690 × 582 × 109.5',49,'white',True)
label(1820,114,'展长 × 机长 × 高度，未计挂钩',27,'#a6d5db')
label(76,219,'01    俯视    /    翼根前缘为原点',34,ink,True)
label(1280,219,'02    侧视    /    机头在左',34,ink,True)
label(1280,635,'03    正视    /    每侧上反 4°',34,ink,True)
label(1280,995,'04    预计轨迹    /    高度 m',34,ink,True)
views=[('PLAN',0,1,400,925,1.72),('SIDE',0,2,1570,515,1.72),('FRONT',1,2,1800,893,1.50)]
out=open('R11_views.dxf','w')
out.write('0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1015\n9\n$INSUNITS\n70\n4\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n')
def lines(s,col,only=None):
 seen=set()
 for edge in items(s,TopAbs_EDGE):
  edge=TopoDS.Edge(edge)
  if hash(edge) in seen:continue
  seen.add(hash(edge))
  c=BRepAdaptor_Curve(edge)
  p=np.array([c.Value(float(t)).Coord() for t in np.linspace(c.FirstParameter(),c.LastParameter(),2 if 'Line' in str(c.GetType()) else 81)])
  for name,i,j,x,y,k in views:
   if only and only!=name:continue
   q=p[:,[i,j]]
   if np.ptp(q,axis=0).max()<.001:continue
   draw.line([tuple(pt) for pt in q*[k,-k]+[x,y]],fill=col,width=2)
   out.write(f'0\nLWPOLYLINE\n100\nAcDbEntity\n8\n{name}\n100\nAcDbPolyline\n90\n{len(q)}\n70\n0\n')
   for u,v in q+[0 if name=='PLAN' else 900,-300 if name=='FRONT' else 0]:out.write(f'10\n{u:.5f}\n20\n{v:.5f}\n')
for i in csv.DictReader(open('BOM.csv')):
 n=i['id'];p=Path('parts/'+n+'.step')
 if not p.exists():p=Path('wing')/p
 if not p.exists():continue
 s=read(p)
 lines(s,{'Birch':'#97602c','MPP':'#217a85','Balsa':'#385567','Film':teal}[i['material']])
 if n.startswith('Stab'):lines(BRepAlgoAPI_Section(s,gp_Pln(gp_Pnt(0,0,0),gp_Dir(0,0,1))).Shape(),teal,'PLAN')
 if n=='Fin':lines(BRepAlgoAPI_Section(s,gp_Pln(gp_Pnt(0,.01,0),gp_Dir(0,1,0))).Shape(),teal,'SIDE')
out.write('0\nENDSEC\n0\nEOF\n');out.close()
draw.ellipse((451,914,473,936),fill=orange)
draw.line([(462,925),(692,683),(830,683)],fill=orange,width=3)
label(704,580,'重心 X +35.87',32,orange,True);label(704,630,'Z −5.80    /    35.50 g',29,orange)
label(704,1225,'AG03 主翼',34,teal,True);label(704,1280,'根弦 112    梢弦 68',30);label(704,1335,'安装角 +3°    无扭转',30)
label(704,1405,'NACA 0006 尾翼',34,teal,True);label(704,1460,'平尾展长 230    安装角 0°',30)
a=np.loadtxt('trajectory.csv',delimiter=',',skiprows=1)
X=lambda x:1330+78*x
Y=lambda y:1390-190*y
for n in range(4):
 y=Y(n/2);draw.line((X(0),y,X(12.4),y),'#cbd6d8',2);label(1260,y-17,str(n/2),25,gray)
for i in range(0,13,2):label(X(i)-8,1404,str(i),25,gray)
draw.line([(X(x),Y(h)) for x,h in a[:,[1,2]]],fill=teal,width=5)
draw.line([(X(x),Y(h)) for x,h in a[:,[1,7]]],fill=orange,width=3)
label(1290,1460,'重心高度',26,teal);label(1470,1460,'最低点间隙',26,orange);label(1910,1460,'重心水平位移 m',26,gray)
label(1280,1510,'重心移动 11.94 m，首触点距起始重心投影 12.11 m。',29)
label(75,1592,'模型预测    /    离架 4.0 m/s，导轨上仰 17.4°，初始重心高度 1.05 m。投影未消隐，不能直接用于切割。',29,gray)
im.save('R11.png');im.resize((960,672)).save('preview.png')

