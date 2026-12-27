"""Optional removable-at-build-time central plywood laminations for the S assembly."""
from hull import *
P.clear();rows.clear()
def loadcsv(n):return list(csv.reader(open(n)))
def savecsv(n,r):
 with open(n,'w',newline='') as file:csv.writer(file).writerows(r)
parts=loadcsv('native/list.csv');dens=loadcsv('native/density.csv')
for x,l,name in [(-29.5,55,'F'),(30,55,'A')]:
 for j in range(6):
  k='Core'+name+str(j+1);z=-25.5+2*j
  add(k,box(x,-6.8,z,l,13.6,2),'Birch')
  _,mat,m,_,_,_,v=rows[-1]
  parts.append([k,mat,m,v,'parts/'+k+'.step',1,x,-6.8,z,x+l,6.8,z+2])
  dens.append([k,mat,m,536])
savecsv('native/S_list.csv',parts);savecsv('native/S_density.csv',dens)
savecsv('dry_S.csv',loadcsv('dry.csv')+rows+[['LaminateGlue','Allowance',.36,27.75,0,-19.5,0]])
for f in ['R14','Finish']:
 text=Path('native/'+f+'.cs').read_text().replace('T15_R14.SLDASM','T15_R14S.SLDASM').replace('native/list.csv','native/S_list.csv').replace('native/density.csv','native/S_density.csv').replace('build.log','S_build.log').replace('finish.log','S_finish.log').replace('assembly.bmp','S_assembly.bmp').replace('full(name+".bmp")','full("S_"+name+".bmp")')
 Path('native/'+f+'S.cs').write_text(text)
Path('fitS.py').write_text(Path('fitcheck.py').read_text().replace("name=='overlaps'","name.endswith('overlaps')").replace('native/list.csv','native/S_list.csv').replace("('overlaps',out)","('S_overlaps',out)").replace("('joints',ct)","('S_joints',ct)"))
export('T15_R14S_structure.step',[read(r[4])for r in parts if r[1]!='Film'])
print('Total ply mass',sum(x[2] for x in rows))
