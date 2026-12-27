from avi import *
from mass.sizing import rows
for s in [4.6,4.68916]:
 for kw in [{},{'d':.012},{'u':3.8,'d':.012},{'u':3.5},{'d':.004,'extra':.1}]:
  print(fly(s,**kw))
 print("limit",brentq(lambda d:fly(s,d=d,avi=False)[9]-10,.008,.016,xtol=1e-6))
a=4.89133;x=30.13437;z=-5.65466
f=solve.fits[2];cl,cd,cm,fx,fz=np.polyval(f,a);s=2*a*f[0]+f[1]
print('coeff',cl,cd,cm,fx,fz,'slope',s[2]+(x*s[4]-z*s[3])/110, 'SM',-(s[2]+(x*s[4]-z*s[3])/110)/s[0])
for stem in ['','wing/']:
 for v in ['v2','v4.6']:
  r=[list(map(float,l.split()[:23])) for l in open(stem+v+'.history') if l.split() and l.split()[0] in ('14','15')]
  print(stem,v,np.max(np.abs(np.array(r[1::2])-r[::2]),axis=0)[[6,9,22]])
load({k:'wing/'+Path(v).name for k,v in base.items()})
out=[]
for spar in [3.2,4]:
 for a in [3.5,4,4.5,4.7,4.8,4.9]:
  r=run(a,c=90,b=690,rows=rows(spar=spar))
  out.append([spar,*r])
  print(spar,r[:11])
np.savetxt('short.csv',out,delimiter=',',header='spar,'+head,fmt='%.5f')
