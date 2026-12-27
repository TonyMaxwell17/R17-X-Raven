import os,sys
from pathlib import Path
scratch=Path(__file__).resolve().parent
os.environ['NUMBA_CACHE_DIR']=str(scratch/'cleancheck')
os.environ['NUMBA_NUM_THREADS']='6'
os.environ['OPENBLAS_NUM_THREADS']='1'
src=Path(os.environ['REC'])/'step4_full_2820_validation.py'
code=src.read_text(encoding='utf-8').split('def main():')[0]
code=code.replace("os.environ['NUMBA_CACHE_DIR'] = str(W / 'cache_step4')",'')
exec(compile(code,str(src),'exec'))
print('DB',c3.DB_KEYS)
cad=W/'03_CAD_R17_R4_1'
ver=json.loads((cad/'cad_r4_1_verification.json').read_text())
u,z,B0,G,qq,M,bal,cg,I,pc=build_exact_r4_variant(46.25,2.,2.,6.,-248.,birch_cap=True)
args=polar_r4()
f=np.load(W/'R4.1_final_2820.npz')
assert np.all(f['idx']==hold)
def check(name,a=u,b=z,B=B0,g0=G,ar=args,dt=0.0005):
 fl,lc,pn=batch_coupled_gen(a[hold],b[hold],BRAKES[hold],*g0,25.,True,dt,8.,B,*ar)
 deep=fl[:,9]==1
 print(name,'quant',np.percentile(fl[:,2],[10,50,90]),'flags deep steep stall fail out pin35 h6 h9',sum(deep),int(fl[:,10].sum()),int(fl[:,6].sum()),sum(fl[:,0]!=0),sum((lc[:,9]>0)|(fl[:,7]>0)),sum(pn[:,1,:,0].min(1)<-1.e-5),sum(pn[:,0,0,5]<-1.e-6),sum(pn[:,0,1,5]<-1.e-6),'v0',np.percentile(a[hold,11],[10,50,90]),'deep low20',sum(deep & (a[hold,11]<=np.quantile(a[hold,11],.2))), 'maxalpha, >12, >18',fl[:,5].max(),sum(fl[:,5]>12),sum(fl[:,5]>18))
 if name=='R17X':print('diff vs NPZ',[(k,np.max(abs(r-f[k]))) for r,k in zip([fl,lc,pn],['fl','lc','pn'])])
 return fl
def compare(a,r):
 print('wins',sum(a[:,2]>r[:,2]),'dP10 P50 cm',(np.percentile(a[:,2],[10,50])-np.percentile(r[:,2],[10,50]))*100)
 print('bootstrap CIs',bootstrap_ci(a,r))
print('raw polar @4',R4_CL_R[4],R4_CD_R[4],R4_CL_R[4]/R4_CD_R[4])
print('aerogen R17, F5',aero_gen(qq,4.,4.,0.,*args,False),aero_gen(Qf5_0[0],4.,4.,0.,*F5_RANS_ARGS,False),'SM',sm4_r(qq,args))
print('flight inputs V0,gamma,z,dtheta, q deg/s percentiles',np.percentile(u[hold][:,[11,12,13,15,16]],[0,10,50,90,100],axis=0))
x=check('R17X')
uf=np.column_stack((Qf5,np.tile([126.,8.1*RAD,-5.95+2*np.tan(8.1*RAD),0.,0.,2.],(len(Qf5),1)),np.full(len(Qf5),1.0)))
f5=check('F5',uf,Zf5,Bf5,(seat(2.),*glf5[1:]),F5_RANS_ARGS)
compare(x,f5)
compare(x,np.load(W/'R4_corrected_2820.npz')['fl'])
pts=pd.read_csv(cad/'sw_pts_raw.csv')[['x','y','z']].values
B=np.ascontiguousarray(pts[ConvexHull(pts).vertices]*[-.001,.001,-.001])
an=u.copy(); zn=z.copy()
def adjust(aa,bb,M,cg,I):
 dm=ver['m_flight_g']-M; dz=ver['cg_mm'][2]-cg[2]; th=(17.4+aa[:,15])*RAD
 aa[:,0]+=dm; aa[:,2]+=dz;aa[:,13]+=.001*dz*np.cos(th);bb[:,7]+=.001*dz*np.sin(th)
 In=np.array(ver['inertia_kgm2'])
 aa[:,3]*=In[1,1]/I[1,1]
 for j,(v,w) in enumerate([(0,0),(2,2),(0,2)]):bb[:,j]*=In[v,w]/I[v,w]
 aa[:]=energy_scale_v(aa,Qf5,'work_cart0')
adjust(an,zn,M,cg,I)
xn=check('CURRENT_CAD',an,zn,B); compare(xn,f5)
un=u.copy();un[:,58]=0.; nop=check('noFront',un)
print('remained deep without front, new',sum((nop[:,9]>0)&(x[:,9]>0)),sum((nop[:,9]>0)&(x[:,9]==0)))
uv=u.copy();uv[hold,11]=np.median(u[hold,11]);mv=check('Vmed',uv)
vel=u.copy();vel[:,11]=4.0; uf[:,11]=4.
v4=check('V4fixed',vel)
v4f=check('F5V4fixed',uf,Zf5,Bf5,(seat(2.),*glf5[1:]),F5_RANS_ARGS);compare(v4,v4f)
for dm in [0.1,0.2,0.3]:
 ut,zt,Bt,gt,qt,*_=build_exact_r4_variant(46.25,2.,2.,6.,-248.,birch_cap=True,extra_tail_g=dm)
 ut[:,c3.DXDRAG]+=.003
 var=check('tail+%.1fg/CD+.003'%dm,ut,zt,Bt,gt)
 compare(var,f5)

