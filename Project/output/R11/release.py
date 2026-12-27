from options import *
from scipy.optimize import brentq
tag='centre';b=3.5
r=config(tag)
p=data(tag,b)
print('M X Z',p)
r.append(dict(id='Ballast',material='M3_target',g=b,x=-93,y=0,z=-18.5,mm3=''))
with open('BOM.csv','w',newline='') as f:
 w=csv.DictWriter(f,list(r[0]));w.writeheader();w.writerows(r)
with open('native/density.csv','w',newline='') as f:
 w=csv.writer(f)
 for i in r[:80]:
  w.writerow([i['id'],i['material'],i['g'],{'Balsa':134,'Birch':536,'MPP':45,'Film':0}[i['material']]])
for mat in dict.fromkeys(i['material'] for i in r):print(mat,sum(float(i['g']) for i in r if i['material']==mat))
if __name__=='__main__':
 dc=.008*.0748/.0621
 a,cl,cd=trim(p[1],p[2],CO[3.75]);f=CO[3.75];d=3*a*a*f[0]+2*a*f[1]+f[2]
 cma=d[2]+(p[1]*d[4]-p[2]*d[3])/90
 print('coeff',a,cl,cd,cl/(cd+dc),cma,-cma/d[0])
 scenarios=[{},dict(method='SI'),dict(dc=.006),dict(dc=.008),dict(dc=.012),dict(V=3.8),dict(V=4.2),dict(V=3.8,dc=.012),dict(V=3.5),dict(scale=1.1),dict(h=1),dict(scale=.9),dict(dc=0)]
 out=[run(*p,**dict({'dc':dc,'save':('../trajectory.csv' if not i else None)},**s)) for i,s in enumerate(scenarios)]
 write('../performance.csv',out)
 print(out[0])
 for row in out:print([round(row[k],4) for k in ['dc','V','contact_m','vmin','outside_speed_frac','last_min_clearance_m']])
 print('threshold',brentq(lambda d:run(*p,d)['contact_m']-12,.009,.012))
