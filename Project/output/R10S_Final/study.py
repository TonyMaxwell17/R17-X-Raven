from model import *
import subprocess
def run(name,p,table='table'):
 np.savetxt(name+'.csv',p[:,:19],delimiter=',')
 subprocess.run(['./flight.exe',name,table],check=True)
 return np.loadtxt(name+'_result.csv',delimiter=',',ndmin=2)
def trims():
 a=aero()[:,2:].reshape(5,17,7)
 np.savetxt('table.csv',a.reshape(-1,7),delimiter=',')
 result=[]
 for arm in [290,300,310,320]:
  for b,c in [(190,40),(200,40),(200,42),(210,42),(200,45)]:
   area=b*c;vh=area*arm/6800000
   if not .32<=vh<=.4:continue
   for unit in [.7,.8,.9,1.0,1.1]:
    for nf in range(4):
     for ns in range(2,11):
      m,x,z,I=mass(arm,b,c,unit*nf,unit*ns)
      if not (27<=m<=32 and 16<=x<=22):continue
      for t in np.arange(-8,-2,.2):
       i=int((t+8)/2);f=(t+8)/2-i;L,R,K,F,N,peak,ct=((1-f)*a[i]+f*a[i+1]).T
       tl=ct*area/68000;bt=ct*8000/68000
       moment=K+(x*N-z*F)/100+((x-25)*(tl-bt)+300*bt-arm*tl)/100
       l=L+tl-bt;j=np.where((moment[:-1]>=0)&(moment[1:]<0))[0]
       if not len(j):continue
       j=j[0];w=moment[j]/(moment[j]-moment[j+1]);A=j-4+w
       sm=-np.diff(moment)[j]/np.diff(l)[j];tail=ct[j]*(1-w)+ct[j+1]*w
       if not (.22<=sm<=.30 and 0<A<7):continue
       for angle in [-1,-.5,0]:
        result.append([m,x,z,I,t,-57.2,1,4,17.4,1.05,.008,angle,0,0,.005,arm,area,.1,0,b,c,unit,nf,ns,vh,sm,A,tail])
 return np.array(result)
if __name__=='__main__':
 p=trims();print(p.shape)
 r=run('scan',p);q=np.c_[p,r];np.savetxt('all.csv',q,delimiter=',')
 print('limits',min(p[:,3]),min(abs(p[:,27])),sum((p[:,3]<=.00025)&(abs(p[:,27])<=.4)))
 for idx in [r[:,1].argmax(),abs(p[:,27]).argmin(),p[:,3].argmin()]:print(q[idx].round(6))
