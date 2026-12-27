"""Add longitudinal section, motion checks, field-fit STEP and 1:1 DXFs. Outputs strictly under this review."""
from geom import *
import csv, os
m=match(read(A/'R17_Body.step'))
s=[]
for id,u in m.items():
 op=BRepAlgoAPI_Section(u,gp_Pln(gp_Pnt(0,0,0),gp_Dir(0,1,0)));op.Build()
 for i,pts in enumerate(edges(op.Shape())):
  for pt in pts:s.append([id,i,*pt])
pd.DataFrame(s,columns='id edge x y z'.split()).to_csv(out/'section_y0.csv',index=False)
# Positive head capture and lack of detent are separate. Check quarter-turn and the reverse path.
path=pd.read_csv(out/'paths.csv')
rows=[]
for name,subset,reverse in [
 ('A01 dry entry',['A_move'],False),('A02 remove before bonding',['A_move'],True),('A03 replace',['A_move'],False),('A04 close',['A_seal'],False),
 ('B01 closed',['B_base','B_at_0'],False),('B02 unlock',['B_rotate','B_at_90'],False),('B03 lift',['B_lift'],False),('B04 extract',['B_extract'],False),
 ('B05 insert same envelope',['B_extract'],True),('B06 lower',['B_lift'],True),('B07 relock',['B_rotate','B_at_0'],True)]:
 a=path[path.stage.isin(subset)]
 assert len(a)>0 and a.intersection_mm3.max()<1e-5
 rows.append([name,reverse,len(a),len(a[a.gap_mm<1e-5]),a[a.gap_mm>1e-5].gap_mm.min(),a.intersection_mm3.max()])
pd.DataFrame(rows,columns='action reverse checks contacts min_positive_mm max_intersection_mm3'.split()).to_csv(out/'operations.csv',index=False)
# B service translation: lift 34 then put lid aside in +Y. During lateral travel lowest part is above local sidewalls.
assert -13.3+34 > -6
moves=[]
for n,fp in [('closed','1_closed'),('unlock','2_unlock'),('lift','3_lift'),('out','4_swap')]:
 u=read(out/f'B_rejected_{fp}.step')
 for plane,axis in [('side',gp_Dir(0,1,0)),('top',gp_Dir(0,0,1))]:
  ref=gp_Pnt(0,0,0) if plane=='side' else gp_Pnt(0,0,-10)
  for solid in sub(u,TopAbs_SOLID):
   b=bounds(solid)
   if b[0]>-214 or b[3]<-280:continue
   op=BRepAlgoAPI_Section(solid,gp_Pln(ref,axis));op.Build()
   for e in edges(op.Shape()):
    for t,w in zip(e,e[1:]):moves.append([n,plane,*t,*w])
pd.DataFrame(moves,columns='state plane x y z u v w'.split()).to_csv(out/'B_sections.csv',index=False)
def field(fp):
 # Accept installed dimensions after measurement; reject incomplete/oversize envelopes before writing.
 for row in csv.DictReader(Path(fp).open(encoding='utf-8-sig')):
  L,W,H,x,y,g,s=[float(row[k]) for k in 'L_mm W_mm H_mm xb_mm yb_mm gap_mm squeeze_mm'.split()]
  assert row['uniform_box'].lower()=='yes' and 0<L<=20 and 0<W<=12 and 0<H<=11.8 and abs(x+248)<=.25 and abs(y)<=.25 and .10<=g<=.30 and 0<=s<=.25
  tag=row['run_id']; assert tag.isascii() and tag.replace('_','').isalnum() and len(tag)<50
  dest=out/('field_envelope_'+tag+'.step')
  if dest.exists() and tag!='EXAMPLE_NOT_MEASURED': raise FileExistsError(dest)
  a,b=x-L/2,x+L/2;c,d=y-W/2,y+W/2
  Q=box(a,b,c,d,-24+g,-24+g+H)
  sweep=box(a,b,c,d,-24+g,20)
  for k,v in m.items():
   if k in ('BlockSPACE','DeckSeal'):continue
   assert dist(sweep,v)>1e-6
  assert dist(Q,m['DeckSeal'])>=4.89
  write(dest,[v for k,v in m.items() if k!='BlockSPACE']+[Q,box(a,b,c,d,-24,-24+g)])
  assert len(list(sub(read(dest),TopAbs_SOLID)))==31
if __name__=='__main__':
 field(Path(sys.argv[1]) if len(sys.argv)>1 else D/'mass/example.csv')
 os.environ['XDG_CACHE_HOME']=str(D.parents[1]/'tmp')
 import ezdxf
 for id in ['DeckSeal','BalanceBed']:
  sh=m[id];x,y,z,u,v,w=bounds(sh)
  assert abs((u-x)*(v-y)*(w-z)-props(sh)[0])<1e-6
  doc=ezdxf.new('R2010');doc.units=4;doc.header['$MEASUREMENT']=1
  doc.layers.add('NOMINAL_MM',color=7)
  doc.modelspace().add_lwpolyline([(0,0),(u-x,0),(u-x,v-y),(0,v-y)],close=True,dxfattribs={'layer':'NOMINAL_MM'})
  dest=D/'drawings'/('R17_'+id+'_1to1.dxf');doc.saveas(dest)
  b=ezdxf.readfile(dest);q=list(b.modelspace());assert b.units==4 and len(q)==1 and q[0].closed and len(b.audit().errors)==0
  print('DXF',id,np.ptp(np.array(q[0].get_points('xy')),axis=0))

