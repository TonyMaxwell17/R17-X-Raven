import numpy as np,pandas as pd,matplotlib.pyplot as plt
from scipy.spatial import ConvexHull
from pathlib import Path
from matplotlib.patches import Rectangle,Circle
from PIL import Image
out=Path('../03_Assembly')
plt.rcParams.update({'font.family':'Microsoft YaHei','axes.spines.right':False,'axes.spines.top':False,'axes.edgecolor':'#a4b3b5','text.color':'#172e3a','axes.labelcolor':'#172e3a','axes.titleweight':'bold','font.size':10,'axes.unicode_minus':False})
C='#007c76';K='#be5223';G='#68839d'
def save(f,s):
 f.tight_layout(pad=1.6);f.savefig(s,dpi=165,bbox_inches='tight');plt.close(f)
u=np.load('F4pts.npz');p=u['p'];ids=u['id']
def view(ax,side=False,A=0):
 for key in np.unique(ids):
  q=p[ids==key][:,[0,2 if side else 1]]
  if A:q=(q-[38,-.2469])@np.array([[np.cos(A),np.sin(A)],[-np.sin(A),np.cos(A)]])+[0,116]
  try:v=q[ConvexHull(q).vertices]
  except:continue
  c=K if key.startswith(('Hook','Block','Shoe','Balance','Drive','FinKey')) else C if key.startswith(('W','Film','Seat','Pad','Join','TailSpar')) else G
  ax.fill(*v.T,facecolor=c+'27',edgecolor=c,lw=.5)
 ax.set_aspect('equal');ax.grid(alpha=.13);ax.set_xlabel('X  向尾 / mm' if not A else '沿轨向后 / mm');ax.set_ylabel('Z / mm' if side and not A else ('法向 / mm' if A else 'Y / mm'))
f,axes=plt.subplots(1,2,figsize=(13,6.8))
for j,ax in enumerate(axes):
 view(ax,j);ax.add_patch(Rectangle((-335.625,-85.5 if j else -350),700,250 if j else 700,ec=K,fc='none',linestyle='--'))
 ax.scatter(38,-.247 if j else 0,marker='+',s=100,c=K);ax.set_title(['俯视    680.75 × 693.05 mm','侧视    高 149 mm   /   含挂钩占位'][j])
save(f,out/'Box.png')
f,ax=plt.subplots(2,1,figsize=(12,5.8))
view(ax[0],True);ax[0].set_xlim(-340,210);ax[0].set_ylim(-54,40)
for x,z,t in [(-220,-18,'4.452 g'),(0,0,'LE'),(38,-.247,'CG 38'),(12,-32,'Hook'),(181,-16,'F6')]:
 ax[0].annotate(t,(x,z),(x,23 if t!='Hook' else -49),ha='center',arrowprops={'arrowstyle':'->','color':K})
ax[0].set_title('纵向平衡   /   侧视   ·   基准为翼根前缘')
view(ax[1],True,np.deg2rad(8.1))
for x,h,t in [(-214.18,59.51,'前托'),(87.18,127.99,'后轮 ±160'),(-21.27,80.9,'校钩力点')]:
 ax[1].plot([x,x],[0,h-8],color=G,lw=2);ax[1].add_patch(Circle((x,h-8),8,fc='none',ec=K));ax[1].text(x,-18,t,ha='center')
ax[1].axhline(0,color=K);ax[1].set_title('轨道坐标   /   原点为重心法向投影   ·   接口示意，未量规确认')
save(f,out/'CG_Rail.png')
f,ax=plt.subplots(3,2,figsize=(11,8.6))
for key,c in [('F',G),('F4',C)]:
 d=pd.read_csv(key+'_trace.csv')
 for a,col,title in zip(ax.ravel(),['H','V','alphaW','pitch','q','margin'],['高度 / m','空速 / m/s','主翼迎角 / °','俯仰角 / °','俯仰角速度 / rad/s','局部升力裕度']):
  a.plot(d.X if col=='H' else d.time,d[col],label=key,color=c);a.set_title(title,loc='left');a.set_xlabel('重心平移 / m' if col=='H' else '离架后 / s');a.grid(alpha=.13)
  if key=='F4' and col!='H':a.axvspan(.456,.741,color='#edb57f',alpha=.19)
ax[0,0].legend();ax[2,1].axhline(0,color=K,lw=1);save(f,'flight.png')
f,ax=plt.subplots(1,2,figsize=(11,3.5))
for key,c in [('F',G),('F4',C)]:
 d=pd.read_csv(key+'_MC.csv');ax[0].hist(d.rangeCG,bins=np.arange(2.5,8,.12),color=c,label=key,alpha=.55)
 a=np.sort(d.rangeCG);ax[1].plot(a,100*np.arange(3000,0,-1)/3000,color=c,label=key)
for a,t in zip(ax,['首触航程分布 / 次','超过给定距离 / %']):
 a.grid(alpha=.15);a.set_title(t,loc='left');a.set_xlabel('从离架重心垂足量起 / m');a.legend()
save(f,'range.png')
f,ax=plt.subplots(1,2,figsize=(11,3.5))
d=pd.read_csv('pitch.csv');ax[0].plot(d.a,d.CmCG,'o-',color=C);ax[0].axhline(0,color=G);ax[0].set_xlabel('机身迎角 / °');ax[0].set_title('4 m/s 静态 Cm（重心）')
d=np.loadtxt('critical_span.csv');ax[1].plot(np.arange(1,57),d,color=C);ax[1].axhline(.9279,color=K);ax[1].set_title('0.741 s 翼段 Cl 与筛查上限');ax[1].set_xlabel('翼段序号（28 / 29 为根部）')
save(f,'pitch.png')
im=Image.open('../01_CAD/Perspective.bmp');im.thumbnail((1200,800));im.save('hero.png')

