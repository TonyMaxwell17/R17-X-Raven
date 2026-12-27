"""ReportLab vector stock review sheets. Read-only layout inputs, no CAM export."""
from pathlib import Path
import math,csv,json
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.colors import HexColor as H
from reportlab.lib.pagesizes import A3,landscape
D=Path(__file__).resolve().parent
for tag,fn in [('zh','simhei.ttf'),('num','arial.ttf'),('bold','arialbd.ttf')]:
    fm.registerFont(TTFont(tag,'C:/Windows/Fonts/'+fn))
def read(f):
    with (D/f).open(encoding='utf-8-sig') as h:return list(csv.DictReader(h))
S={r['sheet']:r for r in read('budget.csv')}
B=read('blanks.csv')
W,T=landscape(A3);M=44
c=Canvas(str(D/'layout.pdf'),pagesize=(W,T),invariant=True)
c.setTitle('R17-X Raven R4.1 | A | Stock & allowance review')
ink='#102F45'; teal='#006D70';soft='#4C6274';ochre='#944611';grey='#D8E1E7'
def rect(x,y,w,h,bg,border=None,lw=0.5):
    c.setFillColor(H(bg));c.setLineWidth(lw)
    if border:c.setStrokeColor(H(border))
    c.rect(x,y,w,h,fill=1,stroke=bool(border))
def txt(x,y,s,size=10,col=ink,font='zh',align='L',limit=None):
    s=str(s);c.setFillColor(H(col))
    width=fm.stringWidth(s,font,size)
    if limit and width>limit:size*=limit/width
    c.setFont(font,size)
    {'L':c.drawString,'R':c.drawRightString,'C':c.drawCentredString}[align](x,y,s)
def head(page,title,sub):
    txt(M,T-40,'GROUP 04     /     R17-X  RAVEN     /     R4.1  •  A      /     STOCK REVIEW',11,teal,'bold')
    txt(W-M,T-40,f'HOLD     /     M-{page:02}     /     04',11,ochre,'bold','R')
    rect(M,T-53,W-2*M,1,teal)
    txt(M,T-91,title,25)
    txt(M,T-115,sub,12,soft)
    rect(M,49,W-2*M,0.75,grey)
    txt(M,26,'原点为板材左下角。U 向右，V 向上，木纹沿 +U。序号对应 blanks.csv。坐标与尺寸单位 mm，禁止按图量取或直接用于切割。',10,soft)
    txt(W-M,26,'表内为采购毛坯，待技术员核准',10,ochre,'zh','R')
def board(s,x,y,w,h):
    row=S[s];PW=float(row['length_mm']);PH=float(row['width_mm'])
    k=min(w/PW,h/PH);dd=k*PH
    rect(x,y,PW*k,dd,'#F7F9FB','#98A9B4',0.65)
    for r in B:
        if r['board']!=s:continue
        i,j,a,b=[k*float(r[z]) for z in ('x_mm','y_mm','blank_U_mm','blank_V_mm')]
        res=r['purpose']=='reserve';co=ochre if res else teal
        rect(x+i,y+j,a,b,'#F7E0CB' if res else '#C7E6E4',co,.4)
        st=r['seq']
        if a>82 and b>8:st+='   '+r['label']
        sz=min(9 if b<45 else 12,b*.78,a*.85/fm.stringWidth(st,'bold',1))
        if sz>=4.6:
            txt(x+i+a/2,y+j+b/2-sz*.33,st,sz,co,'bold','C')
    txt(x,y-14,'0',8,soft,'num')
    txt(x+PW*k,y-14,f'U   {PW:g}',8,soft,'num','R')
    txt(x-5,y+dd-3,f'{PH:g}',8,soft,'num','R')
    txt(x-5,y+dd-13,'V',8,soft,'num','R')
def ledger(rs,x,y,width,dy):
    def cells(r,top,head=False):
        color='#FFFFFF' if head else (ochre if r['purpose']=='reserve' else ink)
        rect(x,top-dy,width,dy,ink if head else ('#FBF0E7' if r['purpose']=='reserve' else '#F0F6F6'))
        vals=['号','名称','U0   /   V0','长 × 宽'] if head else [r['seq'],r['label'],r['x_mm']+'   /   '+r['y_mm'],r['blank_U_mm']+' × '+r['blank_V_mm']]
        for u,st,al,frac in zip([.02,.13,.72,.975],vals,['L','L','R','R'],[.1,.345,.23,.22]):
            txt(x+width*u,top-.71*dy,st,10.0 if head else 9.8,color,'zh' if head else 'num',al,width*frac)
    cells(None,y,True)
    for n,r in enumerate(rs):cells(r,y-(n+1)*(dy+.75),False)
