"""Diagnostic flight plots from saved trajectories, with independent 2D screening."""
from pathlib import Path
import os,sys,csv
base=Path(__file__).resolve().parent
os.chdir(base)
sys.path.insert(0,str(base.parents[2]/'tmp/avenv/Lib/site-packages'))
os.environ['MPLCONFIGDIR']=str(base.parent/'R14'/'mpl')
import matplotlib
matplotlib.use('Agg')
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties
from matplotlib.ticker import MultipleLocator
cn=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
def F(size):
 p=cn.copy(); p.set_size(size);return p
colors=['#446384','#086963','#c3542f','#837341']
keys=['R13S','R14','R14S','R14_trial']
names=['R13S   36.06 g','R14   41.07 g','R14S   49.48 g','R14   42.67 g  首飞']
fig=plt.figure(figsize=(13.6,7),dpi=140)
grid=fig.add_gridspec(2,2,left=.066,right=.965,top=.84,bottom=.136,wspace=.26,hspace=.49,width_ratios=[1.62,1])
fig.text(.066,.928,'Group 4     /     R14     航程与低速升力余量',fontproperties=F(20),color='#132b41')
fig.text(.066,.877,'离架 4.0 m/s    ·    轨迹仰角 17.4°    ·    初始重心高 1.05 m    ·    室内静风    ·    计算结果，未经试飞标定',fontproperties=F(11),color='#42586b')
ax=fig.add_subplot(grid[0,0]);bx=fig.add_subplot(grid[1,0]);cx=fig.add_subplot(grid[:,1])
for item in (ax,bx,cx):
 item.spines[['top','right']].set_visible(False)
 item.spines[['left','bottom']].set_color('#b8c3cd')
 item.tick_params(colors='#41586b')
 item.grid(axis='y',lw=.6,color='#dce3e8')
 item.set_axisbelow(True)
rows=list(csv.DictReader(open('stripcheck.csv')))
for i,(k,name,col) in enumerate(zip(keys,names,colors)):
 t=np.loadtxt('../'+k[:3]+'/flight/trajectory_'+k+'.csv',delimiter=',',skiprows=1)
 off=[(0,13),(0,-7),(0,4),(0,6)][i]
 ax.plot(t[:,1],t[:,7],color=col,linewidth=1.8,label=name,ls=['--','-','-.',':'][i])
 bx.plot(t[:,1],t[:,3],color=col,linewidth=1.8,ls=['--','-','-.',':'][i])
 q=next(r for r in rows if r['stage']=='slow' and r['variant']==k)
 x=3-i
 lo,hi,need=[float(q[j]) for j in ['peak9','peak5','local_cl']]
 cx.plot([lo,hi],[x,x],lw=4,color='#b9ccd8',solid_capstyle='round')
 cx.scatter([lo,hi],[x,x],s=44,color='#486882',marker='|',zorder=4)
 cx.scatter(need,x,marker='D',s=50,color=col,zorder=5)
 cx.text(.708,x+.26,name,fontproperties=F(10),color=col)
 cx.text(.708,x-.26,'需求 %.2f     样本峰值 %.2f – %.2f'%(need,lo,hi),fontproperties=F(9),color='#3f5364')
for a,title in [(ax,'机体最低点离地间隙  /  m'),(bx,'速度  /  m/s')]:
 a.set_title(title,loc='left',fontproperties=F(11),pad=8);a.set_xlim(0,15);a.set_xticks(np.arange(0,16,1))
ax.set_ylim(0,1.55);bx.set_ylim(1.9,4.65)
bx.set_xlabel('重心水平位移  /  m',fontproperties=F(10))
cx.set_title('最低速度附近的高载荷翼段',loc='left',fontproperties=F(11),pad=8)
cx.set_xlim(.70,1.26);cx.set_ylim(-.51,3.57);cx.set_yticks([])
cx.set_xlabel('局部升力系数    ◆ 需求    ━ XFOIL 两种转捩设置',fontproperties=F(9))
ax.legend(ncol=2,frameon=False,prop=F(8),loc='upper right',handlelength=2.9)
fig.text(.066,.032,'左图止于机体首触地，横轴以重心计。右图比较局部翼段的升力需求与二维计算峰值，未给轨迹强行施加失速修正。',fontproperties=F(9),color='#46596a')
fig.savefig('comparison.png')

