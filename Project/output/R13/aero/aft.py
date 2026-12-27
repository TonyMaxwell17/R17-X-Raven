from test import *
names=[]
for tag,s in [('R',-.65),('T',-1.2)]:
 for m in (.5,1,1.5,2):
  x,y=np.loadtxt(src,skiprows=1).T
  yc=m*.01*4*x*(1-x)*(1+s*(1-2*x))
  name=f'{tag}{int(m*10)}'
  np.savetxt(name+'.dat',np.c_[x,y+yc],fmt='%.9f',header='R13-'+name,comments='')
  names.append(name)
tasks=[(name,re,n,'alpha') for re,n in [(19500,9),(15000,9),(19500,5),(15000,5)] for name in names]
with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))
