"""Sensitivity only. Speed-dependent CL loss with trim, CD and geometry frozen is not a stall model."""
from check import *
from scipy.signal import find_peaks
out=[]
for a,F,k in [(5,598.4,1),(6.1,350,.8),(6.1,350,.72)]:
    r=row('B0',a,k,F)
    t=b.trim('B0',a)[0]
    print('B0',a,t[12],r['LD_375'])
    for lift,offset,h in [(1,0,1.05),(.9,0,1.05),(.8,0,1.05),(1,-.1,1.05),(1,.1,1.05),(1,0,1)]:
        setB(k)
        m,x,z=t[6],t[7],t[9]
        M=m+offset;X=(x*m-offset*93)/M;Z=(z*m-offset*18.5)/M
        for v in f.CO:
            if v<=2:f.CO[v][:,0]*=lift
        path=here/f'B0_{a}_{k}.csv' if (lift,offset,h)==(1,0,1.05) else None
        q=f.run(M,X,Z,F/53820,h=h,save=path)
        if path:
            y=np.loadtxt(path,delimiter=',',skiprows=1)
            print('earlier local minima x,h',y[find_peaks(-y[:,7])[0]][:,[1,7]])
        q.update(kg_CDo=k,area_mm2=F,base_alpha=a,lift_2=lift,delta_ballast_g=offset)
        out.append(q)
        print(lift,offset,h,*[round(float(q[x]),4) for x in ['x_mm','alpha_deg','contact_m','vmin','last_min_clearance_m','angle_extrap']])
with open(here/'risk.csv','w',newline='') as f0:
    w=csv.DictWriter(f0,out[0].keys());w.writeheader();w.writerows(out)

