from pathlib import Path
import csv,hashlib,zipfile,json
base=Path('..').resolve();out=base.parent/'R16F4_FINAL.zip'
parts=[r[0] for r in csv.reader(open('native/list.csv'))]
assert len(parts)==67 and all((base/'01_CAD'/('F4_'+p+'.SLDPRT')).stat().st_size>1000 for p in parts)
for k in ('F','F4'):
 d=list(csv.DictReader(open(k+'_all.csv')))
 assert len(d)==3000 and len({r['sample'] for r in d})==3000
for k in ('B1','B2','B4','P2','M5'):
 s=(base/'02_Manufacturing'/(k+'.dxf')).read_text()
 assert 'CUT' in s and s.strip().endswith('EOF')
 assert s.count('INNER')==(4 if k in ('B1','M5') else 0)
b=list(csv.DictReader(open(base/'03_Assembly/BOM.csv',encoding='utf-8-sig')))
M=sum(float(r['g']) for r in b);X=sum(float(r['gmmX']) for r in b)/M
assert abs(M-42.41321)<.00001 and abs(X-38)<1e-6
assert abs(sum(float(r['Iyy']) for r in b)-.0008799988774)<1e-11
assert (base/'05_Report/R16F4_FINAL.html').read_text(encoding='utf-8-sig').count('data:image/png')==6
data=[]
for p in sorted(base.rglob('*')):
 if not p.is_file() or p.name.startswith('~') or '__pycache__' in p.parts or p.suffix.lower() in ('.dll','.exe','.pyc','.zip') or p.name in 'adapt.py init_export.py finite.py makecuts.py prep.py rail4.py railsweep.py test4.py finish.py charts.log rail.log draw.png view.png inspect.png SHA256.txt'.split():continue
 data.append(p)
sha=base/'05_Report/SHA256.txt'
sha.write_text(''.join(hashlib.sha256(p.read_bytes()).hexdigest()+'  '+p.relative_to(base).as_posix()+'\n' for p in data))
with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED,compresslevel=5) as z:
 for p in data+[sha]:z.write(p,p.relative_to(base.parent))
with zipfile.ZipFile(out) as z:
 assert z.testzip() is None
 assert sum(p.endswith('.SLDPRT') for p in z.namelist())==67
 print(len(z.namelist()),out,out.stat().st_size,'CRC OK',M,X)

