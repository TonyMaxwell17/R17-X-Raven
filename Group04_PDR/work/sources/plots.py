import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as p, numpy as n, pandas as pd
from pathlib import Path
a=Path('R16F4_FINAL/04_Analysis')
mpl.rcParams.update({'font.size':13,'axes.spines.top':False,'axes.spines.right':False,'axes.titlelocation':'left','axes.titleweight':'bold','axes.titlepad':13})
cols=['#a95329','#007872']
def save(f,name,note):
 f.text(.02,.025,note,fontsize=10,color='#42505e');f.tight_layout(rect=[0,.07,1,1]);f.savefig('Closing04/'+name+'.png',dpi=190);p.close(f)
f,ax=p.subplots(1,2,figsize=(13,5))
for k,col in zip(['F','F4'],cols):
 d=pd.read_csv(a/(k+'_all.csv'));x=n.sort(d.scoreRail)
 assert len(x)==3000
 ax[0].hist(x,bins=n.arange(2,8.2,.12),alpha=.53,label=k,color=col)
 ax[1].plot(x,100*n.arange(3000,0,-1)/3000,label=k,color=col,lw=2.5)
for h,t,y in zip(ax,['First contact from the assumed rail line','Share reaching each distance'],['Cases per 0.12 m','Conditional share (%)']):
 h.set(title=t,ylabel=y,xlabel='Rail-referenced distance (m)',xlim=[2.9,7.7]);h.legend();h.grid(alpha=.15)
save(f,'Rail','F_all.csv and F4_all.csv | scoreRail | 3,000 paired simulations per aircraft | clean release assumed | simulated frequencies only')
f,ax=p.subplots(2,2,figsize=(13,7))
d=pd.read_csv(a/'F4_trace.csv')
for h,v,t in zip(ax.flat,['H','V','alphaW','margin'],['CG height (m)','Airspeed (m/s)','Wing angle of attack (deg)','Local lift margin (-)']):
 h.plot(d.time,d[v],color=cols[1],lw=2.6);h.set(title=t,xlabel='Time after release (s)');h.grid(alpha=.16)
 for x in [.456,.721,.741]:h.axvline(x,color='#666666',ls=':',lw=1)
 j=d[v].idxmax() if v in ['H','alphaW'] else d[v].idxmin();h.scatter(d.time[j],d[v][j],color=cols[0],zorder=5)
save(f,'Events','F4_trace.csv | 4.00 m/s, 17.4 deg, initial CG height 1.06989 m, zero pitch rate | apex 0.456 s | slowest 0.721 s | smallest margin 0.741 s')
f,ax=p.subplots(1,2,figsize=(13,5))
d=pd.read_csv(a/'cases.csv');d=d[(d.rail==17.4)&(d.q0==0)&n.isclose(d.H,1.05)]
for h,v,t in zip(ax,['rangeCG','margin'],['CG-referenced distance (m)','Minimum local lift margin (-)']):
 for k,col in zip(['F','F4'],cols):
  e=d[d.key==k].sort_values('v0').drop_duplicates('v0');assert len(e)==3
  h.plot(e.v0,e[v],'-o',color=col,lw=2.4,label=k)
  for x,y in zip(e.v0,e[v]):h.annotate(f'{y:.3f}',(x,y),xytext=(0,10 if y>=0 else -17),textcoords='offset points',ha='center',fontsize=10)
 h.set(title=t,xlabel='Release speed (m/s)',xticks=[3.5,4,4.5]);h.margins(.15,.23);h.legend();h.grid(alpha=.15)
ax[1].axhline(0,color='#444444',lw=.9)
save(f,'Speed','cases.csv | fixed initial CG height 1.050 m, 17.4 deg, zero pitch rate | lines connect sampled cases only | negative margin flags local exceedance')
