from cfg3 import *
from scipy.spatial import ConvexHull
mass=json.loads(Path('mass.json').read_text())['cad']
cloud=pd.read_csv('01_CAD_R17/sw_pts_raw.csv')[['x','y','z']].values
Bcad=np.ascontiguousarray(cloud[ConvexHull(cloud).vertices]*[-.001,.001,-.001])
Q,Z,B,st,gl=build_case('R17_V4_FINAL',46.5,.5,mc=True)
gl=(*gl[:2],200.,-26.,6.,*gl[5:])
q=build_case('R17_V4_FINAL',46.8,.5,mc=False)[0][0];q[2]=ref['z_mm']
def polar(law):
 args=list(V4_RANS_ARGS);args[2:5]=[t.copy() for t in args[2:5]]
 args[-1]=law-dcm_vlm
 extra=pd.read_csv('extra.csv')
 pts=pd.concat([pd.read_csv('local_points.csv'),extra[extra.tag=='shift'],pd.read_csv('ends.csv'),pd.read_csv('negative.csv')]).sort_values('aoa')
 corrections=[]
 for r in pts.itertuples():
  assert r.exit_ok and r.rc==0
  if not r.conv_ok:
   h=pd.read_csv('rans_3d_v4/'+r.tag+'/history.csv',skipinitialspace=True);h.columns=h.columns.str.strip().str.strip(chr(34)).str.strip()
   assert r.tag=='shiftN8' and r.rms_P < -9 and np.ptp(h[['CL','CD','CMy']].tail(60).values,axis=0).max()<1e-5
   print('N8 sensitivity only',flush=True)
  a=float(r.aoa)
  before=np.array(aero_gen(q,4.,a,0.,*args,False)[:3])
  corrections.append([r.CL,r.CD_pres+CD_FRIC_BL_V4,r.CMy]-before)
 for k in range(3):args[2+k]+=np.interp(V4_AOA,pts.aoa,np.array(corrections)[:,k])
 return tuple(args)
def seat(r):return -183.+np.sqrt(5.)*r
def case(x,it,xb=-240.,tail=0.,cut=0.,pad=0.,shift=0.,r=2.,old=False):
 t=mass;M=t['mass'];bal=t['bal'];c=np.array(t['cg']);I=np.array(t['I'])
 a=8.1*RAD
 h=32-5.95+2*np.tan(a)
 xp=seat(r)
 dx0=308. if old else 126.-seat(2.)
 D=dx0*np.cos(a)-h*np.sin(a);H=dx0*np.sin(a)+h*np.cos(a)
 an=a
 for _ in range(10):
  xr=xp+D*np.cos(an)+H*np.sin(an)
  sole=-5.95+cut+(128+shift-xr)*np.tan(an)
  an=np.arctan2(H,D)-np.arcsin((32+pad+sole)/np.hypot(D,H))
 dm=-2*18*16*.000134*(cut+9*(np.tan(an)-np.tan(a)))
 sp=36*16*pad*.000134+(.08 if pad else 0)
 # translated shoe, exact integral with linear trailing pad slope
 ds=-2*16*18*.000134*np.tan(2*RAD)*shift
 b=(.55515*shift+ds*(119+shift-x)+sp*(-182-x)+.06*(xb+240)+dm*(119-x)+M*(46.5-x)+bal*(240+x)+tail*(338-x))/(x-xb)
 new=M-bal+b+tail+dm+sp+ds
 items=[(sp,np.array([-182,0,-26-pad/2]))]+[(sign*w,np.array([-182,0,zz-(pad if sign==1 else 0)])) for w,zz in [(.617472,-27),(1,-31),(.09,-28)] for sign in [-1,1]]+[(-.06,np.array([-240,0,-24])),(.06,np.array([xb,0,-24]))]+[(dm/2,np.array([119,j,-4.67+cut/2])) for j in (-160,160)]+[(-bal,np.array([-240,0,-18])),(b,np.array([xb,0,-18])),(tail,np.array([338,0,14]))]
 for j in [-160,160]:
  items.extend([(-.277575,np.array([119.475,j,-1.106])),(.277575,np.array([119.475+shift,j,-1.106])),(ds/2,np.array([119+shift,j,2.5]))])
 if shift==4. and cut==0. and not old and r==2. and pad==2.:
  shoes=pd.read_csv("shoe.csv")
  items=[i for i in items if abs(i[1][1])<1.]
  for line in shoes.itertuples():
   if line.case in ["V4","R3"]:items.append((line.g*(1 if line.case=="R3" else -1),np.array([line.x,line.y,line.z])))
  db=(M*(46.5-x)+sum(w*(p[0]-x) for w,p in items))/(x-xb)
  items.append((db,np.array([xb,0,-18])))
  b+=db;new=M+sum(w for w,p in items)
 cg=(M*c+sum(w*p for w,p in items))/new
 def tensor(p):return (p@p*np.eye(3)-np.outer(p,p))*1e-9
 I+=M*tensor(c-cg)+sum(w*tensor(p-cg) for w,p in items)
 u=Q.copy();z=Z.copy()
 u[:,0]+=new-st['mass'];u[:,1]+=x-46.5;u[:,10]+=it-.5;u[:,2]=cg[2];u[:,3]*=I[1,1]/st['Iyy']
 z[:,:3]*=np.array([I[0,0],I[2,2],I[0,2]])/np.array([st['Ixx'],st['Izz'],st['Ixz']])
 th=(17.4+u[:,15])*RAD;dz=cg[2]-st['z'];dx=x-46.5
 u[:,13]+=.001*(dz*np.cos(th)-dx*np.sin(th));z[:,7]+=.001*(dz*np.sin(th)+dx*np.cos(th))
 th0=th.copy();u[:,15]+=(a-an)/RAD;th=th0+a-an
 u[:,13]+=.001*(-(u[:,1]-xp)*(np.sin(th)-np.sin(th0))+(cg[2]+32)*(np.cos(th)-np.cos(th0)))
 z[:,7]+=.001*((u[:,1]-xp)*(np.cos(th)-np.cos(th0))+(cg[2]+32)*(np.sin(th)-np.sin(th0)))
 u[:,13]+=.001*pad*np.cos(th)
 z[:,7]+=.001*pad*np.sin(th)
 u[:,42]+=1.2*(16*pad+32*max(0.,-cut))*1e-6/.114525
 u=np.column_stack((u,np.tile([xr,an,sole,pad,shift,r],(len(u),1))))
 qq=q.copy();qq[1]=x;qq[2]=cg[2];qq[10]=it;qq[42]=u[0,42]
 pc=cloud.copy()
 ids=pd.read_csv('01_CAD_R17/sw_pts_raw.csv').id
 pc[ids.isin(['HookREF','HookBase']),2]-=pad
 sh=ids.isin(['ShoeL','ShoeR'])&(pc[:,2]<0)
 pc[sh,2]+=cut+(128-pc[sh,0])*(np.tan(an)-np.tan(a))
 pc[ids.isin(['ShoeL','ShoeR']),0]+=shift
 pc[ids.isin(['ShoeL','ShoeR'])&(~sh),2]-=shift*np.tan(2*RAD)
 Bnew=np.ascontiguousarray(pc[ConvexHull(pc).vertices]*[-.001,.001,-.001])
 return u,z,Bnew,(xp,*gl[1:]),qq,new,b
