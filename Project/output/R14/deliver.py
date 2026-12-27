from pathlib import Path
import zipfile,csv,os
root=Path(__file__).resolve().parent
os.chdir(root)
def ready(v):
 return all((v/'SW'/(f+'finish.log')).exists() and ('matched '+str(n)) in (v/'SW'/(f+'finish.log')).read_text(errors='ignore') for f,n in [('',78),('S_',90)])
def include(path):
 if path.name.startswith('~') or not path.is_file():return
 out.add(path.resolve())
out=set()
for k in ('R13','R14'):
 p=root.parent/k
 for pattern in ['*.png','*.csv','*.md','*.step','*.json','wing/*.dat','wing/*.csv','wing/*.log','flight/*.csv','aero/*.dat','aero/*.polar','aero/*.vsp3','aero/*.vspscript','aero/*.vspaero','aero/*.history','aero/*.lod','native/*.csv','native/R1*.cs','native/Finish*.cs','*.py','wing/*.py','flight/*.py','aero/speed.py','slow/*/polar.txt','slow/*/run.in','slow/summary.csv']:
  for f in p.glob(pattern):
   if f.name!='deliver.py' and ('aero' not in f.parts or f.suffix!='.dat' or f.stem in ('main','tail')):include(f)
 if ready(p):
  for f in (p/'SW').iterdir():
   if f.suffix.lower() in ['.sldasm','.sldprt','.sldmat','.log'] and f.name!='batch.log':include(f)
  for i in ('','S_'):
   for r in csv.reader((p/'native'/(i+'list.csv')).open()): assert (p/'SW'/(k+'_'+r[0]+'.SLDPRT')).resolve() in out
for f in (root.parent/'R12/B').glob('*.polar'):include(f)
for f in ['R10/wing/tail.dat','R11/flight/screen.py','R11/flight/r11.py','../AG03_V3/07_Source_Code/geometry.py']:include(root.parent/f)
final=ready(root)
target=Path('Group4_R13_R14_SolidWorks.zip' if final else 'Group4_R13_SW_R14_STEP.zip')
with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in sorted(out):
  if not final and p==root/'README.md':
   txt=p.read_text(encoding='utf-8')
   txt=txt.replace('[标准版总装](SW/T15_R14.SLDASM) · [重载版总装](SW/T15_R14S.SLDASM)','[标准版 STEP](T15_R14_structure.step) · [重载版 STEP](T15_R14S_structure.step)')
   z.writestr('output/R14/README.md','本预览包包含 R13 / R13S 的原生总装、R14 / R14S 的 STEP。完整原生总装以最终包为准。\n\n'+txt)
  else:z.write(p,p.relative_to(root.parents[1]))
with zipfile.ZipFile(target,'r') as z:
 assert z.testzip()==None
 print(target,len(z.namelist()),target.stat().st_size,[i for i in z.namelist() if i.lower().endswith('.sldasm')])

