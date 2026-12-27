import os,shutil,math,subprocess,csv,numpy as np
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
base=Path(__file__).resolve().parent
os.chdir(base)
exe=(base/'../../../../XFOIL6.99/xfoil.exe').resolve()
shutil.copyfile('../../R11/aero/main.dat','AG03.dat')
shutil.copyfile('../../../Airfoil/Arc4_110mm_XF.dat','Arc4.dat')
def foil(name,f=.04,p=.4,t=2/90):
 x=(1-np.cos(np.linspace(0,np.pi,106)))/2
 z=np.where(x<p,f/p**2*x*(2*p-x), f/(1-p)**2*(1-2*p+2*p*x-x*x))
 slope=np.where(x<p,2*f/p**2*(p-x),2*f/(1-p)**2*(p-x))
 th=.5*t*np.where(x<.035,np.sqrt(np.maximum(0,1-(1-x/.035)**2)),np.where(x<.78,1,1-.75*(np.maximum(0,x-.78)/.22)**1.4))
 a=np.arctan(slope)
 top=np.c_[x-th*np.sin(a),z+th*np.cos(a)]
 bot=np.c_[x+th*np.sin(a),z-th*np.cos(a)]
 np.savetxt(name+'.dat',np.r_[top[::-1],bot[1:]],header=name,comments='',fmt='%.9f')
foil('P40')
foil('P50',.05)
foil('P55',.055,.45)
foil('P35',.035)
def run(k):
 name,re,n,mode=k
 d=Path(f'{name}_{re}_{n}_{mode}')
 d.mkdir(exist_ok=True)
 shutil.copyfile(name+'.dat',d/'foil.dat')
 cmd='PLOP\nG\n\nLOAD foil.dat\nPANE\nOPER\nVISC '+str(re)+'\nVPAR\nN '+str(n)+'\n\nITER 150\nPACC\npolar.txt\n\n'+('ASEQ 0 9 .5' if mode=='alpha' else 'CSEQ .5 .9 .05')+'\nPACC\n\nQUIT\n'
 (d/'run.in').write_text(cmd)
 if (d/'polar.txt').exists():return
 with open(d/'xf.log','w') as logfile:
  try:
   subprocess.run([str(exe)],cwd=d,input=cmd,stdout=logfile,stderr=subprocess.STDOUT,text=True,timeout=28,creationflags=0x08000000)
  except subprocess.TimeoutExpired:print('timeout',d,flush=True)
 print(d,'n',len((d/'polar.txt').read_text().splitlines())-12 if (d/'polar.txt').exists() else 'failed',flush=True)
if __name__=='__main__':
 tasks=[(name,re,9,m) for m in ['lift','alpha'] for re in [22500,15000] for name in ['AG03','Arc4','P40','P50','P55','P35']]
 with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))

