from flight6 import *
for key in ['F','F4']:
 p=config(key);B,n=shapes(key)
 for x in ([40] if key=='F' else [38,37.5,38.5,37,36,39]):
  p[1]=x
  print(key,x,steadystate(p).round(4))
  for v in [3.5,4,4.5]:
   p[11]=v
   o=run(p,normal(key),B,.001,np.empty((0,17)))
   print(v,o[[1,12,18,10,20,24,25,26]].round(4))

