from pathlib import Path
s=Path(__file__).with_name('baycompare.py').read_text(encoding='utf8')
s=s[:s.index('i=45')]+s[s.index('from scipy.integrate'):s.index(' print(nm,"normal"')]
exec(s+' return p,z,B,geom,args\n')
p,z,B,geom,args=model("A",a_inputs)
for flag in [False,True]:
 def c(a):return aero_gen(p,4.,float(a),0.,flag,*args[1:],True)
 print('RANS',flag)
 for a in range(-8,12):
  if a in [0,4,5,6]:print(a,c(a))
  if c(a)[2]*c(a+1)[2]<0:
   aa=brentq(lambda x:c(x)[2],a,a+1)
   print('CROSS',aa,c(aa))
print('4.139',c(4.139))
