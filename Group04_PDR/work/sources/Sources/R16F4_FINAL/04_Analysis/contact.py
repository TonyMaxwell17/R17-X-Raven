from flight6 import *
from itertools import product
@njit
def screen(P,Z,br,delay,skew,drop,reb,B):
 v=P[11];ang=-P[15]*rad;sg=m.sin(G);cg=m.cos(G)
 y=np.zeros(12);y[3]=v*cg;y[5]=-v*sg;y[7]=G-ang;y[9:12]=[Z[5],P[16]*rad,Z[6]]
 # yaw offset is imposed in flight only. Initial contacts aligned to rail here
 R=rot(y);down=np.array([sg,0.,cg]);fwd=np.array([cg,0.,-sg])
 h=-.95 if P[37]==12 else -.65
 sole=h+2*m.tan(ang)
 bases=np.array([[-182.,0.,-26.],[126.,160.,sole],[126.,-160.,sole],[P[37],0.,-32.]])
 C=np.array([P[1],0.,P[2]]);flip=np.array([-1.,1.,-1.])
 loc=(bases-C)*flip@R.T
 loc[0]+=8*R[:,2];loc[1]+=8*down;loc[2]+=8*down
 gaps=np.full(13,999.);tstep=.001
 for i in range(1,161):
  t=i*tstep
  y+=tstep*deriv(y+.0005*deriv(y,P,Z)[0],P,Z)[0]
  rr=rot(y)
  b=min(2*br/v,t);car=1000*(v*b-v*v*b*b/(4*br))
  shift=fwd*car-1000*y[:3]
  if i%4==0:
   # continuous track plane, up to rail end; evaluate hull vertices & conservative infinite-plane minimum
   proj=rr.T@down
   h=(P[13]-1.05+.34*m.sin(G))*m.cos(G)*1000-1000*(y[:3]@down)
   along=rr.T@fwd
   behind=340-(P[13]-1.05+.34*m.sin(G))*m.sin(G)*1000-1000*(y[:3]@fwd)
   # certified lower bound within the finite rail via weak duality: s>=0 behind rail end
   u0=u1=u2=u3=u4=9999.
   for k in range(len(B)):
    g0=h-proj[0]*(B[k,0]*1000+C[0])-proj[1]*1000*B[k,1]-proj[2]*(B[k,2]*1000+C[2])
    sk=behind-along[0]*(B[k,0]*1000+C[0])-along[1]*1000*B[k,1]-along[2]*(B[k,2]*1000+C[2])
    u0=min(u0,g0);u1=min(u1,g0-.1*sk);u2=min(u2,g0-.15*sk);u3=min(u3,g0-.2*sk);u4=min(u4,g0-.3*sk)
   gaps[9]=min(gaps[9],u0);gaps[12]=min(gaps[12],max(u0,u1,u2,u3,u4))
  for j in range(4):
   for trial in range(2):
    ds=0. if trial==0 else 1000*drop*min(1.,t/(delay+skew*(j==2)))
    x,u,z=((loc[j]+shift+ds*down)@rr)*flip+C
    if j==0 and trial and i<=50:gaps[10]=min(gaps[10],-34-z)
    if j==3 and trial and x-P[37]>=.5 and gaps[11]==999.:gaps[11]=-32-z
    if j==0 and x<355 and abs(u)<17:
     fl=-26. if x<200 else -26+17*(x-200)/154.75
     gaps[trial]=min(gaps[trial],fl-z-8)
     if x>P[37]-25 and x<P[37]+25 and abs(u)<13:gaps[4+trial]=min(gaps[4+trial],-35-z-8)
    if j==1 or j==2:
     dx=x-126;dz=z-sole
     d=dx*m.cos(ang)-dz*m.sin(ang);n=-dx*m.sin(ang)-dz*m.cos(ang)
     gap=m.hypot(max(0.,d-2/m.cos(ang),-16/m.cos(ang)-d),n)-8
     if abs(abs(u)-160)<16:gaps[2+trial]=min(gaps[2+trial],gap)
    if j==3 and trial and t>=delay and gaps[6]==999.:
     gaps[6]=x-P[37];gaps[7]=-32-z;gaps[8]=-32-z-1000*reb
 return gaps
s=pd.read_csv('samples.csv')
rows=[]
for key in ['F','F4']:
 P=config(key);M,X,Z,I=P[:4];M*=.001
 A=-P[15]*rad
 def R(x,z):
  return (x-X)*np.cos(A)-(z-Z)*np.sin(A),(x-X)*np.sin(A)+(z-Z)*np.cos(A)
 sf,hf=R(-182,-26);sr,hr=R(126,(-.95 if key=='F4' else -.65)+2*np.tan(A));sh,hh=R(P[37],-32)
 ds=sr-sf
 print(key,sf,hf,sr,hr,sh,hh,ds,hr-hf,(hr-hf)/np.cos(G),flush=True)
 for v,acc in product([0.,2.,3.5,4.,4.5],[0.,5.,10.,15.]):
  qS=.6*.10757*v*v
  L,D,K,*_=aero(P,max(v,1),P[15],0.,True)
  F=M*(acc+g*m.sin(G))+qS*(D+.008);N=M*g*m.cos(G)-qS*L
  mom=-F*hh+qS*155*K
  nr=(mom-sf*N)/ds;nf=N-nr
  rows.append([key,v,acc,F,N,mom,nf,nr,int(min(nr,nf)<0),((sr*N-qS*155*K)/(-hh)-qS*(D+.008))/M-g*m.sin(G)])
 u=np.load(key+'_inputs.npz');Q=u['Q'];zs=u['Z']
 B,_=shapes(key)
 vals=[screen(p,z,b,d,k,h,r,B) for p,z,b,d,k,h,r in zip(Q,zs,s.brake,s.delay,s['skew'],s['drop'],s.rebound)]
 out=pd.DataFrame(vals,columns='frontFixed frontDrop rearFixed rearDrop hookFrontFixed hookFrontDrop pinLag pinDrop pinRebound trackLower front50 pinAtSlack finiteLower'.split())
 out['pin12Risk']=(out.pinDrop<12)&(out.pinLag<21)
 out['gapRisk']=out[['frontDrop','rearDrop','hookFrontDrop']].min(axis=1)<-.05
 out['sample']=np.arange(len(out))
 out.to_csv(key+'_clearance.csv',index=False)
 print(out.iloc[:,:9].quantile([0,.5,1]).round(2).to_string(),out.pin12Risk.sum(),out.gapRisk.sum(),flush=True)
 print('extra',out.iloc[:,9:13].quantile([0,.5,1]),(out.front50<-.05).sum(),(out.finiteLower<0).sum())
 combined=pd.read_csv(key+'_MC.csv').merge(out,on='sample')
 combined.to_csv(key+'_all.csv',index=False)
 print('nom',screen(P,np.r_[normal(key),0.],.1,.035,.005,.0125,.0075,B))
pd.DataFrame(rows,columns='key v a drive N torqueNmm front rear separation aMax'.split()).to_csv('reaction.csv',index=False)


