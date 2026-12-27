import os,sys,csv,json,numpy as np
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
root=Path('../../AG03_V3').resolve()
sys.path.insert(0,str(root.parent/'Modeling/.kernel'))
src=(root/'07_Source_Code/contacts.py').read_text()
exec(src[src.index('from OCP.STEP'):src.index('ref=list')])
from OCP.gp import gp_Pnt,gp_Trsf,gp_Vec,gp_Ax1,gp_Dir
from OCP.BRepBuilderAPI import BRepBuilderAPI_Transform
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.BRepCheck import BRepCheck_Analyzer
p=json.load(open('aircraft.yaml',encoding='utf-8-sig'))
rows=json.load(open('parts.json',encoding='utf8'))
P={k:read('AG03_V3_'+k+('_Surface' if k=='EasyCoat' else '')) for _,k,*_ in rows}
def move(s,y=0,angle=0,x=340,z=0):
 t=gp_Trsf()
 if angle:t.SetRotation(gp_Ax1(gp_Pnt(x,0,z),gp_Dir(0,1,0)),np.deg2rad(angle))
 else:t.SetTranslation(gp_Vec(0,y,0))
 return BRepBuilderAPI_Transform(s,t,True).Shape()
def block(x,y,z,l,w,h):return BRepPrimAPI_MakeBox(gp_Pnt(x,y,z),l,w,h).Shape()
def cut(a,b):return BRepAlgoAPI_Cut(a,b).Shape()
def info(s):
 g=GProp_GProps();BRepGProp.VolumeProperties_s(s,g,1e-7)
 return [g.Mass()/1000,*g.CentreOfMass().Coord()]
def bb(s):
 b=Bnd_Box();BRepBndLib.AddOptimal_s(s,b,False,False);return np.array([*b.CornerMin().Coord(),*b.CornerMax().Coord()])
h,v='Horizontal_Stabilizer','Vertical_Stabilizer'
for k in [h,v]:P[k]=move(P[k],angle=p['tail']+2)
for i in range(2):
 k='WingSeat'+str(i);P[k]=move(P[k],(1-2*i)*(7.443394617-p['seat_y']))
 del P['TailSeat'+str(i)]
w=p['saddle_width']
s=cut(cut(block(342,-w/2,-4,51,w,8),P[h]),P['Deck'])
for a in entities(s,TopAbs_SOLID):
 print('piece',info(a),bb(a))
 if BRepExtrema_DistShapeShape(a,P[h]).Value()<1e-5 and BRepExtrema_DistShapeShape(a,P['Deck']).Value()<1e-5:P['Saddle']=a
P['Deck']=cut(P['Deck'],block(-128,-5.4,-12,16,10.8,10))
P['Lid']=move(block(-130,-6,-7.2088,20,12,2),angle=-2.44,x=-130,z=-7.2088)
P['Cassette']=cut(block(-92,-7,-20.5,26,14,11),block(-91,-6,-19.5,24,12,9))
sweep=block(-92,-7,-20.5,26,30,11)
for k in ['Deck','Floor','SideL','SideR','Former01','Former02']:
 print('side path',k,BRepExtrema_DistShapeShape(sweep,P[k]).Value())
for a,b in [('Saddle',h),('Saddle','Deck'),(h,v),('Lid','Deck'),('Lid','SideR'),('WingSeat0','Deck'),('WingSeat0','Rib08_Front'),('WingSeat0','Rib08_Rear'),('WingSeat0','Spar')]:
 A,B=P[a],P[b];print(a,b,BRepExtrema_DistShapeShape(A,B).Value(),vol(BRepAlgoAPI_Common(A,B).Shape()),contacts(A,B))
gauge=block(-126,-5,-17.5,12,10,20)
for k in ['Deck','Tray','SideR','SideL','Former00','Former01','Floor']:print('path',k,BRepExtrema_DistShapeShape(gauge,P[k]).Value())
print('bad',[k for k,s in P.items() if not BRepCheck_Analyzer(s).IsValid()])
for k,s in P.items():
 if k in ['Saddle','Lid','Deck','Cassette']:print(k,info(s),bb(s))
json.dump({k:info(P[k]) for k in ['Saddle','Lid','Deck','Cassette']},open('delta.json','w'))
def write(name,ss):
 writer=STEPControl_Writer()
 for s in ss:writer.Transfer(s,STEPControl_AsIs)
 assert writer.Write(name+'.step')==IFSelect_RetDone
write('R4',P.values())
for k in [h,v,'WingSeat0','WingSeat1','Saddle','Lid','Deck','Cassette']:write(k,[P[k]])
out=Path('.')
s=read('R4')
print('readback',bb(s),len(list(entities(s,TopAbs_SOLID))),BRepCheck_Analyzer(s).IsValid())

