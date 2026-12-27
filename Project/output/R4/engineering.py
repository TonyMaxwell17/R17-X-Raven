from aero.fit import coeff
import csv,numpy as np
a=np.array([r[4:] for r in list(csv.reader(open('BOM.csv',encoding='utf-8-sig')))[1:]],float)
m=a[:,0].sum();x,y,z=np.average(a[:,1:],axis=0,weights=a[:,0])
W=m*.00980665
v=3.75
for _ in range(8):
 l,r=2,5
 for j in range(40):
  i=(l+r)/2
  if coeff(i,x,z,v)[2]>0:l=i
  else:r=i
 cl,cd,cm=coeff(i,x,z,v);cd+=.008
 v=np.sqrt(W/(.6*.0748*np.hypot(cl,cd)))
d=(np.array(coeff(5,x,z,v))-coeff(2,x,z,v))/3
print(v,i,cl,cd,cl/cd,cm,d,-d[2]/d[0],W)
assert abs(cm)<1e-6
for E in (2000,3000,4000):
 F=(W+.00706)/2;I=3.2*6.8**3/12
 print(E,F*340/2,F*340/2*3.4/I,F*340**3/(8*E*I))
print('tail',(.007059+1.5663*.00980665)/2*140**3/(8*24*77.86))
t=np.loadtxt('trade.csv',delimiter=',',skiprows=1)
print(t.min(0),t.max(0))
for X in (-120,-79,363,54.61):print(X,(X-x)/(m+1))
print('group',m-8.98916-2.87-9.57582-5.04267-2.0644)
for s in [[5,1,3,4],[2,4,3,4],[3,5,2,4]]:print(np.dot(s,[.25,.4,.25,.1]))
