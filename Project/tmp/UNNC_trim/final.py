from pathlib import Path
import zipfile,shutil,struct,math
exec(Path(__file__).with_name('mass.py').read_text(encoding='utf8').split('pts,sub=groups()')[0])
b=9.31
p,sub=groups()
m,x,y,z=cg(p+[('Nose',b,-122,0,-15)])
print(m,x,z)
shutil.copyfile(work/'UNNC_B.xfl',base/'AG03_UNNC_Trim.xfl')
raw=(base/'AG03_UNNC_Trim.xfl').read_bytes()
assert abs(st.unpack_from('>d',raw,150)[0]*1000-m)<1e-7
data=[]
for pos,name in [(13100,'Act'),(13388,'Act'),(14412,'Time')]:
 r=st.unpack_from('>20d',raw,pos)
 v=r[2];l=r[4];d=r[6]+r[7];moment=r[8]
 ratio=.5*1.199*.0748*v*v*l/(m*.00980665)
 data.append([name,v,r[0],l,d,l/d,moment,ratio,r[19]*1000 if name=='Time' else ''])
print(data)
save('XFLR5.csv','Polar Speed_m_s Alpha_deg CL CD CL_CD Cm Lift_weight XNP_mm',data)
sense=[]
for foam,wood,hook in [(40,160,1),(45,160,1),(50,160,1),(55,160,1),(60,160,1),(50,140,1),(50,180,1),(50,160,0.5),(50,160,2)]:
 pp,_=groups(foam,wood,True,hook)
 add=solve(pp)+b-solve(p)
 M,X,Y,Z=cg(pp+[('Nose',add,-122,0,-15)])
 sense.append([foam,wood,hook,cg(pp)[0],add,M,X,Z])
print(sense)
save('Sensitivity.csv','MPP_kg_m3 Balsa_kg_m3 Hook_g PreBallast_g EstimatedBallast_g Flight_g X_mm Z_mm',sense)
print('tray')
g=np.array([st.unpack_from('>dii24d',raw,4242+212*j)[3:] for j in range(32)]).reshape(32,8,3)*1000 if False else np.array([st.unpack_from('>dii24d',(project/'Modeling/source.xfl').read_bytes(),4242+212*j)[3:] for j in range(32)]).reshape(32,8,3)*1000
k=np.linspace(-137,-110,101)
a=np.interp(k,g[:,0,0],np.minimum(g[:,2,1],g[:,5,1])*.96)-1
h=np.interp(k,g[:,0,0],g[:,2,2]-g[:,5,2]-.1)-4
print(np.trapezoid(2*a*h,k))

