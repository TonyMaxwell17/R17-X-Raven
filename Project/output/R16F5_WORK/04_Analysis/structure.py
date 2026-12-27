from flight6 import *
p=config('F4');M=p[0]*.001;W=M*g;L=347;I=4*7.5**3/12
a=[]
for n in [1,2,3,4]:
 for E in [2000,4000]:
  load=W*n/2;mom=load*L/2
  a.append([n,E,load,mom,mom*3.75/I,load*L**3/(8*E*I),mom/(2*36*7.2*4.8),mom/(2*2*7.2**2/6),1.5*load/(4*7.5),load/(2*133)])
pd.DataFrame(a,columns='n E_MPa N M_Nmm stress_MPa tip_mm bondAvg_MPa plyBend_MPa shear_MPa seatAvg_MPa'.split()).to_csv('loads.csv',index=False)
print(a[4])
x=np.linspace(200,308.75,500);w=18-12*(x-200)/154.75;h=20-14*(x-200)/154.75
I=(w*h**3-(w-2)*(h-2)**3)/12
T=.6*4.5**2*.286*.052*.5
print('tail',T,max(T*(308.75-x)*h/(2*I)),np.trapezoid(T*(308.75-x)**2/(2000*I),x))
b,names=shapes('F4')
rows=[]
for what,j,vals in [('tail',10,[.4,.55,.7]),('cg',1,[37.5,38.5]),('mount',15,[-7.8,-8.4]),('rough',18,[.15]),('N5',20,[1.]),('tailEff',27,[.7,1.1]),('wingDiff',-1,[-.3,.3]),('hook_g',-2,[.5,1.5]),('cm',26,[-.005,.005])]:
 for val in vals:
  z=np.r_[normal('F4'),0.];P=p.copy()
  if j==-1:z[4]=val
  elif j==-2:
   dm=val-1;db=-26*dm/258
   P[0]+=dm+db;P[2]=(p[0]*p[2]-31*dm-18*db)/P[0];P[3]+=(dm*(26**2+31**2)+db*(258**2+18**2))*1e-9
  else:P[j]=val
  for v in (3.5,4.):
   P[11]=v
   o=run(P,z,b,.001,np.empty((0,17)));rows.append([what,val,v,*o])
pd.DataFrame(rows,columns=['item','value','v',*fields6]).to_csv('sensitivity.csv',index=False)
d=pd.read_csv('F4_trace.csv')
k=d.margin.idxmin();print(d.loc[[0,d.H.idxmax(),d.V.idxmin(),k,1200,len(d)-2],['time','H','V','alphaW','gamma','q','margin','adot']].to_string())
v0=5.04442;A=.27355
r=.286*.052/.10757;vh=r*270/155
q=pd.DataFrame({'a':grid,'CL':base4[:,0],'CmLE':base4[:,3],'ct':base4[:,5],'Cm25wing':base4[:,3]+.25*base4[:,4]+vh*base4[:,5],'CmCG':[aero(p,4.,x,0.,True)[2] for x in grid]})
q.to_csv('pitch.csv',index=False)
print(q.iloc[5:7])
print('epsilon',A+.55+.09405/np.interp(A,grid,rate4[:,5]))
a=d.alpha[k];row=np.array([np.interp(a,grid,b) for b in base4.T[7:]])
print('peak',np.argmax(row),max(row),row[[0,27,28,55]])
np.savetxt('critical_span.csv',row)
print('lag at k',(d.q[k]-d.adot[k])*(-3.4225/.34434)*.155/(2*d.V[k]*rad))

