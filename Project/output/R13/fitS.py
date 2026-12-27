from hull import *
import itertools
rs=list(csv.reader(open('native/S_list.csv')))
pp={r[0]:read(r[4]) for r in rs if r[1]!='Film'}
bs={r[0]:np.array(r[6:],float) for r in rs}
out=[];ct=[]
for a,b in itertools.combinations(pp,2):
 l,r=bs[a],bs[b]
 gap=np.minimum(l[3:],r[3:])-np.maximum(l[:3],r[:3])
 if gap.min() < -1e-4:continue
 if gap.min()>1e-5:
  op=BRepAlgoAPI_Common(pp[a],pp[b])
  assert op.IsDone()
  v=sum(props(j)[0] for j in solids(op.Shape()))
  out.append([a,b,v])
  if v>.001:print(a,b,v)
 if any(n in a+' '+b for n in ('Seat','Keel','Shoe','Joiner','Fin','Stop','Cap','Hatch','Cassette')):
  g=BRepExtrema_DistShapeShape(pp[a],pp[b]).Value()
  if g<1e-5:ct.append([a,b,g])
for name,rs in [('S_overlaps',out),('S_joints',ct)]:
 with open(name+'.csv','w',newline='') as f:csv.writer(f).writerows([['a','b','mm3' if name.endswith('overlaps') else 'gap_mm'],*rs])
print('checked',len(out),len(ct))
