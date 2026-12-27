from wing import *
stations=[1.,8.,64.,120.,176.,232.,288.,346.]
def trim(s,sign,y1,y2,lo,hi):
 def wire(y):
  p=Polygon()
  for x,z in ((lo(y),-10.),(hi(y),-10.),(hi(y),40.),(lo(y),40.)):p.Add(gp_Pnt(x,y*sign,z))
  p.Close();return p.Wire()
 block=loft(wire(y1),wire(y2))
 op=BRepAlgoAPI_Common(s,block)
 assert op.IsDone()
 q=list(items(op.Shape(),TopAbs_SOLID))
 assert len(q)==1
 return q[0]
nose=lambda y:-5.+sweep*y/span
head=lambda y:4.+sweep*y/span
spar1=lambda y:26.0
spar2=lambda y:30.0
aft=lambda y:cr-8+(ct-cr+sweep)*y/span
te=lambda y:cr+5+(ct-cr+sweep)*y/span
rows=[]
for sig,k in [('R',1),('L',-1)]:
 blank=loft(section(0),section(k*span))
 def part(name,y1,y2,lo,hi):
  name='W'+sig+'_'+name
  print('start',name,flush=True)
  body=installed(trim(blank,k,y1,y2,lo,hi))
  copy=save(body,folder/'parts'/(name+'.step'))
  v,x,y,z=props(copy);rows.append([name,v*134e-6,x,y,z,v])
 part('LE',0.,span,nose,head)
 part('Spar',0.,span,spar1,spar2)
 part('TE',0.,span,aft,te)
 for j,t in enumerate(stations):
  part('Rib%02dF'%j,t-1,t+1,head,spar1)
  part('Rib%02dA'%j,t-1,t+1,spar2,aft)
 A,x,y,z=max(props(f,True) for f in items(installed(blank),TopAbs_FACE))
 rows.append(['Film'+sig,A*60e-6*1.04,x,y,z,0])
with (folder/'bom.csv').open('w',newline='') as f:csv.writer(f).writerows([['id','g','x','y','z','volume'],*rows])
m=np.array([r[1:5] for r in rows]);print('TOTAL',m[:,0].sum(),np.average(m[:,1:],axis=0,weights=m[:,0]))

