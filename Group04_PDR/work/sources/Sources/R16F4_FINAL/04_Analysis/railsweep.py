from pathlib import Path
s=Path('rail4.py').read_text().replace('def screen(P,Z,br,delay,skew,drop,reb):','def screen(P,Z,br,delay,skew,drop,reb,B):').replace('np.full(9','np.full(12').replace('  for j in range(4):','''  if i%4==0:
   # continuous track plane, up to rail end; evaluate hull vertices & conservative infinite-plane minimum
   proj=rr.T@down
   h=(P[13]-1.05+.34*m.sin(G))*m.cos(G)*1000-1000*(y[:3]@down)
   for k in range(len(B)):
    g0=h-proj[0]*(B[k,0]*1000+C[0])-proj[1]*1000*B[k,1]-proj[2]*(B[k,2]*1000+C[2])
    gaps[9]=min(gaps[9],g0)
  for j in range(4):''').replace('    if j==0 and x<355','''    if j==0 and trial and i<=50:gaps[10]=min(gaps[10],-34-z)
    if j==3 and trial and x-P[37]>=.5 and gaps[11]==999.:gaps[11]=-32-z
    if j==0 and x<355''').replace(' vals=[screen(p,z,b,d,k,h,r)',' B,_=shapes(key)\n vals=[screen(p,z,b,d,k,h,r,B)').replace('pinRebound\'','pinRebound trackLower front50 pinAtSlack\'').replace('.0125,.0075)', '.0125,.0075,B)').replace(" print('nom',",""" print('extra',out.iloc[:,9:12].quantile([0,.5,1]),(out.front50<-.05).sum(),(out.trackLower<0).sum())
 combined=pd.read_csv(key+'_MC.csv').merge(out,on='sample')
 combined.to_csv(key+'_all.csv',index=False)
 print('nom',""")
Path('contact.py').write_text(s)

