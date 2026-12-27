from check import *
import c_mass as c
def C(tag='C2',a=3,F=598.4,V=4):
    for v,n in [(1.8,'v1.8'),(2,'v2'),(3,'v3'),(3.75,'model'),(4.5,'v4.5')]:
        p=np.loadtxt(here/'C'/(n+'.polar'),skiprows=3)
        assert np.allclose(p[:,2],[0,1.5,3,4.5]) and np.allclose(p[:,3],v*.006)
        f.CO[v]=np.polyfit(p[:,2],p[:,[6,9,22,30,32]],3)
    f.S=.0621;f.support[:]=ref
    f.trim=orig_trim
    t=c.trim(tag,a)[0];m,x,z=t[6],t[7],t[9]
    d=f.run(m,x,z,F/62100,V)
    ang=[f.trim(x,z,l)[0] for l in f.CO.values()]
    d.update(variant=tag,k_CDo=1,extra_mm2=F,ballast=t[5],SM=t[11],LD_375=t[12]/(t[13]+d['dc']),alpha_min=min(ang),alpha_max=max(ang),angle_extrap=int(min(ang)<0 or max(ang)>4.5))
    return d
def checkwake():
 for folder in ['B','C']:
    delta=[]
    for name in ['model','v1.8','v2','v3','v4.5']:
        txt=(here/folder/(name+'.history')).read_text().splitlines()
        for prev,end in zip(txt,txt[1:]):
            if prev.split()[:1]==['14'] and end.split()[:1]==['15']:
                delta.append(abs(np.array(end.split()[0:23],float)-np.array(prev.split()[0:23],float)))
    print(folder,len(delta),np.max(delta,axis=0)[[6,9,22]])
if __name__=='__main__':
 checkwake()
 results=[]
 for tag,a in [('B0',5),('B1',4.6),('B0',5.5)]:
    for k,F in [(1,598.4),(1,350),(.8,350),(.7,350),(.65,350),(.6,350)]:
        for v in ([3.8,4,4.2] if k in (1,.65,.6) else [4]):
            results.append(row(tag,a,k,F,v))
 for a in [5.7,5.9,6.1]:
    for k,F in [(1,598.4),(1,350),(.80,350),(.75,350),(.72,350),(.68,350)]:
        for v in [3.8,4,4.2]:
            results.append(row('B0',a,k,F,v))
 for tag,a in [('C2',2),('C2',2.5),('C2',3),('C3',3),('C4',3)]:
    for F in [598.4,800]:
        for v in [3.8,4,4.2]: results.append(C(tag,a,F,v))
 for d in results:
    if abs(d['V']-4)<.001 or (d['variant']=='B0' and d['alpha_deg']>5.4 and d['k_CDo']<1):
        print(d['variant'],np.round([d[x] for x in 'alpha_deg k_CDo extra_mm2 V m_g x_mm contact_m vmin last_min_clearance_m LD_375 SM'.split()],3))
 with (here/'results.csv').open('w',newline='') as fil:
    w=csv.DictWriter(fil,results[0].keys());w.writeheader();w.writerows(results)

