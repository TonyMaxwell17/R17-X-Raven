from pathlib import Path
f=Path('model.py')
s=f.read_text().replace('-7.12','-7.2088')
s=s.replace('for a,b in [(','''P['Cassette']=cut(block(-92,-7,-20.5,26,14,11),block(-91,-6,-19.5,24,12,9))
sweep=block(-92,-7,-20.5,26,30,11)
for k in ['Deck','Floor','SideL','SideR','Former01','Former02']:
 print('side path',k,BRepExtrema_DistShapeShape(sweep,P[k]).Value())
for a,b in [(''').replace("['Saddle','Lid','Deck']","['Saddle','Lid','Deck','Cassette']").replace(",'Lid','Deck']:write",",'Lid','Deck','Cassette']:write")
f.write_text(s)
f=Path('mass.py')
s=f.read_text(encoding='utf8').replace('f=rows[-4]',"f=next(r for r in rows if r[1]=='EasyCoat')").replace('(-121,-120,-119)','(-80,-79,-78)')
f.write_text(s,encoding='utf8')
