exec(open('model.py').read().split("P={k:")[0])
for k in ['SideR','Floor','Deck']:
 s=read('AG03_V3_'+k)
 for z in [-21,-20.5,-20]:
  a=BRepPrimAPI_MakeBox(gp_Pnt(-92,-7,z),26,30,11).Shape()
  print(k,z,BRepExtrema_DistShapeShape(a,s).Value(),vol(BRepAlgoAPI_Common(a,s).Shape()))
