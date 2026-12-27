from pathlib import Path
import os,subprocess,csv,shutil
from concurrent.futures import ThreadPoolExecutor
import numpy as np
root=Path(__file__).resolve().parent
os.chdir(root)
exe=root.parents[3]/'XFOIL6.99/xfoil.exe'
src=root/'../../R12/B/main.dat'
def make():
 a=np.loadtxt(src,skiprows=1)
 x,y=a.T
 for m in (1,1.5,2,2.5):
  for s in (0,.6):
   tag='F' if s else 'M'
   name=f'{tag}{int(m*10)}'
   yc=m*.01*4*x*(1-x)*(1+s*(1-2*x))
   np.savetxt(name+'.dat', np.c_[x,y+yc],fmt='%.9f',header='R13-'+name,comments='')
def run(k):
 name,re,n,mode=k
 d=Path(f'{name}_{re}_{n}_{mode}')
 d.mkdir(exist_ok=True)
 shutil.copyfile(src if name=='AG03' else name+'.dat',d/'foil.dat')
 cmd='PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC '+str(re)+'\nVPAR\nN '+str(n)+'\n\nITER 150\nPACC\npolar.txt\n\n'+('ASEQ 0 9 .5' if mode=='alpha' else 'CSEQ .5 1.0 .05')+'\nPACC\n\nQUIT\n'
 (d/'run.in').write_text(cmd)
 if (d/'polar.txt').exists():return
 with open(d/'xf.log','w') as logfile:
  try:
   subprocess.run([str(exe)],cwd=d,input=cmd,stdout=logfile,stderr=subprocess.STDOUT,text=True,timeout=28,creationflags=0x08000000)
  except subprocess.TimeoutExpired:print('timeout',d,flush=True)
 print(d,'n',len((d/'polar.txt').read_text().splitlines())-12 if (d/'polar.txt').exists() else 'failed',flush=True)
if __name__=='__main__':
 make()
 names=[t+str(m) for m in [10,15,20,25] for t in ['F','M']]
 tasks=[(name,re,n,'alpha') for re,n in [(19500,9),(15000,9),(19500,5),(15000,5)] for name in names]
 with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))
