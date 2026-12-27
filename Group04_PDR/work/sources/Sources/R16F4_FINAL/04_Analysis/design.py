from engine import *
def point(state,ang=-3,it=.6):
 return np.array([*state,0,155,286,52,270,2,it,4,17.4,1.07,.008,ang,0,0,0,1,0,1,.18,.6,0,0,0,1,1,0,.5,-.4309,1,1,.04,.004,-34,-280],float)
if __name__=='__main__':
 print('height energy',1.07+16/(2*g),'LD_req10_no_touch',10/(1.07+16/(2*g)))
 rows=[]
 for x,it in [(42.65,.6),(41.5,.6),(43.25,.6),(42.65,.4),(42.65,.8),(41.5,.4),(43.25,.8)]:
  for ang in [-5,-3,-1,0]:
   p=point([40,x,1,.00080],ang,it);st=steadystate(p)
   Q=draws(p,128,166);Q[:,11:14]=p[11:14];Q[:,17]=0;Q[:,10]=Q[:,10].clip(.01,.99)
   r=batch(Q,.003)
   rows.append([x,it,ang,st[6],*np.percentile(np.maximum(0,r[:,1]),[10,50]),sum(r[:,13]),fly(p,2,.001,empty)[1]])
 out=pd.DataFrame(rows,columns='x it alpha SM P10 median out nominal'.split());out.to_csv('screen.csv',index=False);print(out.sort_values('P10',ascending=False).round(3).head(10))
