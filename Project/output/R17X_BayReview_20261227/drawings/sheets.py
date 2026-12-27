"""A3, dimensioned vector process drawings derived from model sections. Millimetres."""
from pathlib import Path
import numpy as np, pandas as pd, json, math
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics as pm
from reportlab.pdfbase.ttfonts import TTFont
D=Path(__file__).resolve().parent; S=D.parent/'analysis'
for name,f in [('zh','simhei.ttf'),('num','arial.ttf'),('b','arialbd.ttf')]:pm.registerFont(TTFont(name,'C:/Windows/Fonts/'+f))
c=Canvas(str(D/'R17X_Bay_A.pdf'),pagesize=(420*mm,297*mm),invariant=True)
c.setTitle('R17-X Raven | R4.1 A | 配重仓工艺与检验')
ink='#102C43'; blue='#205375';teal='#006F70';light='#DCF1EC';grey='#486279';pale='#EDF3F6';rule='#A6BBC6';amber='#A64816';orange='#FFE9D3';red='#A22C25';white='#FFFFFF'
def t(x,y,s,sz=11,col=ink,font='zh',a='l',limit=1000):
 s=str(s).replace('mm²','mm^2').replace('mm³','mm^3');width=pm.stringWidth(s,font,sz)/mm
 if width>limit:sz*=limit/width
 c.setFillColor(HexColor(col));c.setFont(font,sz)
 {'l':c.drawString,'c':c.drawCentredString,'r':c.drawRightString}[a](x*mm,(297-y)*mm,s)
def line(x,y,u,v,col=ink,lw=.3,dash=None):
 c.setLineWidth(lw*mm);c.setStrokeColor(HexColor(col));c.setDash([e*mm for e in dash] if dash else [])
 c.line(x*mm,(297-y)*mm,u*mm,(297-v)*mm);c.setDash([])
def rect(x,y,w,h,bg=white,edge=ink,lw=.28):
 c.setFillColor(HexColor(bg or white));c.setStrokeColor(HexColor(edge or white));c.setLineWidth(lw*mm)
 c.rect(x*mm,(297-y-h)*mm,w*mm,h*mm,stroke=int(bool(edge)),fill=int(bool(bg)))
def ar(x,y,u,v,col=teal,lw=.5,sz=2.5):
 line(x,y,u,v,col,lw);a=math.atan2(v-y,u-x)
 for b in (.48,-.48):line(u,v,u-sz*math.cos(a+b),v-sz*math.sin(a+b),col,lw)
def hd(x,u,y,ref,s):
 for a in [x,u]:line(a,ref,a,y+(1.5 if ref<y else -1.5),grey,.17)
 ar(x,y,u,y,grey,.21,1.7);ar(u,y,x,y,grey,.21,1.7)
 t((x+u)/2,y-1.6,s,10,grey,'zh','c')
def vd(x,y,v,ref,s):
 for a in [y,v]:line(ref,a,x+(-1.5 if x<ref else 1.5),a,grey,.17)
 ar(x,y,x,v,grey,.21,1.7);ar(x,v,x,y,grey,.21,1.7)
 c.saveState();c.translate((x-1.7)*mm,(297-(y+v)/2)*mm);c.rotate(90)
 c.setFont('zh',10);c.setFillColor(HexColor(grey));c.drawCentredString(0,0,s);c.restoreState()
def page(n,title,tag):
 rect(9,9,402,279,None,ink,.45);rect(9,9,402,22,ink,None)
 t(16,17,'R17-X   /   RAVEN     +     R4.1     /     GROUP 04',10,white,'b')
 t(16,26,title,19,white); t(403,23,tag,13,white,'zh','r')
 line(9,274,411,274,ink,.4)
 t(15,282.8,'R17X - BAY - %02d'%n,11,blue,'b')
 t(59,282.8,'单位 mm    |    原 CAD 坐标    |    x 向机尾，z 向上    |    按标注读数    |    公差为工程建议，需经试件核准',10.5,grey)
 t(405,282.8,'HOLD    /    2026-12-27    /    %02d   OF   04'%n,10,amber,'b','r')
