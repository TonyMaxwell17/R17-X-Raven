from pathlib import Path
import subprocess,concurrent.futures as cf,shutil,csv
exe=Path.cwd().parents[2]/'XFOIL6.99/xfoil.exe'
def calc(key):
 re,i=key;d=Path('recover')/str(re)/str(i);d.mkdir(parents=True,exist_ok=True);shutil.copy('e61.dat',d/'foil.dat')
 inp=f'PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC {re}\nVPAR\nN 9\n\nITER 400\nPACC\npoint.txt\n\nALFA {i*.5}\nPACC\n\nQUIT\n'
 subprocess.run([exe],input=inp.encode(),cwd=d,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=25)
 a=(d/'point.txt').read_text().splitlines()[12:]
 if a:return [re]+a[0].split()[:7]
with cf.ThreadPoolExecutor(6) as pool:
 rows=[r for r in pool.map(calc,[(r,i) for r in [18000,23000] for i in range(3,29)]) if r]
with open('E61_repeat.csv','w',newline='') as f:csv.writer(f).writerows(rows)
print(len(rows),[(r,max([float(a[2]) for a in rows if a[0]==r],default=None)) for r in [18000,23000]])
