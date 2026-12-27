"""AG03 R10 wing screening, g and mm. Keep all R4 accessories unless stated."""
import csv
from pathlib import Path
here=Path(__file__).resolve().parent
with (here/'../../R4/BOM.csv').open(encoding='utf-8-sig') as fp:
    base=list(csv.reader(fp))[1:]
def rows(c=90,b=690,front=2.5,overlap=.05,foam=45,spar=3.2,tail_glue=.12):
    u=c/110; v=b/680
    out=[]
    for group,k,t,q,*r in base:
        m,x,y,z=map(float,r)
        if k=='M3':continue
        f=1.
        if k.startswith('Rib') or k in ['LE','TE','Spar','EasyCoat','Seams']:
            x*=u; z*=u
            if abs(y)>6.1:y*=v
            if k.startswith('Rib'): f=u*u
            if k in ('LE','TE'): f=u*u*v
            if k=='Spar': f=u*v*spar/3.2
            if k in ('EasyCoat','Seams'):f=u*v*(1 if k=='EasyCoat' else overlap/.05)
        if k.startswith('WingSeat'):x*=u
        if k in ['ID','BondWing']:x*=u
        if k=='ForwardM3':m=front
        if k=='BondTail':m=tail_glue
        if t=='MPP':m*=foam/45
        out.append([group,k,t,float(q)*f if q else q,m*f,x,y,z])
    return out
def trim(c,b,cm,fx,fz,front=2.5,overlap=.05,foam=45,spar=3.2,tail_glue=.12):
    a=rows(c,b,front,overlap,foam,spar,tail_glue)
    dry=sum(r[4] for r in a)
    mx=sum(r[4]*r[5] for r in a);mz=sum(r[4]*r[7] for r in a)
    side=-(dry*c*cm+mx*fz-mz*fx)/(c*cm-79*fz+15*fx)
    M=dry+side
    return dict(M=M,X=(mx-79*side)/M,Z=(mz-15*side)/M,side=side,film=sum(r[4] for r in a if r[1] in ['EasyCoat','Seams']),frame=sum(r[4] for r in a if r[1].startswith('Rib') or r[1] in ['LE','TE','Spar']),dry=dry,Xdry=mx/dry)
if __name__=='__main__':
    out=[]
    for name,c,b,polar in [('R4',110,680,'../../R4/aero/model.polar'),('R10',90,690,'../wing/model.polar')]:
        for l in (here/polar).read_text().splitlines()[3:]:
            if not l.strip():continue
            p=list(map(float,l.split()))
            for w,lap,g in [(3.2,.05,.12),(4,.05,.12),(3.2,.03,.08)]:
                d=trim(c,b,p[22],p[30],p[32],spar=w,overlap=lap,tail_glue=g)
                if name=='R4' and p[2]==3.5 and w==3.2 and lap==.05:assert abs(d['M']-32.2604)<.001
                out.append([name,p[2],w,lap,g,*d.values()])
                print(name,p[2],w,lap,*[round(i,3) for i in d.values()])
    with (here/'summary.csv').open('w',newline='') as f:csv.writer(f).writerows([['case','alpha','spar_mm','overlap','tail_glue_g',*d],*out])
