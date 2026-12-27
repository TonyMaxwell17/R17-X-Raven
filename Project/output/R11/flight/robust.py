from screen import *
a,m=np.meshgrid(np.arange(2.6,6.41,.05),np.arange(27,41,.5))
z=np.full_like(a,-9)
cl,cd,cm,fx,fz=poly(a.ravel()[:,None],CO[3.75]).T.reshape((5,*a.shape))
x=(z*fx-90*cm)/fz
data=np.array([screening(m,x,z,d,v) for d,v in [(.006,4),(.004,4),(.008,4),(.006,3.8),(.006,4.2),(.008,3.8)]])
valid=(data[:,:,8].min(axis=0)>=2)&(data[:,:,9].max(axis=0)<=4.5)
r=np.c_[data[0,:,:4],data[:,:,7].T,data[:,:,8].min(axis=0),data[:,:,9].max(axis=0)]
np.savetxt(HERE/'robust.csv',r,delimiter=',',fmt='%.5f',header='m,x,z,a,R006,R004,R008,R38,R42,R38_008,vmin,vmax',comments='')
for mass in [28,29,30,31,32,33,34,35,36,37,38,39,40]:
 rr=r[(r[:,0]==mass)&valid]
 print(rr[np.argmax(rr[:,4:10].min(axis=1))].round(3))
