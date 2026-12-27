from hull import *
import shutil
base=Path('../../R16F_Final')
cad=Path('../01_CAD')
keep=[]
for r in list(csv.reader(open('base.csv')))[1:]:
 k=r[0]
 if 'Rib' in k or 'Spar' in k or k.startswith(('LoadShim','Joiner','Hook','Fin','Shoe')) or k in ('Frame6','Taper','Saddle','Stab'):continue
 keep.append(k)
 for p,s in [(base/'parts'/(k+'.step'),Path('parts')/(k+'.step')),(base/'SW'/('R16F_'+k+'.SLDPRT'),cad/('F4_'+k+'.SLDPRT'))]:
  if not s.exists():shutil.copyfile(p,s)
 rows.append([*r[:2],*map(float,r[2:])])
 if r[1]!='Film':P[k]=read('parts/'+k+'.step')
Path('native/keep.txt').write_text('\n'.join(keep))
def slab(ps,y,w):return prism(poly([[x,y,z] for x,z in ps]),[0,w,0])
def shift(s,v):
 tr=gp_Trsf();tr.SetTranslation(gp_Vec(*v));return BRepBuilderAPI_Transform(s,tr,True).Shape()
def build(k,fn,mat='Balsa'):
 if Path('parts/'+k+'.step').exists():
  t=read('parts/'+k+'.step');v,x,y,z=props(t);assert len(solids(t))==1 and BRepCheck_Analyzer(t).IsValid()
  rows.append([k,mat,v*{'Balsa':134,'MPP':45,'Birch':536}[mat]*1e-6,x,y,z,v]);P[k]=t
 else:add(k,fn(),mat)
def rear():
 air=np.loadtxt('polar4/HT.dat',skiprows=1)
 def hs(y):return profile([[295.75+52*x,y,52*z] for x,z in air])
 ht=installed(loft([hs(-143),hs(143)]),.55,295.75)
 spar=installed(box(309.35,-143,-1,4,286,2),.55,295.75)
 tab=box(316,-.5,-8,10,1,22)
 build('TailSpar',lambda:spar)
 build('Stab',lambda:cut(cut(ht,spar),tab),'MPP')
 build('Fin',lambda:cut(read(base/'parts/Fin.step'),tab),'MPP')
 build('FinKey',lambda:tab)
 build('FinCollar',lambda:cut(cut(box(300,-2.5,-.2,41,5,2.2),ht),tab),'MPP')
 def top(x):return -6+3*(x-200)/154.75
 build('Saddle',lambda:cut(cut(slab([(298,top(298)),(344,top(344)),(344,-.47),(298,-.47)],-2,4),ht),tab))
 build('Taper',lambda:cut(read(base/'parts/Taper.step'),tab))
 def inner(x):
  t=(x-200)/154.75;return 8-6*t,-25+17*t,top(x)-1
 for k,a in [('TailWeb',262),('KeyWeb',320)]:
  def sec(x):
   w,b,t=inner(x);return poly([[x,y,z] for y,z in [(-w,b),(w,b),(w,t),(-w,t)]])
  build(k,lambda:cut(loft([sec(a),sec(a+2)]),tab) if a==320 else loft([sec(a),sec(a+2)]))
 build('Frame6',lambda:box(181,-8,-25,2,16,18))
 for sg,key in [(-1,'L'),(1,'R')]:
  def sec(x):
   w=inner(max(200,x))[0]
   return poly([[x,sg*y,z] for y,z in [(w,-22),(w-1,-22),(w-1,-8),(w,-8)]])
  build('Lap'+key,lambda:loft([sec(x) for x in [185,200,215]]))
def gear():
 build('HookBase',lambda:box(-6,-8,-28,36,16,2),'Birch')
 for x,k in [(1,'DriveFrameF'),(21,'DriveFrameA')]:build(k,lambda:box(x,-8,-25,2,16,18))
 build('HookREF',lambda:shift(read(base/'parts/HookREF.step'),[292,0,0]))
 rows[-1][1]='Reference';rows[-1][2]=0.
 for side,sg in [('R',1),('L',-1)]:
  def sole(x):return -.95+(128-x)*np.tan(np.deg2rad(8.1))
  blank=slab([(110,sole(110)),(128,sole(128)),(128,4),(110,4)],sg*160-8,16)
  build('Shoe'+side,lambda:min(solids(BRepAlgoAPI_Cut(blank,P['Pad'+side]).Shape()),key=lambda q:props(q)[3]))
def wing4():
 for sg,k in [(1,'R'),(-1,'L')]:
  blank=loft([section(0),section(sg*347)])
  def beam(w,x,z,h):
   return prism(poly([[u,0,v] for u,v in [(x,z),(x+w,z),(x+w,z+h),(x,z+h)]]),[0,sg*347*C,347*H])
  build('W'+k+'_Spar',lambda:installed(beam(4,44.035,.30,7.5)))
  for j,t in enumerate([7,49,91,132,160,206,253,300,346]):
   def rib():
    block=box(4,(sg*t-1)*C,-10,141,2*C,50)
    q=solids(BRepAlgoAPI_Common(blank,block).Shape())[0]
    return installed(cut(q,beam(4 if j else 8,44.035 if j else 42.035,.3,12)))
   build('W'+k+'_Rib%02d'%j,rib)
 for k,x in [('F',42.035),('A',48.035)]:
  build('Joiner'+k,lambda:installed(prism(poly([[x,y*C,z+abs(y)*H] for y,z in [(-36,.3),(0,.3),(36,.3),(36,7.5),(0,7.5),(-36,7.5)]]),[2,0,0])),'Birch')
rear();gear();wing4();write()
print('count',len(keep),len(rows),flush=True)
