from pathlib import Path
exec(Path('work/replay.py').read_text(encoding='utf8').split("un=u.copy()")[0])
rows=[]
def capture(dm,drag,mm,r):
 dp=(np.percentile(r[:,2],[10,50])-np.percentile(f5[:,2],[10,50]))*100
 ci,_=bootstrap_ci(r,f5)
 rows.append([dm,drag,mm,*np.percentile(r[:,2],[10,50,90]),*dp,*ci,int(r[:,9].sum()),int(r[:,10].sum()),sum(r[:,2]>f5[:,2])])
 print("RESULT",rows[-1],flush=True)
capture(0.,0.,ver['m_flight_g'],xn)
Mver=ver['m_flight_g']; Cver=np.array(ver['cg_mm']); Iver=np.array(ver["inertia_kgm2"])
for dm in [0.,.1,.2,.3]:
 dmb=dm*(338.-46.25)/(248.+46.25)
 inc=[(dm,np.array([338.,0.,14.])),(dmb,np.array([-248.,0.,-18.]))]
 tot=Mver+dm+dmb
 CM=(Mver*Cver+sum(mass*loc for mass,loc in inc))/tot
 II=Iver+Mver*pa(Cver-CM)*1e-9+sum(mass*pa(loc-CM)*1e-9 for mass,loc in inc)+dmb*np.diag([24.,120.,120.])*1e-9
 ver['m_flight_g']=tot; ver['cg_mm']=CM; ver['inertia_kgm2']=II
 for drag in [0.,0.003]:
  if not (drag or dm):continue
  ut,zt=u.copy(),z.copy()
  adjust(ut,zt,M,cg,I)
  ut[:,c3.DXDRAG]+=drag
  r=check(f"cad +{dm} g drag {drag}",ut,zt,B)
  capture(dm,drag,tot,r)
pd.DataFrame(rows,columns='tail drag mass p10 p50 p90 dp10 dp50 low high deep steep wins'.split()).to_csv(scratch/'results.csv',index=False)
un=an.copy();un[:,58]=0.; nop=check('CADnoFront',un,zn,B)
print('remained deep without front, new',sum((nop[:,9]>0)&(xn[:,9]>0)),sum((nop[:,9]>0)&(xn[:,9]==0)))
uv=an.copy();uv[hold,11]=np.median(an[hold,11]);mv=check('CADVmed',uv,zn,B)