def title(x,y,v):t(x,y,v,13,teal)
def notes(x,y,ls,w=150,step=7.1,sz=11.2,col=ink):
 for i,j in enumerate(ls):t(x,y+step*i,j,sz,col,'zh','l',w)
def end():c.showPage()
def clip(x,y,w,h):
 c.saveState();p=c.beginPath();p.rect(x*mm,(297-y-h)*mm,w*mm,h*mm);c.clipPath(p,stroke=0)
def table(x,y,widths,rows,step=9,sz=10):
 for j,r in enumerate(rows):
  rect(x,y+j*step,sum(widths),step,blue if not j else pale if j%2 else white,None)
  a=x
  for v,w in zip(r,widths):
   t(a+2.5,y+(j+.67)*step,v,sz,white if not j else ink,'zh','l',w-4);a+=w
 line(x,y+len(rows)*step,x+sum(widths),y+len(rows)*step,rule)
page(1,'前舱接口及配重通道','01  /  现有封板与试装包络')
title(17,42,'01    俯视  +Z 视向  /  局部移开封板    2:1')
X=lambda x:22+2*(x+287)
Y=lambda y:81-2*y
def plan(x,u,y,v,color):rect(X(x),Y(v),2*(u-x),2*(v-y),color)
plan(-287,-176,-8,8,white)
for y in [-9,8]:plan(-287,-176,y,y+1,pale)
plan(-287,-268,-8,8,'#D6E1E8');plan(-259,-194,-8,8,light)
for x in [-278,-194]:plan(x,x+2,-8,8,grey)
plan(-258,-238,-6,6,orange)
for x in [-268,-248]:
 line(X(x),56,X(x),105,teal,.28,[2,1])
line(22,81,244,81,grey,.18,[4,1,1,1])
hd(X(-259),X(-194),55,65,'65   BalanceBed')
hd(X(-258),X(-238),110,93,'20 MAX')
vd(253,65,97,244,'16')
rect(X(-248)-7,74,14,5,orange,None);t(X(-248),78,'试装块',11,amber,'zh','c')
t(28,77,'Bow2',10,ink,'b');t(28,88,'x=-268',9.5,ink)
t(X(-248)+2,63,'A',11,teal,'b');t(X(-248)+2,103,'A',11,teal,'b')
t(X(-277),106,'Frame1',9,grey,'num','c')
t(X(-193),106,'DriveFrameF',9,grey,'num','c')
ar(204,115,242,115,teal);t(202,116,'+X',10,teal,'b','r')
title(17,129,'02    纵剖  y=0  /  封合状态    2:1')
Z=lambda z:139-2*z
sec=pd.read_csv(S/'section_y0.csv');clip(22,138,222,68)
rect(X(-258),Z(-12),40,23.6,orange,amber)
rect(X(-258),Z(-23.8),40,.4,teal,None)
for (k,i),a in sec.groupby(['id','edge']):
 if k=='BlockSPACE':continue
 ps=a[['x','z']].to_numpy()
 for (x,z),(u,w) in zip(ps,ps[1:]):line(X(x),Z(z),X(u),Z(w),teal if k in ('BalanceBed','DeckSeal') else ink,.38)
c.restoreState()
line(X(-248),143,X(-248),195,grey,.18,[3,1])
rect(X(-248)-5,169,10,5,orange,None);t(X(-248),173,'-248',10,amber,'b','c')
t(138,147,'DeckSeal  t=1',10,teal,'b')
t(135,185,'BalanceBed',9,teal,'b')
vd(255,153,187,210,'17')
hd(X(-268),X(-248),206,190,'20')
t(21,219,'Frame1 顶部 z=-8.25。Bow2 下表面沿框厚从 -8.25 升至 -8.00，局部楔隙最大 0.25，不能作为检修口。',10.3,grey,'zh','l',235)
title(275,42,'03    A-A  /  x=-248    5:1')
sec=pd.read_csv(S/'section_x248.csv')
yy=lambda v:338+v*5
zz=lambda v:31-5*v
for k,a in sec.groupby('id'):
 if k=='BlockSPACE':continue
 rect(yy(a.y.min()),zz(a.z.max()),5*np.ptp(a.y),5*np.ptp(a.z),light if k in ['DeckSeal','BalanceBed'] else '#D6E1E8')
