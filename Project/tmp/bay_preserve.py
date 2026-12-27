from pathlib import Path
import os,csv,hashlib,zipfile,json
P=Path.cwd().parents[1]; D=Path.cwd();bin=Path(os.environ['BAY_BIN']); R=Path(os.environ['BAY_SOURCE']); out=D/'inputs';out.mkdir(exist_ok=True)
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def read(f):return list(csv.DictReader(f.open(encoding='utf-8-sig')))
items=read(D/'cad/original_sha256.csv')
C=R/'03_CAD_R17_R4_1'
files={Path(r['Path']).relative_to(Path(items[0]['Path']).parent):r['Hash'].lower() for r in items}
now={k:sha(C/k) for k in files}
assert [k.as_posix() for k,v in files.items() if now[k]!=v]==['SW/R17_FINAL.SLDASM'] and len(files)==108
with (D/'cad/source_delta.csv').open('w',newline='') as f:
 w=csv.writer(f);w.writerow(['path','original_sha256','post_pack_source_sha256','same_bytes','delivery_sha256'])
 for k,v in files.items():
  t=D/'cad/A'/k
  w.writerow([k.as_posix(),v,now[k],v==now[k],sha(t) if t.exists() else ''])
z=D/'cad/R41_source_after_pack.zip'
if not z.exists():
 with zipfile.ZipFile(z,'x',zipfile.ZIP_DEFLATED) as a:
  for k in files:a.write(C/k,'03_CAD_R17_R4_1/'+k.as_posix())
with zipfile.ZipFile(z) as a:assert all(hashlib.sha256(a.read('03_CAD_R17_R4_1/'+k.as_posix())).hexdigest()==v for k,v in now.items())
print('108 saved. zip',z.stat().st_size)
dirs={}
for f in bin.glob('$I*'):
 if f.is_file() and f.stat().st_size<4096:
  p=Path(f.read_bytes()[28:].decode('utf-16-le',errors='ignore').rstrip(chr(0)))
  if p.parent==P/'output' and p.name.startswith('R17_'):dirs[p.name]=bin/('$R'+f.name[2:])
d={}
for f in [*D.glob('flight/*/*sha256.csv'),D/'mass/source_hashes.csv']:
 for r in read(f):
  q=Path(r['path'])
  if not q.is_absolute():q=P/'output'/q
  if not q.is_relative_to(P) or q.is_relative_to(D) or q.suffix=='.pyc':continue
  if 'R16F5_FINAL' in str(q) and not (q.name in ['samples.csv','mass5.json','BOM.csv'] or 'polar4' in str(q)):continue
  d[q.relative_to(P)]=r['sha256']
for r in json.loads(next(D.glob('flight/run*/verification.json')).read_text())['bytecode_matches_source']:d[Path(r['path']).relative_to(P)]=r['sha256']
for k,v in files.items():
 if k.suffix.lower() in ['.csv','.json','.step','.log'] and ('parts_step' in k.parts or k.stem in ('R17_FINAL','R17_Body','sw_build','sw_pts_raw','sw_parts_audit','manifest')):d[Path('output/R17_Raven_Reconcile_20261226_221500/03_CAD_R17_R4_1')/k]=v
for k,v in d.items():
 s=P/k
 if not s.exists():s=dirs[k.parts[1]].joinpath(*k.parts[2:])
 assert sha(s)==v,(s,k)
 t=out/k
 if t.name=='step5_incremental_cad_r4_1.py':t=t.with_suffix('.py.txt')
 t.parent.mkdir(exist_ok=True,parents=True)
 if not t.exists():t.write_bytes(s.read_bytes())
 assert sha(t)==v
print('input files',len(d))
