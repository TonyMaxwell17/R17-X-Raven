from flight6 import *
from itertools import product
N=3000;gen=np.random.default_rng(16064)
U=lambda l,h:gen.uniform(l,h,N)
R=lambda v:gen.normal(0,v,N)
s=pd.DataFrame(dict(mass=R(.55),cg=R(.5),inertia=U(.93,1.07),wing=R(.13),tail=R(.1),twist=R(.15),diff=R(.2),drag=U(.02,.15),extra=U(.006,.012),limit=R(.04),damp=U(.8,1.2),speed=gen.triangular(3.5,4,4.5,N),angle=R(.30),height=U(.106,.126),q=R(.22),p=U(-.2,.2),r=U(-.2,.2),brake=U(.08,.12),delay=U(.020,.050),skew=U(0,.010),drop=U(.010,.015),rebound=U(.005,.010),beta=R(1.),moment=R(.0008),te=U(.85,1.1)))
s.to_csv('samples.csv',index=False)
summary=[];cases=[];modes=[]
def height(G):return 1.05-.34*np.sin(G)+.116/np.cos(G)
for key in ['F','F4']:
 B,names=shapes(key);P=config(key);z=normal(key)
 z=np.r_[z,0.]
 for v,ga,q in product([3.5,4,4.5],[17,17.4],[0,-.15,.15,-.5,.5,1.2]):
  nom=v==4 and ga==17.4 and q==0
  for ht,dt in [(1.05,.001),(height(ga*rad),.001)]+([(height(ga*rad),.0005),(height(ga*rad),.002)] if nom else []):
   p=P.copy();p[[11,12,13,16]]=v,ga,ht,q/rad;z[7]=.34*np.cos(ga*rad)
   tr=np.zeros((10001,17));o=run(p,z,B,dt,tr)
   cases.append([key,v,ga,q,ht,dt,*o,names[int(o[6])] if o[6]>=0 else 'none'])
   if nom and ht!=1.05 and dt==.001:
    t=pd.DataFrame(tr[:int(o[17])],columns=tracecols);t['alphaW']=t.alpha+2;t['gamma']=t.pitch-t.alpha;t['adot']=t.q-np.gradient(t.gamma*rad,dt)
    t.to_csv(key+'_trace.csv',index=False)
    print(key,o,flush=True)
 p=P.copy();st=steadystate(p)
 def rhs(y):
    v,gam,a,q=y;L,D,K,*_=aero(p,v,a/rad,q,False);Q=.6*.10757*v*v;M=p[0]/1000
    dg=(Q*L/M-g*np.cos(gam))/v
    return np.array([-Q*(D+p[14])/M-g*np.sin(gam),dg,q-dg,Q*.155*K/p[3]])
 y=np.array([st[0],-np.arctan(st[3]/st[2]),st[1]*rad,0.])
 J=np.column_stack([(rhs(y+e)-rhs(y-e))/2e-5 for e in np.eye(4)*1e-5])
 f=.6*.10757*y[0]**2*.155/p[3]
 cma=J[3,2]/f;cmq=J[3,3]*2*y[0]/(.155*f)
 modes.append([key,*st,cma,cmq,*np.linalg.eigvals(J)])
 print(modes[-1],flush=True)
 Q=np.tile(P,(N,1));Z=np.tile(z,(N,1))
 Q[:,0]+=s.mass;Q[:,1]+=s.cg;Q[:,3]*=s.inertia
 Q[:,10]=P[10]+s['tail']-s.wing-.5*s.twist
 Q[:,11]=s.speed;Q[:,13]=1.05-.34*np.sin(G)+s.height/np.cos(G);Q[:,14]=s.extra;Q[:,15]+=s.angle;Q[:,16]=s.q/rad
 Q[:,18]=s.drag;Q[:,19]=s.damp;Q[:,25]=s.limit;Q[:,26]=s.moment;Q[:,27]=s.te
 Z[:,:3]*=s.inertia.values[:,None];Z[:,3]=s.wing+.5*s.twist;Z[:,4]=s['diff'];Z[:,5]=s.p;Z[:,6]=s.r;Z[:,8]=-s.beta*rad
 np.savez(key+'_inputs.npz',Q=Q,Z=Z)
 o=sim(Q,Z,B)
 d=pd.DataFrame(o,columns=fields6);d['part']=[names[int(i)] if i>=0 else 'none' for i in d.touch]
 d['launchV']=Q[:,11];d['CG']=Q[:,1];d['sample']=np.arange(N)
 d['struct3g']=d.nPeak>3;d['itExtrap']=abs(Q[:,10]-P[10])>.3
 d.to_csv(key+'_MC.csv',index=False)
 d.describe(percentiles=[.1,.5,.9]).T.to_csv(key+'_stats.csv')
 for measure in ['rangeCG','scoreRail']:
  x=d[measure];summary.append([key,measure,x.mean(),*np.percentile(x,[10,50,90]),x.max(),*[(x>v).mean() for v in range(5,11)],d.liftLimit.mean(),d.outside.mean(),d.fail.sum(),abs(d.residual).max(),d.globalProxy.sum(),d.dive.sum(),d.struct3g.sum()])
 print(key,d.part.value_counts().head(5),flush=True)
pd.DataFrame(cases,columns=['key','v0','rail','q0','H','dt',*fields6,'part']).to_csv('cases.csv',index=False)
pd.DataFrame(modes,columns='key V alpha CL CD LD Cm SM CT margin ae Cma Cmq l1 l2 l3 l4'.split()).to_csv('modes.csv',index=False)
a=pd.DataFrame(summary,columns='key basis mean P10 median P90 max gt5 gt6 gt7 gt8 gt9 gt10 liftLimit outside failed Emax globalProxy dive struct3g'.split());a.to_csv('summary.csv',index=False);print(a.round(5).to_string(index=False))

