exec(open('confirm.py').read().split("with open('aviary.csv'")[0])
src=src.replace('if False:',"if use_av:").replace('trajectory.csv','last_case.csv').replace('1.05,4,radians(17.4)','height,speed,radians(angle)')
exec(src)
for delta in [1.6,1.8]:
 place(delta)
 for speed,height,angle in [(4,1.05,17.4),(3.9,1.05,17.4),(4.1,1.05,17.4),(4,1,17.4),(4,1.05,16.4),(4,1.05,18.4)]:
  r=run(.008,True);t,d,h,v,b,*_=np.loadtxt('last_case.csv',delimiter=',',skiprows=1).T
  theta=b+np.radians([trim(vi)[0] for vi in v])
  gap=h+np.min(p@np.stack([-np.sin(theta),np.cos(theta)]),axis=0)
  i=np.where((gap[1:-1]<gap[:-2])&(gap[1:-1]<gap[2:]))[0]+1
  if delta==1.8 and speed==4 and height==1.05 and angle==17.4:np.savetxt('candidate.csv',np.stack([t,d,h,v,b,gap],axis=1),delimiter=',',header='t,xCG,hCG,v,gamma_rad,gap',comments='')
  print(delta,speed,height,angle,round(r[-1],3),gap[i],np.sum(np.diff(t)*(v[1:]<3))/t[-1])

