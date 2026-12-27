from R17_fit import *
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
from matplotlib.font_manager import FontProperties
fp=FontProperties(fname='C:/Windows/Fonts/msyh.ttc')
fig=plt.figure(figsize=(13.4,6.65),facecolor='#f4f7f8')
def tx(x,y,txt,size,col='#14364c',ha='left'):
 fig.text(x,y,txt,fontsize=size,fontproperties=fp,color=col,ha=ha)
tx(.043,.925,'R17    /    同一架 840 mm 等弦翼，改变装盒姿态',20)
tx(.043,.868,'F5 机身与尾翼保持不变    ·    盒内尺寸 700 × 700 × 250 mm    ·    每个视图均按比例绘制',12)
def view(L,W,h,b,ang,axes):
 ax=fig.add_axes([L,h,W,W*13.4/6.65*b[1]/b[0]])
 ax.set_aspect('equal');ax.axis('off')
 a=geom(840)@R(ang).T;a=a[:,axes];a+=(b-a.min(0)-a.max(0))/2
 ax.add_patch(Rectangle((0,0),*b,fc='white',ec='#607b89',lw=1.4))
 for i in sorted(np.unique(ids),key=lambda i:not i.startswith('Film')):
  q=a[ids==i]
  v=q[ConvexHull(q).vertices];w=i.startswith(('WR_','WL_','Film'))
  ax.fill(*v.T,fc='#aee6dc' if i.startswith('Film') else '#168e81' if w else '#e28632' if i.startswith('Hook') else '#254862',ec='#006f61' if w else '#14364c',lw=.6)
 ax.set_xlim(-12,b[0]+12);ax.set_ylim(-12,b[1]+12)
 if np.ptp(a,axis=0).max()>700:
  for x,y in [(0,a[a[:,0].argmin(),1]),(700,a[a[:,0].argmax(),1]),(a[a[:,1].argmin(),0],0),(a[a[:,1].argmax(),0],700)]:ax.plot(x,y,'o',ms=10,mec='#ca4937',mfc='none',mew=2)
for j,roll in enumerate([0,15]):
 l=.04+j*.322
 tx(l+.141,.768,['平放，转 45°','侧倾 15°，再转 45°'][j],14,ha='center')
 view(l,.282,.155,[700,700],[roll,0,45],[0,1])
 tx(l+.141,.105,['702.69 × 702.69  ·  超宽','681.52 × 683.50  ·  通过'][j],13,['#b03e2a','#007663'][j],'center')
tx(.824,.768,'侧倾后，沿盒边看',14,ha='center')
view(.685,.278,.47,[700,250],[15,0,45],[0,2])
tx(.824,.415,'占高 228.79 mm',13,'#007663','center')
tx(.69,.31,'居中时，最小单面净距',13)
tx(.69,.208,'8.25 mm',25,'#007663')
tx(.043,.028,'几何初筛   /   2,840 个离散点沿外翼延展，含挂钩占位。未计制造偏差、挠曲及新增加强件。',10,'#486777')
fig.savefig('R17_Fit.png',dpi=148)
from PIL import Image
im=Image.open('R17_Fit.png');im.thumbnail((780,400));im.save('prev.png')
