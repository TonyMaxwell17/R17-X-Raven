"""Use with the same environment as R11. F = extra drag area (mm2), k = multiplier on VSPAERO CDo only. No R11 outputs written."""
import sys,csv
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'R11/flight'),str(here/'structure')]
import r11 as f,screen,assess as b
import numpy as np
ref=f.support.copy()
orig_trim=f.trim
f.CO={1.8:None,**f.CO}
screen.CO=f.CO
def setB(k=1,folder='B'):
    for v,case in [(1.8,'v1.8'),(2,'v2'),(3,'v3'),(3.75,'model'),(4.5,'v4.5')]:
        data=np.loadtxt(here/folder/(case+'.polar'),skiprows=3)
        assert np.allclose(data[:,2],[2,3.5,5,6.5]) and np.allclose(data[:,3],v*.078/1.5e-5/1e6,atol=.0001)
        val=data[:,[6,9,22,30,32]].copy()
        val[:,1]=data[:,7]*k+data[:,8]
        f.CO[v]=np.polyfit(data[:,2],val,3)
    f.S=screen.S=.05382
    f.support[:]=ref
    f.support[8:]=[[420,-11],[420,0],[417.5,77],[387.5,77],[9,24],[0,3]]
    def trim(x,z,f0):
        a=4.;c=f0[:,2]+(x*f0[:,4]-z*f0[:,3])/78
        for _ in range(6):a-=f.poly(a,c)/((3*c[0]*a+2*c[1])*a+c[2])
        return [a,*f.poly(a,f0)[:2]]
    f.trim=screen.trim=trim
def row(tag,a,k=1,F=598.4,V=4,h=1.05,method='Aviary'):
    t=b.trim(tag,a)[0];m,x,z=t[6],t[7],t[9]
    setB(k)
    d=f.run(m,x,z,F/53820,V,h,method)
    ang=[f.trim(x,z,l)[0] for l in f.CO.values()]
    d.update(variant=tag,k_CDo=k,extra_mm2=F,ballast=t[5],SM=t[11],LD_375=t[12]/(f.poly(a,f.CO[3.75])[1]+d['dc']),alpha_min=min(ang),alpha_max=max(ang))
    return d
def quick():
    tags=['B0','B1','B2']
    r=[b.trim(tag,a)[0] for tag in tags for a in np.arange(3.5,6.46,.1)]
    m,x,z=np.array([[t[i] for t in r] for i in [6,7,9]])
    for k,F in [(1,598.4),(1,350),(.8,350),(.7,350),(.6,350),(.5,350)]:
        setB(k)
        y=np.array([screen.screening(m,x,z,F/53820,v) for v in [3.8,4.,4.2]])
        for j,tag in enumerate(tags):
            subset=np.where(([t[0]==tag for t in r])&(y[:,:,8].min(0)>=2)&(y[:,:,9].max(0)<=4.5))[0]
            if len(subset):
                i=subset[np.argmax(y[:,subset,7].min(0))]
                print(k,F,tag,'alpha,m,x',np.round([r[i][1],m[i],x[i]],2),'dist',y[:,i,7].round(2),'best4',round(y[1,subset,7].max(),2))
if __name__=='__main__':quick()

