"""VSPAERO local response, 2..5 deg, 3..4 m/s. Outside this range is extrapolation."""
from pathlib import Path
base=Path(__file__).resolve().parent
fields=(6,9,22,30,32)
def read(name):
    rows=[s.split() for s in (base/(name+'.polar')).read_text().splitlines()[3:] if s.strip()]
    assert [float(r[2]) for r in rows]==[2.,3.5,5.]
    return [[float(r[i]) for r in rows] for i in fields]
tables={3.:read('v3'),3.75:read('model'),4.:read('v4')}
def coeff(alpha_deg,x_mm,z_mm,v=3.75):
    """Wing LE origin, +x aft +z up. No body/hook drag."""
    lo,hi=(3,3.75) if v<=3.75 else (3.75,4)
    f=(v-lo)/(hi-lo)
    t=(alpha_deg-3.5)/1.5
    def poly(a,b,c):return b+t*((c-a)/2+t*((a+c)/2-b))
    cl,cd,m,fx,fz=[(1-f)*poly(*a)+f*poly(*b) for a,b in zip(tables[lo],tables[hi])]
    return cl,cd,m+(x_mm*fz-z_mm*fx)/90
if __name__=='__main__':
    for v,name in [(3,'v3'),(3.75,'model'),(4,'v4')]:
        rows=[s.split() for s in (base/(name+'.history')).read_text().splitlines() if s.split() and s.split()[0] in ('14','15')]
        print(v,len(rows),[max(abs(float(a[i])-float(b[i])) for a,b in zip(rows[::2],rows[1::2])) for i in fields[:3]])
        for a in [2.,3.5,5.]:
            c=coeff(a,0,0,v)
            x=-c[2]/(coeff(a,1,0,v)[2]-c[2])
            print(a,*c,x,x+(-6)*(-coeff(a,0,0,v)[2]+coeff(a,0,1,v)[2])/(-coeff(a,1,0,v)[2]+coeff(a,0,0,v)[2]),[(p-q)/3 for p,q in zip(coeff(5,x,0,v),coeff(2,x,0,v))])

