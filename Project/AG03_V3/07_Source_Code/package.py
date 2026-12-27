from pathlib import Path
import csv,zipfile,os
root=Path(__file__).resolve().parents[1];rep=root/'06_Aerodynamic_Validation';mass=root/'05_Mass_and_CG';sw=root/'01_SOLIDWORKS'
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
rows=read(mass/'Solid_BOM.csv');film=read(mass/'Covering.csv')[0]
for row in rows:
 n=row['Name'];row['Grain']='N/A' if row['Material']=='Depron' else 'Chord' if 'Rib' in n else 'Span' if 'Main_Wing' in row['Group'] else 'Transverse' if 'Former' in n else 'Longitudinal'
film.update(Group='06_Covering',Grain='N/A')
with (mass/'BOM.csv').open('w',newline='',encoding='utf-8-sig') as f:
 w=csv.DictWriter(f,[*rows[0],'Area_mm2','ArealDensity_g_m2']);w.writeheader();w.writerows(rows+[film])
refs=read(rep/'Assembly_References.csv');print(len(rows),len(refs),sum(float(r['Mass_g']) for r in refs if r['Mass_g']),sum(float(r['Mass_g']) for r in rows))
print([r['Name'] for r in refs if r['Suppressed']=='False' and r['Material'] not in ('Balsa','Depron')])
z=root/'09_Pack_and_Go/AG03_V3_Final.zip'
with zipfile.ZipFile(z) as a:
 print('zip',len(a.namelist()),a.testzip());print(a.namelist()[:3]);names={Path(n).name.lower() for n in a.namelist()};missing=[p.name for p in sw.glob('*.SLD*') if not p.name.startswith('~') and p.name.lower() not in names];print('Missing',missing)
tmp=z.with_suffix('.tmp')
with zipfile.ZipFile(z) as src,zipfile.ZipFile(tmp,'w',zipfile.ZIP_DEFLATED) as dest:
 for n in dict.fromkeys(src.namelist()):dest.writestr(n,src.read(n))
os.replace(tmp,z)
with zipfile.ZipFile(z,'a',zipfile.ZIP_DEFLATED) as a:
 for p in [sw/'MMME1050.sldmat',mass/'BOM.csv',mass/'Mass_CG.csv',*[sw/n for n in missing]]:
  if p.name.lower() not in names:a.write(p,p.name);names.add(p.name.lower())
with zipfile.ZipFile(z) as a:assert a.testzip() is None
print('rib',sum(r['Mates']=='1' for r in refs))

