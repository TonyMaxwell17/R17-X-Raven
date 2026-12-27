from pathlib import Path
s=Path(__file__).with_name('baycompare.py').read_text(encoding='utf8')
s=s.split('caseA=model')[0]
s=s[:s.index(" print(nm,\"normal")] + """ median = np.median(zarr[hold,7])
 print('initial',nm,'launch offset',median)
""" +s[s.index(" def coeff("):]
s=s[:s.index(" print(\"coeffs")] +s[s.index(" def reach("):]
s=s[:s.index(' for al in [2.,3.')] + """
 return p,z,B,geom,args,point
"""
exec(s)
def trial(nm,param):
 p,z,B,geom,args,point=model(nm,param)
 zz=z[7]; z[7]=float(np.median(param[1][hold,7]))
 print('Z7',zz,z[7])
 hh=np.median(param[0][hold,13])
 for hei in [1.05,hh]:
  p[13]=hei
  y,lc,pn=launch(p,z,.10,geom,B,args)
  end=flight(p,z,B,args,y)
  _,v,a,b,margin,power,L,D,k=c3.deriv_gen(y,p,z,*args)
  ga=np.arctan2(-y[5],y[3])/RAD
  print('state',nm,hei,'x,H,v,gamma,alpha,q', y[0],-y[2],v,ga,a,y[10],L,D,k,'end',end)
  def run(t):
   out=point(a,v,ga,-y[2],t)
   print('common',nm,hei,t, out[:5], 'raw',y[0]+out[3], 'score',y[0]+out[3]-z[7])
  run('fixed'); run('var')
  print('fixed4',point(4.,4.,17.4,hei)[3]-z[7], 'free',flight(p,z,B,args)[2])
  p2=p.copy();p2[13]=hei;p2[11]=4.
  for t in [.36,.46,.6,.8,1.,1.2,1.4,1.6]:
   if t==.36: a0=y.copy()
   else:
    for j in range(round((t-prev)/.0005)):
     d=c3.deriv_gen(a0,p2,z,*args)[0]
     a0 +=0.0005*c3.deriv_gen(a0+.00025*d,p2,z,*args)[0]
   prev=t
   _,vv,aa,bb,mm,pw,l,d,kk=c3.deriv_gen(a0,p2,z,*args)
   print('time',nm,t,'dist,h,v,alpha,theta,cm,cl',np.round([a0[0],-a0[2],vv,aa,a0[7]/RAD,kk,l],5))
   if -a0[2] <.18:break
for nm,parm in [('A',a_inputs),('F',F5params)]:trial(nm,parm)
