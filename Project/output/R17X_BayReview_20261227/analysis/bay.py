"""CAD clearance test of process A and a rejected hatch. mm, g. Use geom.py imports."""
from geom import *
import math
m=match(read(A/'R17_Body.step'))
base={k:v for k,v in m.items() if k not in ('BlockSPACE','DeckSeal')}
deck=m['DeckSeal']; space=m['BlockSPACE']
checks=[]
def assess(stage,label,u,parts):
 for name,v in parts.items():
  d=dist(u,v);ov=common(u,v) if d<1e-5 else 0.
  checks.append([stage,label,name,d,ov])
def state(name,parts,expected=None):
 p=out/(name+'.step')
 write(p,parts.values())
 a=read(p);ns=len(list(sub(a,TopAbs_SOLID)))
 assert ns==len(parts),(name,ns,len(parts))
 return ns
def sweepbox(s,h):
 x,y,z,u,v,w=bounds(s);return box(x,u,y,v,z,w+h)
# A. Transparent calculation solids are kept out of the native assembly.
for id in ('DeckSeal','BlockSPACE','Bow2','Frame1','DriveFrameF','BalanceBed','Belly','SideL','SideR','HookREF','HookShim'):
 for k,v in m.items():
  if k!=id and dist(m[id],v)<1.e-5:assess('source_contact',id,m[id],{k:v})
assess('A_closed_forbidden','22x12x12_sweep',sweepbox(space,34),{'DeckSeal':deck})
assess('A_open','22x12x12_sweep',sweepbox(space,34),base)
trial=box(-258,-238,-6,6,-23.8,-12)
glue=box(-258,-238,-6,6,-24,-23.8)
h=34
tol=box(-258.25,-237.75,-6.25,6.25,-23.9,-11.9+h)
tool=box(-252.25,-243.75,-7.05,7.05,-17,38)
assess('A_move','tol20_sweep',tol,base)
assess('A_move','tool_0.8_max',tool,base)
assess('A_move','glue_envelope',box(-258.5,-237.5,-6.5,6.5,-24,-23.7),base)
assess('A_seal','deck_down',sweepbox(deck,h),dict(base,block=trial))
state('A_1_trial_entry',dict(base,block=dz(trial,h)))
state('A_2_before_seal',dict(base,block=trial,glue=glue,deck=dz(deck,h)))
state('A_3_trial_closed',dict(base,block=trial,glue=glue,deck=deck))
# B rejected concept: full deck segment, two captive quarter turn locks
# Every assembly uses the imported R4.1 body except the deck and the reference space.
B='B_rejected_'
F={'rest':cut(deck,box(-269,-224,-9,9,-8,-5))}
L={'cover':box(-267.7,-224.3,-7.7,7.7,-7,-6),'limiter':box(-254,-242,-4,4,-11.8,-7)}
F.update({'xfront':box(-259,-257.4,-8,8,-24,-20),'xaft':box(-238.6,-236.6,-8,8,-24,-20),
 'left':box(-257.4,-238.6,-7.5,-5.5,-24,-20),'right':box(-257.4,-238.6,5.5,7.5,-24,-20)})
block=box(-257,-239,-5,5,-24,-12.2)
xs=[-263,-231]
for j,x in enumerate(xs):
 fixed=box(x-5 if not j else -238,x+5 if not j else -224,-8,8,-11,-9)
 F['keeper'+str(j)]=cut(fixed,box(x-2.2,x+2.2,-4.4,4.4,-12,-8))
 headcut=cyl(x,0,-8.1,4,3.2)
 L['cover']=cut(L['cover'],headcut)
 collar=box(x-4.5,x+4.5,-6.5,6.5,-9,-7)
 L['collar'+str(j)]=cut(cut(collar,headcut),cyl(x,0,-10,4,2.2))
def rotate(s,x,ang):
 t=gp_Trsf();t.SetRotation(gp_Ax1(gp_Pnt(x,0,0),gp_Dir(0,0,1)),math.radians(ang));return BRepBuilderAPI_Transform(s,t,True).Shape()
def pins(ang):
 P={}
 for j,x in enumerate(xs):
  head=cut(cyl(x,0,-8.1,2,3),box(x-3.1,x+3.1,-.5,.5,-6.8,-5))
  P['head'+str(j)]=rotate(head,x,ang)
  P['stem'+str(j)]=cyl(x,0,-11.3,3.2,2)
  P['dog'+str(j)]=rotate(box(x-4,x+4,-1,1,-13.3,-11.3),x,ang)
 return P
