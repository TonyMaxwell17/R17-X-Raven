from final import *
from scipy.optimize import brentq
M0,X0,Z0=masses(3.6)
if __name__=='__main__':
 rows=list(csv.DictReader((HERE/'../dry.csv').open(encoding='utf-8-sig')))
 b=np.array([[float(r[k]) for k in ['g','x','z']] for r in rows])
 assert np.allclose([sum(b[:,0]),*np.average(b[:,1:],weights=b[:,0],axis=0)],dry,rtol=1e-6)
 print(aviary.__version__,M0,X0,Z0)
 tests=[]
 for d,v in grid+[(.006,3.5),(.009636,3.5),(.012,4.2),(.006,4)]:
  combo=d==.006 and v==4 and len(tests)>10
  rec=run(M0,X0,Z0,d,v,1 if combo else 1.05,save='trajectory.csv' if d==.006 and v==4 and not combo else None)
  tests.append(rec)
 for ds in [.9,1.1,1.2]:tests.append(run(M0,X0,Z0,scale=ds))
 tests.append(run(M0,X0,Z0,method='SI'))
 write('cases.csv',tests)
 print(tests[1],tests[-1])
 for r in tests:print(' '.join(str(round(float(r[k]),5)) for k in ['V','dc','h','drag_scale','contact_m','last_min_clearance_m','vmin','vmax','outside_speed_frac']))
 delta=brentq(lambda d:run(M0,X0,Z0,d)['contact_m']-12,.008,.009636)
 print('12 m dCD',delta)
 sens=[]
 for mb in [3.45,3.50,3.55,3.60,3.65,3.70,3.73,3.75,3.80,3.85,3.90,4.0]:
  for d,v in [(.006,4),(.009636,4),(.012,3.8)]:
   sens.append(dict(ballast_g=mb,**run(*masses(mb),d,v)))
 write('tuning.csv',sens)
 for v,f in CO.items():
  a,cl,cd=trim(X0,Z0,f)
  deriv=3*f[0]*a*a+2*f[1]*a+f[2]
  cma=deriv[2]+(X0*deriv[4]-Z0*deriv[3])/90
  print(v,a,cl,cd,cl/(cd+.006),cma,-cma/deriv[0])
