import numpy as np,pandas as pd
from pathlib import Path
here=Path(__file__).resolve().parent
geom={"G":(155,286,52,270,56,48,112,3)}
from numba import njit,prange
import math as m
g=9.80665
rad=np.pi/180
d=pd.read_csv(here/'polars.csv')
T=np.ascontiguousarray(d[['CL','CD0','CDi','Cm','CZ','CT','peak']+['s'+str(i) for i in range(56)]].values.reshape(len(geom),3,10,63))
assert list(d.it[::10])==[0,-1,1] and T.shape==(1,3,10,63)
assert list(d.tag[::30])==list(geom)
NEG=np.loadtxt(here/"neg.csv",delimiter=",")
F4=np.load(here/'new.npz')
grid,base4,rate4=F4['a'],F4['b'],F4['r']
LIMS=np.array([[.6685,.7752,.868,.9279],[.9004,.9397,.9722,1.0083]])
@njit(cache=False)
def atRe(y,re):
    if re<=18000:return y[0]+max(0.,(re-14000)/4000)*(y[1]-y[0])
    if re<=23000:return y[1]+(re-18000)/5000*(y[2]-y[1])
    return y[2]+min(1.,(re-23000)/6000)*(y[3]-y[2])
@njit(cache=False)
def aero(P,v,A,q,soft):
 mass,x,z,I,f,c,b,h,arm,iw,it=P[:11]
 damp,model,kL,k1,k2,visc,db,dm,dtail=P[19:28]
 r=b*h/(694*c);vh=r*arm/c
 u=max(0.,min(8.999999,(A+12)/4 if A<0 else 3+A/2))
 j=int(u);s=u-j;f=int(f)
 a=T[f,0,j];aa=T[f,0,j+1];ii=1 if it<0 else 2;b0=T[f,ii,j];bb=T[f,ii,j+1]
 t=abs(it)
 k0=(1-t)*(1-s);k1a=(1-t)*s;k2a=t*(1-s);k3=t*s
 if A< -12:
    n=0 if A< -15.4 else 1
    frac=(A+18)/2.6 if n==0 else (A+15.4)/3.4
    frac=max(0.,min(1.,frac))
    off=NEG[n]*(1-frac)+(NEG[1] if n==0 else .4*T[f,0,0]+.6*T[f,2,0])*frac-(.4*T[f,0,0]+.6*T[f,2,0])
    a=a+off;b0=b0+off
 if P[37]==12:
    ix=min(10,max(0,np.searchsorted(grid,A)-1))
    frac=max(0.,min(1.,(A-grid[ix])/(grid[ix+1]-grid[ix])))
    rate=(1-frac)*rate4[ix]+frac*rate4[ix+1]
    a=(1-frac)*base4[ix]+frac*base4[ix+1]+(it-.55)*rate
    aa=a;b0=a+rate;bb=b0;s=0.;ii=2;k0=1.;k1a=k2a=k3=0.
 L0=0.;D0=0.;Di=0.;Cm=0.;fz=0.;ct0=0.;pk=0.
 for k in range(7):
    y=k0*a[k]+k1a*aa[k]+k2a*b0[k]+k3*bb[k]
    if k==0:L0=y
    elif k==1:D0=y
    elif k==2:Di=y
    elif k==3:Cm=y
    elif k==4:fz=y
    elif k==5:ct0=y
    else:pk=y
 slope=((a[5]-b0[5])*(1-s)+(aa[5]-bb[5])*s)
 if ii==2:slope=-slope
 re=v*1.2*c*.001/1.81e-5
 limit=atRe(LIMS[int(model)],re)+db
 loss=0.;extra=0.
 if soft and (pk>limit or A< -4.):
    for k in range(7,63):
        loc=k0*a[k]+k1a*aa[k]+k2a*b0[k]+k3*bb[k]
        de=max(0.,loc-limit)+min(0.,loc-P[31])
        loss+=de;extra+=abs(de)*(k1+k2*abs(de))
    loss*=kL/56;extra/=56
    if P[28]<0 and pk>limit:
        de=pk-limit;loss=kL*de;extra=de*(k1+k2*de)
 w=min(1.,max(0.,(-8.-A)/8))
 # negative incidence, separated cross-flow scenario. No pitch benefit from assuming a programmed impulse.
 ctlim=P[30]
 dq=damp*q*(arm+c/4-x)*.001/(rad*v)
 ct=max(-ctlim,min(ctlim,(ct0+slope*(dq+5.45*max(0.,P[28])*loss))*dtail))
 sn=m.sin(A*rad);cs=m.cos(A*rad)
 wing=L0-r*ct0-loss
 dw=(max(-18.,min(12.,A))+it-ct0/slope-5.45*loss)*rad
 drag=D0*(3.75/v)**.4+Di+extra+r*((ct**2-ct0**2)*h/b/(m.pi*.85)+dw*(ct-ct0))
 C25=Cm+.25*fz+vh*ct0
 if w>0:
    aa0=(A+iw)*rad
    wing=wing*(1-w)+w*P[32]*m.sin(2*aa0)
    drag=drag*(1-w)+w*(.09+1.9*m.sin(aa0)**2+.08*r)*P[33]
    C25=C25*(1-w)+w*P[34]
 L=wing+r*ct
 drag+=visc*min(1.,(wing/.6)**2)+P[35]
 K=C25+dm-vh*ct+(x/c-.25)*(L*cs+drag*sn)-z/c*(drag*cs-L*sn)
 if A>12:
    w=min(1.,(A-12)/12)
    L=(1-w)*L+w*m.sin(2*A*rad)
    drag=(1-w)*drag+w*(.08+1.7*sn*sn)
    K=(1-w)*K+w*(-.22*m.sin(2*A*rad)-.005*dq)
 return L,drag,K,limit-pk,ct,A,pk