def notes(lines):
    for n,s in enumerate(lines):txt(M,116-21*n,s,11,ochre if n==0 else soft,limit=W-2*M)
N={
'B1':[
'封板 11 号成件 232 × 16 × 1，承托 14 号成件 65 × 16 × 1。连续顺机身纹，不开检修孔。先试装并称重复核，再固定块体和封板。',
'侧板成件长 526。先测各板同向与横向切缝 k，按实际外轮廓向外补 k/2，内孔向内补 k/2，避免 CAM 重复补偿。',
'5、6、12、13、15 号供约 100 长的机头段胶接试验。20 至 25 号供三组搭接试片，均为预留。'],
'B2':[
'61 号为机头 HookShim，成件 36 × 16 × 2。勿将其板厚写入后靴 Pad 的强度计算。59 号与 B1-16、P2-110 配套做 5 N 试件。',
'主梁槽应按实测配合量另核。仅以 4.00 成槽为例，若 k = 0.15 至 0.20，未开补偿时的刀心槽宽为 3.85 至 3.80。',
'短件密集区需核查热影响与定位。最小 KeyWeb 和 End 请按明细坐标定位。膜、校钩及 3D 实体轮廓不由本图下料。'],
'B4':[
'88、89、90 号垫片短边 18 顺木纹，装机后木纹沿展向。保留共形曲面和竖厚 1.00。3.505 是外包起伏，不能当作截面厚度。',
'前缘按两层同纹毛坯估料。每只后靴按四层沿机翼展向堆叠，含胶修至 16 宽。胶重、仿形、压溃、扭曲和搭接均须试验。',
'10 N 压头试件预留 90、91、102 至 105 号，配合 B2-40、41、64，P2-113 与 EC-122。新胶量须由实称闭合。']}
for i,s in enumerate(['B1','B2','B4'],1):
    d=S[s]
    title=f"{s}  轻木整板    /    1000 × 100 × {d['thickness_mm']}     ·     {float(d['cost_RMB']):.2f} 元"
    sub=f"毛坯占板 {float(d['util_pct']):.2f}%     绿色为 {d['flight_blanks']} 件飞行用毛坯，橙色为 {d['coupon_blanks']} 件试验预留。排样最小间隙 2.50，距板边 2.00。"
    head(i,title,sub)
    board(s,M,T-252,W-2*M,115)
    rows=[r for r in B if r['board']==s]
    n=math.ceil(len(rows)/3);width=(W-2*M-36)/3
    for j in range(3):ledger(rows[j*n:(j+1)*n],M+j*(width+18),T-296,width,min(31,385/(n+1)))
    notes(N[s]);c.showPage()
head(4,'桦木、泡沫与蒙皮    /    六张整料合计 82.50 元','课程预算 100 元，已核价材料余 17.50 元。标准钩及配重的供应与收费待核。胶不计费，仍计飞行质量。')
width=(W-2*M-56)/3
for j,(s,label) in enumerate([('P2','桦木夹板'),('MPP3','泡沫'),('EC','Easy Coat')]):
    x=M+j*(width+28);d=S[s]
    txt(x,T-154,f'{s}    {label}',15,teal)
    txt(x+width,T-154,f"{float(d['cost_RMB']):.2f} RMB",12,ink,'bold','R')
    desc=d['length_mm']+' × '+d['width_mm']+(' × '+d['thickness_mm'] if d['thickness_mm'] else '   ~60 g/m²')
    txt(x,T-175,desc,11,soft,'num')
    txt(x+width,T-175,'占板 '+d['util_pct']+'%',10,soft,'zh','R')
    board(s,x,T-453,width,258)
    ledger([r for r in B if r['board']==s],x,T-489,width,21)
notes(['P2 的 111 至 113 号仅证明有料。试磨至竖厚 0.80 后须核查残余层数、磨损和胶接，禁止把整板强度直接赋予耐磨片。','MPP3 原板应实测可用厚度。垂尾外包 2.656，平尾 2.554。四片膜 68 个截面最大包长 302.339，热缩率与实际搭接待核。','板材来源为 UNNC Week 1 材料报价单第 1 页。坐标和毛坯边长见 blanks.csv。试件采购余量不代表具备生产放行条件。'])
c.showPage();c.save()

