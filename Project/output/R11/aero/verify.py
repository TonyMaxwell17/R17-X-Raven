from pathlib import Path
import csv
import numpy as np
src=Path(__file__).resolve().parent
def dimensions():
    lines=(src/'model.vspgeom').read_text().splitlines()
    n,m,_=map(int,lines[2].split())
    xyz=np.array([list(map(float,x.split())) for x in lines[3:n+3]])
    faces=[list(map(int,x.split()[1:])) for x in lines[n+4:n+4+m]]
    tags=[int(x.split()[0]) for x in lines[n+4+m:n+4+2*m]]
    for name,ids,axis in [('Main',[1,2],2),('Htail',[3,4],2),('Fin',[5],1)]:
        area=0; nodes=[]
        for face,tag in zip(faces,tags):
            if tag not in ids:continue
            pts=xyz[np.array(face)-1]
            area+=abs(np.cross(pts,np.roll(pts,-1,axis=0)).sum(axis=0)[axis])/2
            nodes.extend(pts)
        print(name, 'n =',sum(t in ids for t in tags),'area=',round(area,7),'min=',np.min(nodes,axis=0),'max=',np.max(nodes,axis=0))
def read(k):
    assert 'Total setup and solve time:' in (src/(k+'.log')).read_text(errors='replace')
    hist=[list(map(float,l.split()[:24])) for l in (src/(k+'.history')).read_text().splitlines() if l.split() and l.split()[0] in ('14','15')]
    pol=np.loadtxt(src/(k+'.polar'),skiprows=3,ndmin=2)
    assert len(hist)==2*len(pol) and np.isfinite(pol).all()
    print(k,'last step max change CL, CD, CMx, CMy, CMz', np.max(abs(np.subtract(hist[1::2],hist[::2])),axis=0)[[6,9,21,22,23]])
    return pol
if __name__=='__main__':
    dimensions()
    with open(src/'aero.csv','w',encoding='utf8',newline='') as o:
        w=csv.writer(o)
        w.writerow(['V','Re','AoA_deg','Beta_deg','CL','CD','L/D','CMxLE','CMyLE','CMzLE','CFx','CFy','CFz','Xtrim_at_Zminus6'])
        for k,v in [('v2',2),('v3',3),('model',3.75),('v4.5',4.5),('side',3.75)]:
            p=read(k)
            for r in p:
                w.writerow([v,round(r[3]*1e6),r[2],r[0],*r[[6,9,13,21,22,23,30,31,32]],(-90*r[22]-6*r[30])/r[32]])
            if k=='side':print(p[:,[0,21,22,23,31]])
