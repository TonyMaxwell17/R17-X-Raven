import concurrent.futures as cf,subprocess,shutil,csv
from pathlib import Path
root=Path.cwd()
exe=root.parents[2]/'XFOIL6.99/xfoil.exe'
shutil.copy('../../Airfoil/AG03.dat','ag03.dat')
def solve(key):
 f,re,n=key
 d=Path('xf')/f/str(re)/str(n)
 d.mkdir(parents=True,exist_ok=True)
 if (d/'done').exists():return
 cmd='NACA '+f[4:]
 if not f.startswith('naca'):
  lines=Path(f+'.dat').read_text().splitlines()
  if len(lines[1].split())==2 and float(lines[1].split()[0])>2:
   k=int(float(lines[1].split()[0]));pts=[l for l in lines[2:] if l.strip()]
   lines=[lines[0]]+pts[:k][::-1]+pts[k+1:]
  (d/'foil.dat').write_text('\n'.join(lines)+'\n');cmd='LOAD foil.dat'
 inp=f"""PLOP
G

{cmd}
PANE
OPER
VISC {re}
VPAR
N {n}

ITER 220
PACC
polar.txt

ASEQ 0 14 0.5
INIT
ASEQ -0.5 -4 -0.5
PACC

QUIT
"""
 (d/'run.in').write_text(inp)
 with open(d/'log.txt','wb') as out:
  r=subprocess.run([exe],cwd=d,input=inp.encode(),stdout=out,stderr=out,timeout=150)
 if (d/'polar.txt').exists():(d/'done').write_text(str(r.returncode))
names=['naca5405','naca6405']+[f for f in ['ag03','e61','goe417a','s4083'] if Path(f+'.dat').exists()]
keys=[(f,r,n) for f in names for r in (14000,18000,23000) for n in (9,5)]
with cf.ThreadPoolExecutor(6) as pool:list(pool.map(solve,keys))
print(names)
