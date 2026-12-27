from design import *
from scipy.spatial import ConvexHull
import json
# NED, forward-right-down, coordinates in m; CAD X aft and Z up
def shapes(key):
 d=np.load(key+'pts.npz');p=d['p'];i=ConvexHull(p).vertices
 return np.ascontiguousarray(p[i]*[-.001,.001,-.001]),d['id'][i]
def config(k):
 if k=='F':p=point(np.loadtxt('state.txt'),-7.5)
 if k=='F4':p=point(np.loadtxt('state4.txt'),-8.1,.55);p[37]=12;p[36]=-32
 if k=='D':p=point([45.91644267,42.64986272,-.32354383,.000704232009],-7.5);p[37]=38.5
 if k=='C':p=point([42.43620724,42.62694626,8.18615516,.00081491202],-7.5);p[37]=-295.58
 return p
def inertia(k):
 if k in ['F','F4']:
  j=np.array(json.load(open('mass4.json' if k=='F4' else 'mass.json'))['loaded']['J']);return [j[0,0],j[2,2],j[0,2]]
 # common wings dominate roll, yaw via parallel axis approximation
 return [.001,.001+config(k)[3]-.000025,0.]
G=17.4*rad
@njit(cache=False)
def rot(y):
 p,t,u=y[6],y[7],y[8];a,b=m.sin(p),m.cos(p);c,d=m.sin(t),m.cos(t);e,f=m.sin(u),m.cos(u)
 return np.array([[f*d,f*c*a-e*b,f*c*b+e*a],[e*d,e*c*a+f*b,e*c*b-f*a],[-c,d*a,d*b]])
@njit(cache=False)
def deriv(y,P,Z):
 R=rot(y);U=R.T@y[3:6];v=np.sqrt(U@U);a=m.atan2(U[2],U[0]);b=m.asin(U[1]/v)
 p,q,r=y[9:12];L,D,K,margin,ct,ae,pk=aero(P,v,a/rad+Z[3],q,True)
 D=D*(1+P[18])+P[14]
 # finite aspect ratio side force of fin, sidewash and small-disturbance dihedral model
 ph=.694*p/(2*v);rh=.694*r/(2*v)
 Y=-.1772*(b-2*.277/.694*rh)
 Cl=-.0927*b-.59*ph+.15*L*rh-.25*1.8*Z[4]*rad
 Cn=.0648*(b-2*.277/.694*rh)-.012*rh
 if P[37]==12:
  Y=-.17730*(b-2*.277/.694*rh)
  Cl=-.09302*b-.59*ph+.15*L*rh-.45*Z[4]*rad
  Cn=.06536*(b-2*.277/.694*rh)-.012*rh
 ca,sa,cb,sb=m.cos(a),m.sin(a),m.cos(b),m.sin(b)
 Q=.6*.10757*v*v
 acc=R@np.array([-D*ca*cb+L*sa-Y*ca*sb,-D*sb+Y*cb,-D*sa*cb-L*ca-Y*sa*sb])*Q/(.001*P[0])
 acc[2]+=g
 ix,iz,ixz=Z[:3];iy=P[3];hx=ix*p+ixz*r;hz=iz*r+ixz*p
 mx=.694*Q*Cl-q*hz+r*iy*q;my=.155*Q*K-r*hx+p*hz;mz=.694*Q*Cn-p*iy*q+q*hx
 den=ix*iz-ixz*ixz;w=q*m.sin(y[6])+r*m.cos(y[6])
 dy=np.empty(12);dy[:3]=y[3:6];dy[3:6]=acc
 dy[6]=p+w*m.tan(y[7]);dy[7]=q*m.cos(y[6])-r*m.sin(y[6]);dy[8]=w/m.cos(y[7])
 dy[9]=(mx*iz-mz*ixz)/den;dy[10]=my/iy;dy[11]=(mz*ix-mx*ixz)/den
 return dy,v,a/rad,b/rad,margin,D*Q*v,L,D,K
