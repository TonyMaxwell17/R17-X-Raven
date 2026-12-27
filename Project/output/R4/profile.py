exec(open('drawing.py',encoding='utf8').read().split('im=Image.new')[0])
from OCP.BRepAlgoAPI import BRepAlgoAPI_Section
from OCP.gp import gp_Pln,gp_Pnt,gp_Dir
im=Image.new('RGB',(2400,820),'white');d=ImageDraw.Draw(im)
def label(x,y,s,n=38):d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',n),fill='#14354a')
label(66,34,'AG03    /    机身与尾翼侧视     ·     长 550 mm    |    垂尾高约 100 mm    |    平尾弦长 55 mm')
def draw(sh,color,w):
 e=TopExp_Explorer(sh,TopAbs_EDGE)
 while e.More():
  c=BRepAdaptor_Curve(TopoDS.Edge(e.Current()));e.Next()
  p=[c.Value(float(t)) for t in np.linspace(c.FirstParameter(),c.LastParameter(),40)]
  d.line([(670+a.X()*4,560-a.Z()*4) for a in p],fill=color,width=w)
draw(r.OneShape(),'#5a8699',3)
a=STEPControl_Reader();a.ReadFile('Vertical_Stabilizer.step');a.TransferRoots()
sec=BRepAlgoAPI_Section(a.OneShape(),gp_Pln(gp_Pnt(0,.01,0),gp_Dir(0,1,0))).Shape()
draw(sec,'#c35422',6)
label(65,725,'蓝色为 STEP 边线，橙色为垂尾近中面剖线。内部构件未消隐。',32)
im.resize((1200,410)).save('../R10/profile.png')