@njit(cache=False)
def trim(P,v):
    a=3.
    for _ in range(8):
        s=aero(P,v,a,0.,False)[2]
        f=(aero(P,v,a+.05,0.,False)[2]-aero(P,v,a-.05,0.,False)[2])/.1
        if abs(f)<1e-6:break
        a=min(10.,max(-3.,a-s/f))
        if abs(s)<1.e-9:break
    return a
@njit(cache=False)
def steadystate(P):
    v=3.4
    for _ in range(8):
        a=trim(P,v)
        L,D,K,margin,ct,ae,peak=aero(P,v,a,0.,False)
        drag=D*(1+P[18])+P[14]
        v=m.sqrt(P[0]*.001*g/(.6*.000694*P[5]*m.hypot(L,drag)))
    lo=aero(P,v,a-.25,0.,False)
    hi=aero(P,v,a+.25,0.,False)
    return np.array([v,a,L,drag,L/drag,K,-(hi[2]-lo[2])/(hi[0]-lo[0]),ct,margin,ae])
@njit(cache=False)
def fly(P,mode,dt,trace):
    # mode 0: instantaneous trim, 1: clean pitch without clipping, 2: soft-stall pitch
    mass,x,z,I,f,c,b,h,arm,iw,it,v,angle,H,add,A,qn,J,E=P[:19]
    q=qn*rad+J*.001*((z-P[36])*m.cos(A*rad)-(x-P[37])*m.sin(A*rad))/I
    gam=angle*rad;X=0.;al=A*rad
    S=.000694*c
    end=arm+c/4-h/4+59
    # Lower hull stations from STEP with hook swept envelope; C and D have different outlines.
    if P[37]==-280.:
        xx=np.array([-326.,-312.,-298.,-285.,-275.,-262.,200.,354.75,351.75])
        zz=np.array([-20.,-26.,-28.,-40.,-40.,-28.,-26.,-9.,2.])
    elif P[37]>0:
        xx=np.array([-326.,-312.,20.5,34.,43.,56.5,200.,354.75,351.75])
        zz=np.array([-20.,-26.,-28.,-40.,-40.,-28.,-26.,-9.,2.])
    else:
        xx=np.array([-329.,-316.,-295.58,-276.,-271.,-20.,200.,354.75,351.75])
        zz=np.array([34.171,32.171,25.171,32.171,36.171,-26.,-26.,-9.,2.])
    prev=H;lastx=0.;vmin=v;amin=100.;amax=-100.;minmar=99.;maxt=0.;over=0.
    flag=1;first=-1.;lowest=99.;atlow=-1.;phase=0;domain=0;dist=-1.;hmax=H;tc=0.
    energy=0.;E0=mass*.001*(g*H+.5*v*v);res=0.;tend=0.;N=0;maxq=0.;firstover=-1.
    minre=1e6;outtime=0.;rehi=0.;peakCL=0.;tg=0.;touch=-1;stage_peak=0.
    for k in range(int(6./dt)):
        xb,hb,vb,gb,ab,qb=X,H,v,gam,al,q
        for stage in range(2):
            if al/rad< -18 or v<.6 or abs(al)>1.4 or abs(gam)>1.55:
                flag=2;break
            A=trim(P,v) if mode==0 else al/rad
            L,D,K,margin,ct,ae,pk=aero(P,v,A,0. if mode==0 else q,mode==2)
            drag=D*(1+E)+add
            if stage==0:
                t=k*dt
                theta=gam+A*rad;sn=m.sin(theta);cs=m.cos(theta)
                lo=99.;pos=0.;idx=-1
                for j in range(len(xx)):
                    dx=(xx[j]-x)*.001;dz=(zz[j]-z)*.001
                    lh=H-dx*sn+dz*cs
                    if lh<lo:
                        lo=lh;pos=X-dx*cs-dz*sn;idx=j
                if lo<=0:
                    u=prev/(prev-lo)
                    dist=lastx+u*(pos-lastx);flag=0;tend=t-dt+dt*u
                    touch=idx
                    res=(mass*.001*(g*H+.5*v*v)+energy-E0)/E0
                    if len(trace)>0:
                        trace[N,:]=np.array([t,X,H,A,v,margin,gam/rad,q/rad,lo,ct,pk,drag,L,theta/rad])
                        N+=1
                    break
                if phase==0 and gam<0:
                    phase=1;stage_peak=H
                if phase==1 or phase==2:
                    if lo<lowest:lowest=lo;atlow=X
                    if phase==1 and gam>=0 and H<stage_peak-.05:phase=2;tg=t
                    if phase==2 and gam<0:
                        if t-tg>.02:phase=3;first=lowest
                        else:phase=1
                if phase==2 and t-tg>.02:first=lowest
                if len(trace)>0:
                    trace[N,:]=np.array([t,X,H,A,v,margin,gam/rad,q/rad,lo,ct,pk,drag,L,theta/rad])
                    N+=1
                prev=lo;lastx=pos
                amin=min(A,amin);amax=max(A,amax);minmar=min(margin,minmar);maxt=max(maxt,abs(ct))
                vmin=min(v,vmin);hmax=max(hmax,H);maxq=max(abs(q/rad),maxq)
                if margin<0:
                    if firstover<0:firstover=t
                    over+=dt
                re=v*1.2*c*.001/1.81e-5
                minre=min(minre,re);peakCL=max(peakCL,pk)
                if ae< -18. or ae>12 or re<14000 or v>4.6:
                    domain=1;outtime+=dt
                if re>29000:rehi+=dt
            a=.6*S*v*v/(mass*.001)
            dg=(a*L-g*m.cos(gam))/v
            step=dt*(.5 if stage==0 else 1.)
            if stage==1:energy+=dt*.6*S*v**3*drag
            X=xb+step*v*m.cos(gam);H=hb+step*v*m.sin(gam)
            v=vb-step*(a*drag+g*m.sin(gam))
            gam=gb+step*dg
            al=ab+step*(q-dg) if mode else A*rad
            q=qb+step*a*mass*.001*c*.001*K/I if mode else 0.
        if flag!=1:break
    return np.array([float(flag),dist,tend,X,hmax,vmin,amin,amax,minmar,maxt,over,first,atlow if first>=0 else -1.,float(domain),outtime,rehi,minre,firstover,res,float(N),maxq,peakCL,float(touch),gam/rad,v])
