"""Re-run using the archived inputs. Keeps all original runs and logs. Python 3.13.9."""
from pathlib import Path
import subprocess,sys,tempfile,os,shutil,hashlib,csv
import numpy as np
d=Path(__file__).resolve().parent
root=d.parent
base=root/'inputs'
def check(p):return hashlib.sha256(p.read_bytes()).hexdigest()
for r in csv.DictReader((root/'input_fingerprints.csv').open(encoding='utf-8-sig')):
 assert check(base/r['relative'])==r['sha256'],r
temp=Path(tempfile.mkdtemp(prefix='test_',dir=d))
print('New calculation',temp,flush=True)
for n in ['replay_bay.py','analyse.py','fine_check.py','verify.py']:
 s=(d/n).read_text(encoding='utf8')
 s=s.replace('D.parents[2]',"D.parents[1]/'inputs'").replace("D.parent/'mass'","D.parents[1]/'mass'")
 s=s.replace("Path.home()/'Documents'/'Codex'/'2026-12-27'/'ppt-pdr'","P/'reference'")
 s=s.replace("'step5_incremental_cad_r4_1.py'","'step5_incremental_cad_r4_1.py.txt'")
 # A complete F5 archive was checked at baseline. Keep exact input hashes of the packaged subset in portable runs.
 s=s.replace('assert len(F5check)==349 and prior==F5check',"assert len(prior)==349 and F5check and all(prior[k]==v for k,v in F5check.items())")
 if n=='replay_bay.py':
  s=s.replace("OUT=D/('run_'+datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f'))","OUT=D/('run_'+'1')")
 (temp/n).write_text(s,encoding='utf8')
os.environ.update(PYTHONDONTWRITEBYTECODE='1',PYTHONUTF8='1',OPENBLAS_NUM_THREADS='1')
for n in ['replay_bay.py','analyse.py','fine_check.py','verify.py']:
 subprocess.run([sys.executable,'-B','-u',str(temp/n)],check=True,cwd=temp)
for kind in ['run_','fine_']:
 a=next(d.glob(kind+'*'));b=next(temp.glob(kind+'*'))
 for f in sorted(a.glob('*.npz')):
  with np.load(f) as old, np.load(b/f.name) as new:
   for k in old.files:assert np.array_equal(old[k],new[k]),(f,k)
  print('equal',f.name)
print('All batch arrays identical')

