import cadquery as cq, numpy as np,matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
s=cq.importers.importStep('Fuselage.step').val()
fig=plt.figure(figsize=(13,5),facecolor='#f6f5ef')
data=[]
for a in s.Solids():
 v,f=a.tessellate(.08,.25)
 data.append((np.array([i.toTuple() for i in v])[np.array(f)],a.Volume()>14000 and a.Center().x>300))
def draw(box,axis,lim=None):
 ax=fig.add_axes(box);ax.set_aspect('equal');ax.axis('off')
 n=np.array(axis,dtype=float);n/=np.linalg.norm(n)
 u=np.cross([0,0,1],n);u/=np.linalg.norm(u)
 v=np.cross(n,u)
 items=[]
 for t,foam in data:
  p=t@np.stack([u,v,n]).T
  if lim and (p[:,:,0].max()<lim[0] or p[:,:,0].min()>lim[1]):continue
  normal=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]);normal/=np.maximum(np.linalg.norm(normal,axis=1)[:,None],1e-12)
  col=(.68+.32*abs(normal@np.array([.25,.35,.9])))[:,None]*np.array([.42,.76,.85] if foam else [.95,.69,.38])
  items.extend(zip(p[:,:,2].mean(1),p[:,:,:2],col))
 _,tri,c=zip(*sorted(items,key=lambda i:i[0]))
 ax.add_collection(PolyCollection(tri,facecolors=c,edgecolors=c,linewidth=.23));ax.autoscale_view()
 if lim:ax.set(xlim=lim[:2],ylim=lim[2:])
draw([0,.31,1,.48],[-.22,-1,.7])
draw([.03,.025,.94,.28],[0,-1,0])
fig.text(.045,.925,'AG03   /   NACA 0006',size=23,weight='bold',color='#183445')
fig.text(.046,.86,'FUSELAGE V2     /     550 mm     /     26 components     /     side sheet 0.8 mm',size=11,color='#395965')
fig.text(.77,.924,'MMME1050   ·   BALSA',size=12,color='#395965')
plt.savefig('Preview.png',dpi=155)
