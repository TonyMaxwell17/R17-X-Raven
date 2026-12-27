from flight.r11 import *
sys.path.insert(0,str(HERE))
from screen import screening
base=list(csv.DictReader(open('dry.csv')))
def config(tag):
 r=[dict(i) for i in base]
 for i in r:
  k=i['id']
  if (tag in ['reinforced','centre'] and (('Rib00' in k or 'Rib01' in k) or k in ['Frame03','Frame04'])) or (tag=='centre' and k.startswith(('Seat','AftSeat'))) or (tag=='plyspar' and k.endswith('Spar')):
   i['g']=str(float(i['g'])*4);i['material']='Birch'
 return r
def data(tag,b):
 r=config(tag)
 mass,X,Y,Z=np.sum([[float(i['g'])*v for v in [1,*[float(i[j]) for j in 'xyz']]] for i in r],axis=0)
 return mass+b,(X-93*b)/(mass+b),(Z-18.5*b)/(mass+b)
if __name__=='__main__':
 for tag in ['original','reinforced','centre','plyspar']:
  b=np.arange(2.5,4.91,.01)
  p=data(tag,b)
  scenarios=[(.009636,4),(.006,4),(.012,3.8),(.009636,3.8),(.012,4),(.006,4.2)]
  out=np.array([screening(*p,d,u) for d,u in scenarios])
  a=np.c_[b,out[0,:,:4],out[:,:,7].T,out[:,:,8].min(0)]
  ok=a[(a[:,11]>2.02)&(a[:,4]<6.44)&(a[:,7]>11)]
  np.savetxt(tag+'.csv',a,delimiter=',',header='b,m,x,z,alpha,same,low,worst,lowV,highD,highV,minV',fmt='%.5f')
  if len(ok):print(tag,ok[np.argmax(ok[:,5]+ok[:,7]*.5)].round(4))
