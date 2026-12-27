from pathlib import Path
def edit(file,fn):
 p=Path(file);s=p.read_text()
 if 'F4' not in s:p.write_text(fn(s))
edit('engine.py',lambda s:s.replace('LIMS=np.array',"""F4=np.load(here/'new.npz')
grid,base4,rate4=F4['a'],F4['b'],F4['r']
LIMS=np.array""").replace(' L0=0.;',""" if P[37]==12:
    ix=min(10,max(0,np.searchsorted(grid,A)-1))
    frac=max(0.,min(1.,(A-grid[ix])/(grid[ix+1]-grid[ix])))
    rate=(1-frac)*rate4[ix]+frac*rate4[ix+1]
    a=(1-frac)*base4[ix]+frac*base4[ix+1]+(it-.55)*rate
    aa=a;b0=a+rate;bb=b0;s=0.;ii=2;k0=1.;k1a=k2a=k3=0.
 L0=0.;"""))
edit('flight6.py',lambda s:s.split("if __name__")[0].replace(" if k=='D':"," if k=='F4':p=point(np.loadtxt('state4.txt'),-8.1,.55);p[37]=12;p[36]=-32\n if k=='D':").replace("if k=='F':\n  j=np.array(json.load(open('mass.json'))","if k in ['F','F4']:\n  j=np.array(json.load(open('mass4.json' if k=='F4' else 'mass.json'))").replace(' ca,sa,cb',''' if P[37]==12:
  Y=-.17730*(b-2*.277/.694*rh)
  Cl=-.09302*b-.59*ph+.15*L*rh-.45*Z[4]*rad
  Cn=.06536*(b-2*.277/.694*rh)-.012*rh
 ca,sa,cb''').replace(' y=np.zeros(12);',''' G=P[12]*rad
 mn=99.;dur=0.;mq=0.;deep=0.;period=0.;nz=0.;negative=0.
 y=np.zeros(12);''').replace('  if a+Z[3]>12','''  mn=min(mn,margin);mq=max(mq,abs(y[10]));nz=max(nz,abs(.6*.10757*v*v*L/(g*P[0]*.001)))
  if margin<0:dur+=dt
  if a+Z[3]<-8:negative+=dt
  period=period+dt if a+Z[3]>12 else 0.;deep=max(deep,period)
  if a+Z[3]>12''').replace('res,N])','''res,N,mn,dur,mq,deep,float(deep>=.10 or amax>18),np.sqrt(y[3:6]@y[3:6]),y[5],-m.atan2(y[5],m.hypot(y[3],y[4]))/rad,float(y[5]>2 or y[7]<-25*rad),nz,negative,amax+2+Z[3]])''').replace('len(A),18','len(A),30').replace("residual n'","residual n margin seconds qmax deepSeconds globalProxy Vend down gammaEnd dive nPeak negBlendSec alphaWmax'").replace('.36*m.cos(G)', '.34*m.cos(G)').replace('cache=True','cache=False'))

