from fly import *
rows=[]
for wing in ('B','T10'):
 setup(wing)
 for l in (.80,.93311):
  a=brentq(lambda a:values(3.75,a)[0]-l,2,6.5)
  _,d,m,fx,fz,obj=values(3.75,a)
  z=-6.462;x=(z*fx-78*m)/fz
  q=run((36.06131746,x,z));q['comparison_CL']=l
  rows.append(q)
  print(wing,l,np.round([a,x,l/d,q['contact_m'],q['last_min_clearance_m']],4))
write('matched.csv',rows)