rect(308,91,60,59,orange,amber);rect(308,150,60,1,teal,None)
t(338,115,'12 MAX',12,amber,'b','c');t(338,124,'块体待称量',10.6,amber,'zh','c')
line(338,57,338,166,grey,.18,[3,1])
hd(298,378,54,61,'16 内宽');hd(308,368,176,151,'12 MAX')
vd(391,66,91,369,'5');vd(391,91,150,368,'11.8 MAX');vd(286,61,161,293,'20')
notes(273,189,['两侧各 2，未扣侧板偏差与工具。底胶 0.20±0.10。','上限胶厚时净高余量 4.90。顶面可高出旧占位 0.10。','BlockSPACE 仅供参照，原尺寸 22×12×12。','封合后向上拔出该包络与封板相交 264 mm³。'],127)
table(16,229,[52,57,48,51,88,90],[['原件 / 参照','X 范围','Y 范围','Z 范围','基准与装配','位置与约束'],['DeckSeal','-268 至 -36','-8 至 +8','-7 至 -6','齐平连续粘接，厚 1','原几何，无检修孔'],['BalanceBed','-259 至 -194','-8 至 +8','-25 至 -24','承托面 z=-24','底贴 Belly，厚 1'],['试装块上限','-258 至 -238','-6 至 +6','-23.8 至 -12','质心 x=-248±0.25','y=0±0.25，均质算例'],['DriveFrameF','-194 至 -192','-8 至 +8','-25 至 -7','前舱后界','不切侧板、承力框和腹板']],8.1,10.5)
end()
page(2,'封板下料核对与封合顺序','02  /  A 唯一推进工艺   ·   无新增零件')
title(17,42,'01    DeckSeal  /  原件名义轮廓    1:1')
rect(23,60,232,16,pale);hd(23,255,54,60,'232   +0 / -0.20   配作');vd(265,60,76,255,'16')
for y in [60.5,75.5]:line(23,y,255,y,teal,.6)
for xi,w in [(-194,2),(-175,2),(-166,2),(-37,1)]:rect(23+xi+268,60,w,16,teal,None)
ar(151,68,217,68,blue);t(146,69,'木纹 / +X',10,blue,'zh','r')
t(23,84,'机头端 x=-268',10,grey);t(255,84,'x=-36',10,grey,'zh','r')
title(17,99,'02    BalanceBed  /  原件    1:1')
rect(23,115,65,16,light);rect(24,117,20,12,orange,amber)
ar(52,123,81,123,blue);hd(23,88,109,115,'65   +0 / -0.15');vd(98,115,131,88,'16')
t(23,139,'x=-259',10,grey);t(88,139,'-194',10,grey,'zh','r')
notes(108,106,['两件均取 B1 轻木，名义厚 1.00，建议选板 ±0.05。','宽 16 +0/-0.10，与实测内宽配作，总隙 0 至 0.10。','坐标沿机身方向，DXF 原点为各件左下角，+U 对应 +X。','外轮廓按试切的 k/2 向外补偿。CAM 不得重复补偿。','图上绿色线为胶路示意，橙色为块体接触面。'],158,7.6)
title(278,42,'03    胶接面  /  标称面积')
notes(278,53,['DeckSeal 两侧封边共 464 mm²，前后端共 32 mm²。','框顶接触合计 112 mm²。DriveFrameF、Frame2、','DriveFrameA 各 32，Frame3 前半仅 16。','保持纵向双胶路及横框接触面连续，不在板外留胶瘤。','BalanceBed 底面 1040 mm²，满贴腹板，禁止悬角。','试装块最大胶面 240 mm²，溢胶每侧不超过 0.25。','先确认胶与实物、轻木相容。干胶须差量称重。','BlockBond 预算 0.060 g。封板胶计入 NoseBond。','板面高差建议不超过 0.10，配合不得撑开侧板。','实测超出配合范围即暂停，勿削薄侧板强装。'],125,8.2,10.7)
line(16,146,404,146,rule)
title(17,157,'04    封合前从 +Z 降入  /  示意')
# Separated views represent the different times of insertion.
for j in range(3):
 x=25+60*j
 rect(x,211,46,3,pale);rect(x,168,2.6,43,pale);rect(x+43.4,168,2.6,43,pale)
 rect(x+2.6,208.5,40.8,2.5,light)
 yy0=[174,178.5,178.5][j]
 rect(x+7.7,yy0,30.6,29.5,orange,amber)
 if j==0:
  for u in [x+5.7,x+38.3]:rect(u,161,2,23,light,teal)
  ar(x+23,163,x+23,172,teal)
 if j==1:
  rect(x+2.6,163,40.8,2.5,white,teal)
  ar(x+23,168,x+23,175,teal)
 if j==2:
  rect(x+2.6,168,40.8,2.5,light,teal);line(x+7.7,208.2,x+38.3,208.2,teal,.6)
 t(x+23,222,['干装 / 提取','暂装封板称量','固化复核后封合'][j],10.5,blue,'zh','c')
