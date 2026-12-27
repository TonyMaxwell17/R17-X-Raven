from pathlib import Path
import csv,numpy as np
base=Path(__file__).resolve().parent
with (base/'screen.csv').open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['foil','Re','Ncrit','cl','lift_alpha','lift_cd','lift_cm','sweep_alpha','sweep_cd','sweep_cm','bracket_width_cl','bracket_width_deg','peak_cl_sampled','count_0_to_9'])
    for d in sorted(base.glob('*_alpha')):
        name,re,n,mode=d.name.split('_')
        def parse(directory):
            p=directory/'polar.txt'
            if not p.exists():return []
            return [np.array([float(row.split()[i]) for i in (0,1,2,4)]) for row in p.read_text().splitlines()[12:] if row.strip()]
        a=parse(d);l=parse(d.with_name(d.name.replace('alpha','lift')))
        for cl in (.70,.75,.8,.85,.90):
            x=next(([r[0],r[2],r[3]] for r in l if abs(r[1]-cl)<.0002),['']*3)
            y=['']*5
            for u,v in zip(a,a[1:]):
                if u[1]<=cl<=v[1] and v[1]>u[1]:
                    p=u+(v-u)*(cl-u[1])/(v[1]-u[1])
                    y=[round(z,5) for z in [p[0],p[2],p[3],v[1]-u[1],v[0]-u[0]]];break
            w.writerow([name,re,n,cl,*x,*y,max((r[1] for r in a),default=''),len(a)])
            if cl==.8:print(name,re,n,x,y)
