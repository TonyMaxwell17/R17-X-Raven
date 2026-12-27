from r11 import *
def screening(m,x,z,d,u=4,h=1.05):
    m,x,z,d,u,h=[np.ravel(i) for i in np.broadcast_arrays(m,x,z,d,u,h)]
    vs=list(CO)
    T=np.array([trim(x,z,f[:,:,None]) for f in CO.values()])
    N=len(x)
    def aero(v):
        r=np.searchsorted(vs,v).clip(1,len(vs)-1)
        w=((v-np.take(vs,r-1))/(np.take(vs,r)-np.take(vs,r-1))).clip(0,1)
        i=np.arange(len(v))
        return (T[r-1,:,i]*(1-w[:,None])+T[r,:,i]*w[:,None]).T
    def rates(Y):
        _,_,v,b=Y
        a,l,r=aero(v)
        q=.6*S*1000*v*v/m
        return np.array([v*np.cos(b),v*np.sin(b),-q*(r+d)-g*np.sin(b),(q*l-g*np.cos(b))/v])
    def point(Y):
        X,H,v,b=Y
        theta=b+np.radians(aero(v)[0]);sn=np.sin(theta);cs=np.cos(theta)
        dz=(-support[:,0,None]*sn+support[:,1,None]*cs)
        i=np.argmin(dz,axis=0)
        return H+(dz[i,np.arange(N)]+x*sn-z*cs)/1e3, X-((support[i,0]-x)*cs+(support[i,1]-z)*sn)/1e3
    dt=.01;Y=np.array([x*0.,h,u,np.full(N,radians(17.4))])
    result=np.full(N,np.nan);vmin=u.copy();vmax=u.copy();p=point(Y)
    for _ in range(800):
        alive=np.isnan(result)
        t=Y+dt*rates(Y+dt*.5*rates(Y));Y=np.where(alive[None,:],t,Y)
        new=point(Y);i=alive&(new[0]<=0)
        result[i]=p[1][i]+(new[1][i]-p[1][i])*p[0][i]/(p[0][i]-new[0][i])
        p=new;vmin=np.minimum(vmin,Y[2]);vmax=np.maximum(vmax,Y[2])
        if not np.isnan(result).any():break
    return np.c_[m,x,z,T[vs.index(3.75),0],d,u,h,result,vmin,vmax]
def fit(a,dry,xd,zd,xb,zb):
    a,dry,xd,zd,xb,zb=np.broadcast_arrays(a,dry,xd,zd,xb,zb)
    f=poly(a.ravel()[:,None],CO[3.75]).T.reshape((5,*a.shape))
    cl,cd,cm,fx,fz=f
    def moment(x,z):return cm*90+x*fz-z*fx
    b=-dry*moment(xd,zd)/moment(xb,zb)
    return dry+b,(dry*xd+b*xb)/(dry+b),(dry*zd+b*zb)/(dry+b)
def screen(dry=20.5,xd=65,zd=-4,zb=-17,file='initial'):
    a,d,xb=np.meshgrid(np.arange(2.1,6.45,.05),[.004,.006,.008],[-112,-93,-73],indexing='ij')
    m,x,z=fit(a,dry,xd,zd,xb,zb)
    data=np.c_[xb.ravel(),screening(m,x,z,d)]
    np.savetxt(HERE/(file+'.csv'),data,delimiter=',',header='xb,m,x,z,alpha,dc,u,h,range,vmin,vmax',fmt='%.6f',comments='')
    for dc in [.004,.006,.008]:
        for ok in [0,1]:
            sub=data[(data[:,5]==dc)&(data[:,9]>=ok*(min(CO)-.001))]
            if len(sub):print(dc,ok,sub[np.argmax(sub[:,8])].round(4))
    return data
if __name__=='__main__':
    print('speeds',list(CO))
    a=screen()
    print(a[(a[:,0]==-112)&(a[:,5]==.006)][::5,[1,2,4,8,9]].round(3))

