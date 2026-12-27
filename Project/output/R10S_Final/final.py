from study import *
q=np.loadtxt('all.csv',delimiter=',')
valid=q[(q[:,21]==.8)&(q[:,28]==0)&(q[:,44]==0)&(q[:,33]>=2.2)]
best=[]
for r in valid[valid[:,29].argsort()[::-1]]:
 if not any(np.allclose(a[[15,16]],r[[15,16]]) for a in best):best.append(r)
 if len(best)==5:break
print('all',len(q),'complete',sum(q[:,28]==0),'max',q[:,29].max(),'in range',len(valid))
def trace(p,name,tab):
 np.savetxt(name+'in.csv',np.r_[p[:19],1][None],delimiter=',')
 with open(name+'.csv','w') as f:subprocess.run(['./flight.exe',name+'in',tab],stdout=f,check=True)
rng=np.random.default_rng(10174);n=3000
N=lambda sd:rng.normal(0,sd,n)
U=lambda a,b:rng.uniform(a,b,n)
v=4+N(.15);g=17.4+N(.5);h=1.05+N(.02);A=N(.5);q0=N(10);D=U(.005,.012);d=U(.8,1.2);dm=U(-.25,.25);dx=U(-.25,.25);ii=U(.95,1.05);J=U(0,.003)
out=[]
for j,r in enumerate(best):
 p=np.repeat(r[None,:19],n,axis=0);p[:,0]+=dm;p[:,1]+=dx;p[:,3]*=ii;p[:,6]=d;p[:,7]=v;p[:,8]=g;p[:,9]=h;p[:,10]=D;p[:,11]+=A;p[:,14]=.003
 a=np.radians(p[:,11]);lever=(27+p[:,2])*np.cos(a)-(p[:,1]+57.2)*np.sin(a)
 row=[j+1,*r[[19,20,15,24,4,11,21,22,23,0,1,25,3,26,27,29,33,35,41,42,43]]]
 for label,F in [('zero',0),('residual',J)]:
  p[:,12]=q0+np.degrees(F*lever*.001/p[:,3])
  res=run(str(j+1)+label,p)
  done=res[:,0]==0;ok=done&(res[:,-1]==0);over=res[:,1]>10
  row.extend([done.sum(),ok.sum(),(over&done).mean(),(over&ok).mean(),*np.quantile(res[done,1],[.5,.1]),((res[:,13]==0)&done).mean(),(over&ok&(res[:,13]==0)).mean()])
 row[21]="NA" if row[21]==99 else row[21];out.append(row)
 print(row)
with open('top5.csv','w',newline='') as f:
 w=csv.writer(f);w.writerow('rank b c arm VH tail alpha unit front side mass cg SM I trim CLt distance vmin margin time_over_limit_s maxTail h9'.split()+[label+'_'+k for label in ('J0','JU') for k in 'complete domain raw10 domain10 median P10 zero_stall_rate strict10'.split()]);w.writerows(out)
r=best[0];mass(r[15],r[19],r[20],r[21]*r[22],r[21]*r[23],True)
trace(r,'R10S','table')
a=np.loadtxt('../R10D/aero/data.csv',skiprows=1,delimiter=',');a=a[a[:,0]==-1.4]
t=np.array([np.interp(np.arange(-4,13),a[:,1],v) for v in a[:,2:].T]).T
np.savetxt('old.csv',np.tile(np.c_[t,np.zeros(17)],(5,1)),delimiter=',')
old=np.array([30.37125,30.13437,-5.6547,.00047,-1.4,-57.2,1,4,17.4,1.05,.008,0,0,0,.005,326.55,15400,.11,0])
trace(old,'R10','old')
p=np.array(best)[:,:19];p[:,18]=1;print('conservative',run('sensitivity',p)[:,1])

