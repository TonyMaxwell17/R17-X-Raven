from screen import *
a,m=np.meshgrid(np.arange(2.1,6.41,.05),np.arange(24,52.5,.5))
z=np.full_like(a,-7)
cl,cd,cm,fx,fz=poly(a.ravel()[:,None],CO[3.75]).T.reshape((5,*a.shape))
x=(z*fx-90*cm)/fz
r=screening(m,x,z,.006)
valid=(r[:,8]>=2)&(r[:,9]<=4.5)
for i in range(24,51,2):
 rr=r[(r[:,0]==i)&valid];print(rr[np.argmax(rr[:,7])].round(4))
for mass in [28,30,32,34,36,40,45,52]:
 idx=(r[:,0]<=mass)&valid
 rr=r[idx]
 print('under',mass,rr[np.argmax(rr[:,7])].round(4))

