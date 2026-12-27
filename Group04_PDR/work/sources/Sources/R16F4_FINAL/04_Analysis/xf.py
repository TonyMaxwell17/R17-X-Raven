from pathlib import Path
import subprocess,shutil
exe=Path('../../../../XFOIL6.99/xfoil.exe').resolve()
for re,n in [(20000,9),(29000,9),(29000,5),(41105,9),(50000,9),(41105,5)]:
 d=Path(f'xf/{re}_{n}');d.mkdir(parents=True,exist_ok=True)
 if (d/'polar.txt').exists():continue
 if re==29000:
  shutil.copytree(f'../../R10FA_Final/xf/ag03_{re}_{n}',d,dirs_exist_ok=True);continue
 shutil.copy('negative/main.dat',d/'foil.dat')
 t=f'PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC {re}\nVPAR\nN {n}\n\nITER 180\nPACC\npolar.txt\n\nASEQ 0 8 2\nALFA 9\nINIT\nASEQ -2 -6 -2\nPACC\n\nQUIT\n'
 (d/'run.in').write_text(t)
 with (d/'run.log').open('wb') as f:subprocess.run([exe],cwd=d,input=t.encode(),stdout=f,stderr=subprocess.STDOUT,timeout=50)

