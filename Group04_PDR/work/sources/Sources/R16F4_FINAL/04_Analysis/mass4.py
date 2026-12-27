from hull import *
import json
def mat(k,m):
 if m!='Balsa':return {'MPP':'M5','Birch':'P2','Film':'60gsm','Reference':'REF'}[m]
 if k.startswith('Saddle') or 'Spar' in k or k.endswith('_LE') or k.startswith('Shoe'):return 'B4'
 if k.startswith(('Seat','Frame','DriveFrame','TailWeb','KeyWeb','End')) or 'Rib' in k or k.endswith('_TE'):return 'B2'
 return 'B1'
A=[];vol={}
for k,m,t,x,y,z,v in list(csv.reader(open('mass_audit.csv')))[1:]:
 s=read('parts/'+k+'.step');g=GProp_GProps()
 (BRepGProp.VolumeProperties_s if float(v) else BRepGProp.SurfaceProperties_s)(s,g,1e-7)
 j=np.array([[g.MatrixOfInertia().Value(i,h) for h in (1,2,3)] for i in (1,2,3)])/g.Mass()
 if m=='Reference':continue
 vol[k]=float(v)
 A.append([k,mat(k,m),float(t),np.array([float(x),float(y),float(z)]),j])
def equiv(k,m,x,z,L,W,H,tag='Glue'):
 b=np.square([L,W,H]);A.append([k,tag,m,np.array([x,0.,z]),np.diag((b.sum()-b)/12)])
equiv('HookREF',1,12,-31,34,10,6,'School_est')
equiv('HookBond',.09,12,-28,34,10,.2)
equiv('BlockBond',.06,-220,-24,30,10,.2)
equiv('NoseBond',.35,-166,-16,300,16,18)
equiv('CentreBond',.36,66,-12,202,18,18)
equiv('WingBond',.6,60,8,130,650,6)
equiv('TailBond',.49,270,-6,150,48,24)
equiv('Group04',.04,75,-15,42,18,10,'Mark')
def state():
 M=sum(a[2] for a in A);p=sum(a[2]*a[3] for a in A)/M
 def pa(q):return np.eye(3)*(q@q)-np.outer(q,q)
 J=sum(a[2]*(a[4]+pa(a[3]-p)) for a in A)*1e-9
 return dict(g=M,cg=p.tolist(),J=J.tolist())
dry=state();T=38.;mb=dry['g']*(dry['cg'][0]-T)/(T+220)
equiv('BlockSPACE',mb,-220,-18,0,0,0,'Weigh_point')
loaded=state();np.savetxt('state4.txt',[loaded['g'],T,loaded['cg'][2],loaded['J'][1][1]])
print(dry,mb,loaded)
json.dump(dict(dry=dry,loaded=loaded,mb=mb),open('mass4.json','w'),indent=2)
with open('../03_Assembly/BOM.csv','w',encoding='utf-8-sig',newline='') as f:
 w=csv.writer(f);w.writerow('Part Stock qty g X Y Z gmmX gmmY gmmZ Ixx Iyy Izz Ixy Ixz Iyz stock_mm mm3 kg_m3 film_net_mm2'.split())
 for k,tag,m,p,J in A:
  d=p-np.array(loaded['cg']);I=m*(J+np.eye(3)*(d@d)-np.outer(d,d))*1e-9
  w.writerow([k,tag,1,m,*p,*(p*m),*np.diag(I),I[0,1],I[0,2],I[1,2],tag[-1] if tag in ('B1','B2','B4','P2','M5') else '',vol.get(k,''),m*1e6/vol[k] if vol.get(k) else '',m/.000063 if tag=='60gsm' else ''])