notes(18,235,['工具每侧厚度不超过 0.80，沿块侧上缘夹持约 5。','按位置误差 ±0.25，工具最外侧 |y|=7.05，至名义壁余 0.95。','取放时封板先移至舱外。整片落座为贴合，零间隙处须干配检查。','禁止用手指强压入舱，禁在已封合件上试拔。'],178,8)
title(208,157,'05    顺序与停检点   /   各状态记入 mass/field_log.csv')
notes(208,169,['1   称量实际块与干装整机。装齐挂钩、翼尾、标识和封板。','     未固化胶等按预计干重、实位配等效质量。已计入的质量不得重复加入。','2   用 M、x0 和块心 xb 解块重，称三次，复查整机 XCG 和横平。','     名义目标 46.25。误差区间须落在 45.75 至 46.50 内。','3   移开封板。撤掉底胶替代质量，沿定位线固定已称块，全固化后复称。','     检查窜动、裂胶及承托，重新临装封板和封板胶替代质量，再测平衡。','4   合格后撤掉封板胶替代质量，粘整片封板，夹具限位。固化后复称复测。','     封合后不再直接调重。超差隔离，审批后拆换封板并从第 1 步重做。'],195,9.3,11.3)
rect(208,247,194,17,orange,None)
t(212,257.4,'工艺预测   /   未获批准的配重材料、胶种或量具不可作为放行依据。',11,amber)
end()
page(3,'可拆盖对照试验与否决依据','03  /  B 仅供分析   ·   禁止投产或装机')
title(17,42,'01    y=0 纵剖  /  闭合位置    4:1')
def bsec(mode,x,y,scale,w,h,x0,z0):
 q=pd.read_csv(S/'B_sections.csv');q=q[(q.plane=='side')&(q.state==mode)]
 clip(x,y,w,h)
 for r in q.itertuples():
  line(x+scale*(r.x-x0),y+scale*(z0-r.z),x+scale*(r.u-x0),y+scale*(z0-r.w),ink,.31)
 c.restoreState()
bsec('closed',18,48,4,228,102,-275,-2)
hd(46,222,54,64,'44   x=-268 至 -224')
hd(66,194,149,96,'32   旋销中心距')
t(126,113,'18 × 10 × 11.8',11,amber,'b','c');t(126,80,'压块',10,teal,'zh','c')
t(66,61,'-263',10,blue,'b','c');t(194,61,'-231',10,blue,'b','c')
title(254,42,'02    两端旋销  /  均沿 +Z 操作')
notes(254,53,['盖 43.4×15.4×1，沿 x 木纹。分缝每边 0.30。','销头直径 6，沉孔 6.4，头面 z=-6.10，杆径 4。','木圆料直径 6，整根车削，密度与可加工性待核。','P2 托座厚 2，槽 4.4×8.8。横舌 8×2×2 沿 x 锁闭。','转 90° 后对准长槽，销随盖上提。不得向侧板打孔。','托座最小端边 2.8，盖前端沉孔余边 1.5，孔座底仅 0.9。','工具刃宽 3.6、厚 0.8 以内，槽 1×0.7 深，先撤工具再提盖。','若槽壁与销外缘各偏 0.10，名义单边 0.20 已耗尽。','未计湿胀、毛刺、胶溢及销回转。此处不能给生产公差。'],149,9.1)
line(17,152,403,152,rule)
title(17,162,'03    路径检查   /   同一配重包络反向装回，运动示意')
for j,(mode,label) in enumerate([('closed','1   闭合  /  横舌横跨槽口'),('unlock','2   解锁  /  两头各转 90°'),('lift','3   提盖  /  上提 34 再移开'),('out','4   换块  /  垂直提取 34')]):
 x=17+j*97
 rect(x,168,92,78,pale,None)
 t(x+4,176,label,10.6,blue)
 bsec(mode,x+4,180,1.12,84,64,-284,30)
 if j>1:ar(x+79,214,x+79,187,teal)
 elif j==0:t(x+46,197,'销头与横舌轴向防脱',10,amber,'zh','c')
 else:t(x+46,197,'缺少防回转锁定',10,red,'zh','c')
