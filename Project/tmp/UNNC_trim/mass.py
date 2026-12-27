from pathlib import Path
import numpy as np, math, struct as st, csv,sys,hashlib
project=Path(__file__).resolve().parents[2]
work=project/'tmp/UNNC_trim'
base=project/'output/AG03_UNNC_retrim'
out=base/'05_Mass_and_CG'
def reader(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
rows=reader(out/'Solid_BOM.csv')
film=reader(out/'Mass_CG.csv')[1]
assert len(rows)==66 and all(float(r['Stock_mm']) in ([1,2,3,4] if r['Material']=='Balsa' else [2,3,5]) for r in rows)
def save(n,head,data):
 with (out/n).open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f);w.writerow(head.split());w.writerows(data)
def cg(p):
 a=np.array([r[1:] for r in p])
 return a[:,0].sum(),*np.average(a[:,1:],weights=a[:,0],axis=0)
def groups(rho=50,wood=160,extra=True,hook=1):
 groups={}
 for r in rows:
  g={'01':'Body','05':'Body','02':'Wing','03':'Tail','04':'Fin'}[r['Group'][:2]]
  f=float(r['Density_kg_m3']);k=(wood if r['Material']=='Balsa' else rho)/f
  m=float(r['Mass_g'])*k
  x=np.array([float(r[c+'_mm']) for c in 'XYZ'])
  xx,yy,zz,xy,xz,yz=np.array([float(r[i+'_gmm2']) for i in ['Ixx','Iyy','Izz','Ixy','Ixz','Iyz']])*k
  I=np.array([[xx,xy,xz],[xy,yy,yz],[xz,yz,zz]])
  groups.setdefault(g,[]).append((m,x,np.eye(3)*np.trace(I)*.5-I))
 mf=float(film['Mass_g'])*(1.05 if extra else 1)
 groups['Wing'].append((mf,np.array([54.609369,0,-.433192]),np.diag([110**2,680**2,6**2])*mf/12))
 pts=[];bygroup=[]
 for key,parts in groups.items():
  m=sum(a for a,x,I in parts);c=sum(a*x for a,x,I in parts)/m
  S=sum(I+a*np.outer(x-c,x-c) for a,x,I in parts)/m
  c[1]=0;S[0,1]=S[1,0]=S[1,2]=S[2,1]=0
  bygroup.append((key,m,*c))
  # four equivalent points match the group's centroid and second moments
  for j,d in enumerate(np.array([[1,1,1],[1,-1,-1],[-1,1,-1],[-1,-1,1]])):
   pts.append((key+str(j+1),m/4,*(c+np.linalg.cholesky(S)@d)))
 if extra:
  others=[('Glue',1.,60,0,-6),('Hook',hook,0,0,-26)]
  pts+=others;bygroup+=others
 return pts,bygroup
md=(project/'output/AG03_XFLR5_Trim_34.342mm/AG03_Trim.md').read_text(encoding='utf-8')
alpha,cl,cd,ld,cm=np.loadtxt(md.split('L/D   Cm\n')[1].split('```')[0].splitlines()).T
def calc(pts,b):
 m,x,y,z=cg(pts+[('Nose',b,-122,0,-15)])
 coeff=m*.00980665/(8*1.199*.0748)
 assert min(cl)<coeff<max(cl)
 a,d,h=[np.interp(coeff,cl,v) for v in [alpha,cd,cm]]
 al=math.radians(a)
 return h+((x-34.342288)*(coeff*math.cos(al)+d*math.sin(al))-(z+4.426059)*(d*math.cos(al)-coeff*math.sin(al)))/110,m,x,z,a,coeff
def solve(pts):
 l=0;h=14
 for i in range(45):
  b=(l+h)/2
  if calc(pts,b)[0]>0:l=b
  else:h=b
 return b
pts,sub=groups()
b=solve(pts) if len(sys.argv)<2 else float(sys.argv[1])
print('no ballast',cg(pts),'solution',b,calc(pts,b))
nose=('Nose',b,-122,0,-15)
pts.append(nose);sub.append(nose)
m,x,y,z=cg(pts)
save('Flight.csv','Component Mass_g X_mm Y_mm Z_mm',sub+[('Total',m,x,y,z)])
print(sub)
save('Points.csv','Name Mass_g X_mm Y_mm Z_mm',pts)
I=np.zeros((3,3))
for name,mi,xi,yi,zi in pts:
 r=np.array([xi-x,yi-y,zi-z]);I+=mi*(np.dot(r,r)*np.eye(3)-np.outer(r,r))*1e-9
data=bytearray((project/'Modeling/source.xfl').read_bytes())
assert hashlib.sha256(data).hexdigest() in md
data[12849]=1
for j in [1156,2556,3274,11022]:st.pack_into('>d',data,j,0.)
for j in [150,12160,12880]:
 st.pack_into('>dddd',data,j,m/1000,x/1000,0,z/1000)
 if j>150:st.pack_into('>dddd',data,j+32,I[0,0],I[1,1],I[2,2],I[0,2])
# equivalent point weights, no double-count of old distributed masses
def point(i):
 tag=i[0].encode('utf-16be')
 return st.pack('>4di',*[k/1000 for k in i[1:]],len(tag))+tag
data[11514:11554]=st.pack('>i',len(pts))+b''.join(map(point,pts))
dest=work/(sys.argv[2] if len(sys.argv)>2 else 'UNNC_A.xfl')
dest.write_bytes(data)
print(dest)

