"""Final R13 sweep. 'Mass only' rows require unverified aft hardware; the two main builds have no such assumption."""
from fly import *
out=[];comp=[]
def savecase(variant,p,b,r=0,V=4,h=1.05,method='Aviary',save=None):
 d=run(p,V,h,method,save)
 d.update(variant=variant,nose_g=b,loose_aft_g=r)
 out.append(d)
 return d
def bom(name,b):
 path=here.parent
 parts=list(csv.DictReader(open(path/('dry_S.csv' if name=='R13S' else 'dry.csv'))))
 parts.append(dict(id='Ballast',material='M3_target',g=b,x=-91,y=0,z=-17,mm3=''))
 write('../BOM_'+name+'.csv',parts)
 m,x,y,z=np.sum([[float(i['g'])*j for j in (1,float(i['x']),float(i['y']),float(i['z']))] for i in parts],axis=0)
 assert abs(y)<1e-5
 return m,x/m,z/m
for ver,b in [('R13',3.45),('R13S',1.8)]:
 p=bom(ver,b)
 setup()
 for v in [3.5,3.8,4.,4.2]:
  d=savecase(ver,p,b,V=v,save=('trajectory_'+ver+'.csv') if v==4 else None)
  print(ver,v,*np.round([d[x] for x in 'contact_m xCG_m vmin vmax last_min_clearance_m E0_J Wtotal_J'.split()],4))
  if v==4:comp.append(dict(variant=ver,**drag(R13(),3.75,d['alpha_deg'])))
 savecase(ver,p,b,method='SI')
 savecase(ver,p,b,h=1)
 for db in [-.1,.1]:
  m,x,z=p
  savecase(ver,(m+db,(m*x-91*db)/(m+db),(m*z-17*db)/(m+db)),b+db)
 for mode in ['clean','exposed']:
  setup(mode=mode)
  savecase(ver,p,b)
for wing,body in [('B','R12'),('B','R13'),('T10','R13')]:
 setup(wing,body)
 d=savecase('common_mass', (31.919332,32.683974,-6.44978),'',0)
 comp.append(dict(variant=wing+'_'+body,**drag(geometry[body],3.75,d['alpha_deg'])))
setup()
setup()
M,X,Z=dry(); rows=[]
for mass in [30,31,32,33,34,35,37,38,40,42,45,48,50]:
 for a in np.arange(2.2,6.91,.1):
  add=mass-M;rear=(add-nose(a))/(1+nose(a,1)-nose(a))
  b=add-rear
  if b>=0 and rear>=0:rows.append([a,b,rear,*state(b,rear)])
a,b,r,m,x,z=np.transpose(rows);q=np.array([vector(m,x,z,V=v)for v in [3.8,4,4.2]])
ok=(q[:,:,8].min(0)>1.8)&(q[:,:,9].max(0)<=4.5)
for mass in np.unique(np.round(m)):
 mask=ok&np.isclose(m,mass)
 if not mask.any():print(mass,'outside');continue
 best=np.argmax(q[:, :,7].min(0)*mask)
 for v in [3.8,4.,4.2]:
  d=savecase("mass_only",state(b[best],r[best]),b[best],r[best],v)
  if v==4:print(mass,np.round([b[best],r[best],d['contact_m'],d['angle_extrap'],d['outside_speed_frac']],3))
write('cases.csv',out);write('drag.csv',comp)
print('extrapolated',sum(r['angle_extrap']+int(r['outside_speed_frac']>0) for r in out))

