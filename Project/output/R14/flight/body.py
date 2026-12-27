"""Component equivalent drag areas in mm². X aft and Z up in mm, V in m/s."""
from math import radians,sin,cos,pi,sqrt
from pathlib import Path
import csv,json
import numpy as np
ROOT=Path(__file__).resolve().parent.parent
MU=1.81e-5
def geometry(rows,wet=None,seat=None,seat_h=5.5):
    t=np.array(rows,float)
    x,w,bot,top=t.T
    h=top-bot
    leng=x[-1]-x[0]
    avg=lambda a:(a[1:]+a[:-1])/2
    dx=np.diff(x);dh=np.diff(w)/2
    ds=avg(w)*(np.hypot(dx,np.diff(top))+np.hypot(dx,np.diff(bot)))+2*avg(h)*np.hypot(dx,dh)
    f=leng/sqrt((w*h).max()*4/pi)
    return dict(stations=t,L=leng,f=f,FF=1+60/f**3+f/400,Swet=(wet-49 if wet else sum(ds))-348-252-5*2*(w.max()+h.max()),seat_h=seat_h,Sseat=seat or 2*2*80*5.5,plan=avg(w)@dx,base=w[-1]*h[-1],xmean=avg(x)@ds/sum(ds),zmean=avg((top+bot)/2)@ds/sum(ds),band=2*(w.max()+h.max()),trip=-91-2.5-x[0])
def R13():
    if (ROOT/'stations.csv').is_file() and (ROOT/'shell.json').is_file():
        props=json.loads((ROOT/'shell.json').read_text(encoding='utf-8-sig'))
        t=np.loadtxt(ROOT/'stations.csv',delimiter=',',skiprows=1)
        return geometry(t,props['wet_mm2'],props['seat_exposed_mm2'],props['seat_average_height_mm'])
    return geometry([(-158,0,-16,-16),(-153,11,-21,-11),(-145,16,-23,-9),(-128,20,-25,-7),(62,20,-25,-7),(260,9,-12,-4),(365,8,-11,-4),(420,8,-11,-4)])
def R12():
    t=[(x,24*u,-17.5-10*u,-17.5+10*u) for x,u in [(-157,.09),(-156,.32),(-153,.59),(-148,.79),(-141,.94),(-133,1)]]
    return geometry(t+[(65,24,-27.5,-7.5),(365,8,-11,-4),(425,8,-11,-4)])
def drag(G,v,a,mode='band'):
    angle=abs(radians(a)); s,c=sin(angle),cos(angle)
    re=1.2*v*G['L']*.001/MU
    rt=re*dict(clean=1.,band=G['trip']/G['L'],exposed=0.)[mode]
    cf=(1.328*sqrt(rt)+.074*(re**.8-rt**.8))/re
    skin=cf*G['FF']*G['Swet']
    inc=2*G['base']*angle**2+1.2*G['plan']*angle**3
    plate=1.28
    seat_cf=1.328/sqrt(re*87/G['L'])
    seat=seat_cf*G['Sseat']+plate*2*2*G["seat_h"]*c**3
    strap=plate*G['band']*.6*c**3
    # exposed frontal width * height; underside contribution resolved from normal pressure.
    front=3*6+12*1
    bottom=12*21
    proj=front*c+bottom*s
    hook=plate*(front*c**3+bottom*s**3) if mode!='exposed' else plate*proj
    base=plate*G['base'] if mode=='exposed' else 0.
    # Locations approximate; wind-axis drag in positive X, positive Z.
    parts={'skin':(skin,G['xmean'],G['zmean']),'alpha':(inc,G['xmean'],G['zmean']),'seat':(seat,48,-6),'hook':(hook,-45,-30.5),'strap':(strap,-91,-19.5),'base':(base,G['stations'][-1,0],-7.5)}
    F=sum(q for q,x,z in parts.values())
    M=sum(q*(z*c-x*s) for q,x,z in parts.values())
    return dict(v=v,alpha_deg=a,mode=mode,Re=re,Cf=cf,hook_projection=proj,**{name:k[0] for name,k in parts.items()},F=F,M=M)
if __name__=='__main__':
 for G in (R12(),R13()):
    print(G)
    for v in (2,3.75,4.5):
      for mode in ('clean','band','exposed'):print(v,mode,drag(G,v,5,mode)['F'])