@njit(cache=False)
def run(P,Z,B,dt,tr):
 G=P[12]*rad
 mn=99.;dur=0.;mq=0.;deep=0.;period=0.;nz=0.;negative=0.
 y=np.zeros(12);y[2]=-P[13];y[3]=P[11]*m.cos(G);y[5]=-P[11]*m.sin(G);y[7]=G+P[15]*rad
 y[8]=Z[8];y[9]=Z[5];y[10]=P[16]*rad;y[11]=Z[6]
 e0=P[0]*.001*(g*P[13]+P[11]**2/2);work=0.;outside=0.;stall=0.;amax=-99.;roll=0.;flag=1.;touch=-1
 prev=y.copy();gap=2.;last=0.;res=0.;N=0;dist=0.;minv=10.;peak=0.
 for k in range(int(5/dt)):
  d,v,a,b,margin,power,L,D,K=deriv(y,P,Z)
  t=k*dt;N=k+1;amax=max(amax,a);roll=max(roll,abs(y[6]/rad));minv=min(v,minv);peak=max(peak,-y[2])
  mn=min(mn,margin);mq=max(mq,abs(y[10]));nz=max(nz,abs(.6*.10757*v*v*L/(g*P[0]*.001)))
  if margin<0:dur+=dt
  if a+Z[3]<-8:negative+=dt
  period=period+dt if a+Z[3]>12 else 0.;deep=max(deep,period)
  if a+Z[3]>12 or a+Z[3]<-18 or v<1.46 or v>4.86 or abs(b)>10:outside=1.
  if margin<0 or a+Z[3]>12:stall=1.
  if len(tr)>0:tr[k,:]=np.array([t,y[0],y[1],-y[2],v,a,b,y[6]/rad,y[7]/rad,y[8]/rad,y[9],y[10],y[11],L,D,K,margin])
  if a+Z[3]<-18 or abs(a)>36 or abs(y[7])>1.35 or v<1.25 or power<0 or not np.isfinite(v):flag=2.;break
  if -y[2]<.52:
   R=rot(y);best=-2.;idx=-1
   for j in range(len(B)):
    h=R[2,0]*(B[j,0]+P[1]*.001)+R[2,1]*B[j,1]+R[2,2]*(B[j,2]+P[2]*.001)
    if h>best:best=h;idx=j
   clear=-y[2]-best
   if clear<=0.:
    f=gap/(gap-clear);y=prev+f*(y-prev);t=t-dt+f*dt;work-=(1-f)*last
    R=rot(y);dist=y[0]+R[0,0]*(B[idx,0]+P[1]*.001)+R[0,1]*B[idx,1]+R[0,2]*(B[idx,2]+P[2]*.001)
    flag=0.;touch=idx;break
   gap=clear
  prev=y.copy()
  z=deriv(y+.5*dt*d,P,Z);last=z[5]*dt;work+=last;y+=dt*z[0]
 res=(P[0]*.001*(-g*y[2]+.5*(y[3:6]@y[3:6]))+work-e0)/e0
 return np.array([flag,dist,dist-Z[7] if not flag else 0.,y[0],y[1],t,touch,y[6]/rad,y[7]/rad,y[8]/rad,amax,roll,minv,peak,stall,outside,res,N,mn,dur,mq,deep,1.*(deep>=.10 or amax>18),np.sqrt(y[3:6]@y[3:6]),y[5],-m.atan2(y[5],m.hypot(y[3],y[4]))/rad,1.*(y[5]>2 or y[7]<-25*rad),nz,negative,amax+2+Z[3]])
@njit(parallel=True,cache=False)
def sim(A,Z,B):
 o=np.zeros((len(A),30));tr=np.empty((0,17))
 for j in prange(len(A)):o[j]=run(A[j],Z[j],B,.002,tr)
 return o
fields6='fail rangeCG scoreRail cgTravel lateral time touch roll pitch yaw alphaMax rollMax vmin hmax liftLimit outside residual n margin seconds qmax deepSeconds globalProxy Vend down gammaEnd dive nPeak negBlendSec alphaWmax'.split()
tracecols='time X Y H V alpha beta roll pitch yaw p q r CL CD Cm margin'.split()
def normal(k):return np.array([*inertia(k),0.,0.,0.,0.,.34*m.cos(G)])