t(18,256,'名义间隙    旋转与升盖最小正隙 0.20，换块 0.40。盖的横舌随销旋转，头部与横舌夹住盖，反转仍可自行解锁。',11,ink)
t(18,266,'否决    无可靠防回转，且开口段等效竖弯惯性矩仅约为 A 的 54%。本页尺寸仅定义被检验的样件模型。',12,red)
end()
page(4,'整机装箱与六面间隙','04  /  A 封合状态   ·   未缩翼或拆尾')
pose=json.loads((S/'pose.json').read_text())[1]
arr=np.load(S/'lines.npz');p=arr['p']@np.array(pose['R']).T+pose['translation'];segs=np.split(p,np.cumsum(arr['n'])[:-1])
def view(x,y,idx,sc):
 height=[700,700,250][idx];rect(x,y,700*sc,height*sc,pale,blue,.45)
 for z in np.arange(100,700,100):line(x+sc*z,y,x+sc*z,y+height*sc,rule,.1)
 for z in np.arange(100,height,100):line(x,y+sc*z,x+sc*700,y+sc*z,rule,.1)
 for pts in segs:
  v=pts[:,[0,idx]];c.setStrokeColor(HexColor(ink));c.setLineWidth(.32)
  r=c.beginPath();r.moveTo((x+sc*v[0,0])*mm,(297-y-sc*(height-v[0,1]))*mm)
  for a,b in v[1:]:r.lineTo((x+sc*a)*mm,(297-y-sc*(height-b))*mm)
  c.drawPath(r,stroke=1,fill=0)
 a,b=p[:,[0,idx]].min(0);u,v=p[:,[0,idx]].max(0)
 c.setDash([3,2]);rect(x+sc*a,y+sc*(height-v),sc*(u-a),sc*(v-b),None,teal,.34);c.setDash([])
title(16,42,'01    箱底投影    1:3.5')
view(20,57,1,1/3.5)
hd(20,220,52,57,'700');vd(228,57,257,220,'700')
ar(66,245,43,240,amber);t(68,246,'机头',11,amber)
t(20,266,'先降低 +Y 翼，机头朝左下。绿色虚线为整机投影外包。',11,grey)
title(243,42,'02    沿箱壁正投影    1:4.5')
view(244,52,2,1/4.5)
t(244,116,'700 × 250    |    上下名义各余 28.81',10.8,grey)
title(243,130,'03    固定轴依次转 X、Y、Z，居中一次')
notes(243,141,['推荐姿态 (-12.8°, 0°, 45°)，列向量 Rz Ry Rx。','平移至箱内 (300.3335, 293.9439, 103.4292)。','占用 652.68 × 652.69 × 192.38，最小名义余量 23.66。','原点为箱体最小坐标角。各误差姿态均绕箱心旋转。'],159,7.6)
table(243,174,[57,30,36,37],[['姿态','名义','±0.5°','±1.0°'],['水平 45°','16.30','4.63','1.55'],['滚转 -12.8°','23.66','11.37','7.69']],10,11)
notes(243,215,['扰动值已扣制造 2.75、上反角 1.833、挠度 4 和网格保护。','每格 17³ 个扰动态，净余量取全部六面的最小值。','推荐姿态 ±1° 时最紧面为箱体 X 下界。团队目标 5。','按真实净空、成品变形、挂钩、膜边与入箱路径实测。','计算只验证装入后的姿态，未验证越过箱口的完整运动。'],159,9,11)
end();c.save()