fields='flag range_m t_s Xcg_m Hmax_m vmin amin amax min_margin max_abs_ct over_s valley_m valley_x outside outside_s hiRe_s minRe first_over_s energy_residual N qmax peak_demand touch_index gamma_end Vend'.split()
cols='m X Z Iyy foil chord btail ctail arm iw it v0 gamma0 H0 add alpha0 qnoise J drag_delta damp N5 kL k1 k2 visc delta_limit delta_cm tail_eff downwash pad_rise'.split()
times='time_s Xcg_m Hcg_m alpha_deg V_mps cl_margin gamma_deg q_dps clearance_m ct cl_peak CD CL theta_deg'.split()
empty=np.empty((0,14))
@njit(cache=False,parallel=True)
def batch(arr,dt):
    out=np.zeros((len(arr),25))
    scratch=np.empty((0,14))
    for i in prange(len(arr)):out[i,:]=fly(arr[i],2,dt,scratch)
    return out
def draws(P,n,seed):
    rng=np.random.default_rng(seed)
    Q=np.tile(P,(n,1))
    N=lambda v:rng.normal(0,v,n)
    U=lambda a,b:rng.uniform(a,b,n)
    Q[:,11]+=N(.15);Q[:,12]=17.1+N(.5);Q[:,13]=U(1,1.05)
    Q[:,15]+=U(-.5,.5);Q[:,16]=N(10);Q[:,17]=U(0,.002)
    Q[:,14]=U(.005,.012);Q[:,18]=.1
    Q[:,0]+=N(.5);Q[:,1]+=N(1);Q[:,3]*=U(.93,1.07)
    Q[:,10]+=N(.1);Q[:,19]=U(.8,1.2)
    return Q

cols+='tailCap negLimit plateLift plateDrag plateCm keelCD hookZ hookX'.split()




