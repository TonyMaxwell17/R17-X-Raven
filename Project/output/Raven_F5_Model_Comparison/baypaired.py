from pathlib import Path
s=Path(__file__).with_name('baycompare.py').read_text(encoding='utf8').split("from scipy.integrate import solve_ivp")[0]
exec(s)
getderiv=c3.deriv_gen
rot=c3.rot
@njit(cache=False)
def getbottom(plane,p,theta):
 cs=np.cos(theta);sn=np.sin(theta);bottom=-1.e8;dx=0.
 for i in range(len(plane)):
  xi=plane[i,0]+.001*p[1]; zi=plane[i,2]+.001*p[2]
  ht=-sn*xi+cs*zi
  if ht>bottom:bottom=ht;dx=cs*xi+sn*zi
 return bottom,dx
@njit(cache=False)
def planar_fixed(p,z,B,state,CL,CD,al,dt):
 # projection into vertical x-z plane; deterministic launch phases have no cross-flow
 x=state[0];h=-state[2]
 V=np.sqrt(state[3]**2+state[5]**2);ga=np.arctan2(-state[5],state[3])
 factor=.6*p[39]/(.001*p[0]);g0=9.80665
 above=h-getbottom(B,p,ga+al)[0]
 warning=0.
 for i in range(int(6./dt)):
  if V<1.46 or V>4.86:warning=1.
  vm=V+.5*dt*(-factor*CD*V*V-g0*np.sin(ga))
  gm=ga+.5*dt*(factor*CL*V-g0*np.cos(ga)/V)
  V+=dt*(-factor*CD*vm*vm-g0*np.sin(gm))
  if V < .25: return -1.,-1.,1.
  g2=ga+dt*(factor*CL*vm-g0*np.cos(gm)/vm)
  hx=dt*vm*np.cos(gm);dh=dt*vm*np.sin(gm)
  if h+dh<.6:
   height,dist=getbottom(B,p,g2+al);nxt=h+dh-height
   if nxt<=0.:
    lo=0.;hi=1.
    for it in range(16):
     fr=(lo+hi)/2
     height,dist=getbottom(B,p,ga+(g2-ga)*fr+al)
     if h+fr*dh>height:lo=fr
     else:hi=fr
    return x+fr*hx+dist-z[7],(i+fr)*dt+.36,warning
  ga=g2;x+=hx;h+=dh
 return -1.,-1.,1.
@njit(cache=False,parallel=True)
def comp(Q,Z,Br,B,geom,args,dt):
 arr=np.zeros((len(Q),16))
 for i in prange(len(Q)):
  p=Q[i];z=Z[i]
  y,lc,pn=launch_gen(p,z,Br[i],geom[0],geom[1],geom[2],geom[3],geom[4],geom[5],geom[6],geom[7],25.,True,.0005,8.,B,*args)
  der,v,a,b,margin,powr,CL,CD,cm=getderiv(y,p,z,*args)
  # get static coefficients at actual effective angle, at split, then freeze CL and CD
  cl,cd,k,mg=aero_gen(p,v,a+z[3],0.,*args,True)
  score,t,w=planar_fixed(p,z,B,y,cl,cd,a*RAD,dt)
  arr[i,0]=score;arr[i,1]=t;arr[i,2]=w;arr[i,3]=v;arr[i,4]=a;arr[i,5]=b;arr[i,6]=y[10];arr[i,7]=cl;arr[i,8]=cd;arr[i,9]=k
  arr[i,10]=np.arctan2(-y[5],y[3])/RAD;arr[i,11]=y[0];arr[i,12]=-y[2]
  # keep instantaneous dynamic CL and CD constant to test effect of using static rate
  score2,t2,w2=planar_fixed(p,z,B,y,CL,CD,a*RAD,dt);arr[i,13]=score2;arr[i,14]=w2
  arr[i,15]=lc[9]
 return arr
def summ(nm,params,fn):
 arch=np.load(arc/(fn+'_fine.npz'))
 Q,Z,B,Br,geom=[arch[k] for k in ('Q','Z','B','BRAKES','geom')]
 ar=params[-1]
 fl=arch['fl'];r=comp(Q,Z,Br,B,geom,ar,.0005)
 print(nm,"verify launch",np.max(abs(r[:,15]-arch['lc'][:,9])))
 rr=comp(Q[::50],Z[::50],Br[::50],B,geom,ar,.00025)
 print("conv",np.max(abs(rr[:,0]-r[::50,0])))
 print("initial t360",np.percentile(r[:,3:11],[10,50,90],axis=0))
 for tag,mask in [('all',np.ones(len(Q),bool)),('in-model',(fl[:,7]<.5)&(r[:,15]<.5)&(r[:,2]<.5)&(fl[:,0]==0)&(r[:,0]>0)),('cg+model',(fl[:,7]<.5)&(r[:,15]<.5)&(r[:,2]<.5)&(fl[:,0]==0)&(r[:,0]>0)&(Q[:,1]>=45.75)&(Q[:,1]<=46.5))]:
  if mask.sum()==0:continue
  print(nm,tag,mask.sum())
  v6=fl[mask,2];v2=r[mask,0];w2=r[mask,13]
  for what,e in [('dynamic',v6),('static',v2),('frozenForce',w2),('diff',v2-v6),('dynamicDiff',w2-v6)]:
   print(what,np.percentile(e,[0,10,50,90,100]),'overest count',np.sum(e>0.),'10m',np.sum(e>=10.))
  print('warnings static',int(r[mask,2].sum()),int(r[mask,14].sum()))
 pd.DataFrame(dict(idx=arch['idx'],V0=Q[:,11],Xcg=Q[:,1],six=fl[:,2],two=r[:,0],diff=r[:,0]-fl[:,2],two_dynfreeze=r[:,13],ang=r[:,4],q=r[:,6],warn2=r[:,2],warn6=np.maximum(r[:,15],fl[:,7]))).to_csv(OUT/('compare'+nm+'.csv'),index=False)
 return fl[:,2],r[:,0],r[:,13]
a=summ('A',a_inputs,'A')
f=summ('F5',F5params,'F5')
for i in [0,1,2]:
 print(i,np.sum(a[i]>f[i]),'disagree',np.sum((a[i]>f[i])!=(a[0]>f[0])))