for a in (0,90):
 moving=dict(L,**pins(a))
 contact=dict(base,block=block,**F)
 for k,v in moving.items():assess('B_at_%d'%a,k,v,contact);contact[k]=v
 if not a:
  for k,v in F.items():assess('B_base',k,v,dict(base,block=block,**{i:s for i,s in F.items() if i!=k}))
  assess('B_base','block',block,base)
 state(B+('1_closed' if not a else '2_unlock'),contact)
# Whole rotational path bounded by disks. Seated bearing faces may touch.
for x in xs:
 for n,s in [('dog_turn',cyl(x,0,-13.3,2,np.hypot(4,1))),('head_turn',cyl(x,0,-8.1,2,3)),('driver',cyl(x,0,-6.7,35,1.9))]:
  assess('B_rotate',str(x)+n,s,dict(base,**F,**L,block=block))
# Vertical extraction. Use circumscribed sweeps only where the entire translated box fits.
for k,v in dict(L,**pins(90)).items():
 assess('B_lift',k,sweepbox(v,34),dict(base,**F,block=block))
assess('B_extract','18x10x11.8',sweepbox(block,34),dict(base,**F))
assess('B_extract','tweezers',box(-252,-244,-5.8,5.8,-17,35),dict(base,**F))
assess('B_forbidden','original22',sweepbox(space,34),dict(base,**F))
state(B+'3_lift',dict(base,**F,block=block,**{k:dz(v,34) for k,v in dict(L,**pins(90)).items()}))
state(B+'4_swap',dict(base,**F,block=dz(block,34)))
# nominal side / lid contact squeeze path; inserting is time reversal
df=pd.DataFrame(checks,columns='stage moving fixed gap_mm intersection_mm3'.split())
df.to_csv(out/'paths.csv',index=False)
bad=df[df.intersection_mm3>1e-5];print(bad.to_string(index=False))
assert set(bad.stage)=={'A_closed_forbidden','B_forbidden'}
# A vs B in g and kg.m2. Calculate from A without its ballast and BlockBond.
def pa(p):return np.eye(3)*p.dot(p)-np.outer(p,p)
ledger=pd.read_csv(D/'mass/mass_ledger.csv')
orig=ledger.query('model=="A_CAD" and target_mm==46.25 and tail_extra_g==0')
def item(k,m,p,j):return [k,m,np.array(p),np.array(j)]
# Pin head and stem represent one machined dowel per end.
def packrow(k,s,rho):
 v,p,J=props(s);return item(k,rho*v*1e-6,p,J)
items=[item(u.part,u.mass_g,[u.x_mm,u.y_mm,u.z_mm],[[getattr(u,'specific_I'+i+j+'_mm2') for j in 'xyz'] for i in 'xyz']) for u in orig.itertuples() if u.part not in ('ballast','BlockBond','DeckSeal')]
extra=[]
for k,s in dict(F,**L,**pins(0)).items():
 # 536 kg/m3 is a sensitivity assumption for dowels, not an identified grade.
 density=536 if k.startswith(('keeper','dog','head','stem','collar')) else 134
 extra.append(packrow(k,s,density))
for k,mg,x,z in [('keepers_glue',.020,-247,-10),('guide_glue',.020,-248,-24),('lid_glue',.020,-247,-7),('pin_glue',.010,-247,-9.7)]:extra.append(item(k,mg,[x,0,z],np.zeros((3,3))))
pd.DataFrame([[k,w,*p,*j.flat] for k,w,p,j in extra],columns='part g x y z jxx jxy jxz jyx jyy jyz jzx jzy jzz'.split()).to_csv(out/'B_increment.csv',index=False)
parts=items+extra;M=sum(u[1] for u in parts);Q=sum(w*p for k,w,p,j in parts)
_,q,J=props(block);results=[]
for target in (45.75,46.25,46.5):
 mb=(Q[0]-M*target)/(target-q[0]); mass=M+mb;c=(Q+mb*q)/mass
 I=sum(w*(j+pa(p-c)) for k,w,p,j in parts+[item('block',mb,q,J)])*1e-9
 results.append([target,M,M-40.201686,mb,mass,mb/2.124,*c,*I.flat])
 assert abs(c[0]-target)<1e-8
print(results[1])
pd.DataFrame(results,columns='target M delta_M mb mass density_min x y z Ixx Ixy Ixz Iyx Iyy Iyz Izx Izy Izz'.split()).to_csv(out/'B_trim.csv',index=False)

