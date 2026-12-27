import numpy as np,subprocess,shutil,re,hashlib
from pathlib import Path
bin=Path('../../../../OpenVSP-3.57.1-win64').resolve()
g=Path('negative')
def case(folder,inc,aa,beta):
 d=Path(folder);d.mkdir(exist_ok=True)
 for f in ['main.dat','tail.dat','model.csf','model.cuts']:shutil.copyfile(g/f,d/f)
 tail=np.loadtxt(g/'tail.dat',skiprows=1);tail[:,1]*=3.8/(104*max(tail[:,1]))
 np.savetxt(d/'HT.dat',tail,header='F4 symmetric scaled 3.80mm at c52',comments='',fmt='%.10f')
 s=(g/'model.vspscript').read_text().replace('"Htail","tail.dat"','"Htail","HT.dat"').replace('0.29575,0.6,false',f'0.29575,{inc},false')
 (d/'model.vspscript').write_text(s)
 def run(cmd,log):
  with (d/log).open('wb') as f:subprocess.run([bin/cmd[0],*cmd[1:]],cwd=d,stdout=f,stderr=subprocess.STDOUT,check=True,timeout=250)
 if not (d/'model.polar').exists():
  run(['vspscript.exe','-script','model.vspscript'],'geo.log')
  for ext in ['vkey','vspgeom']:
   if not (d/('model.'+ext)).exists():shutil.copyfile(d/('Unnamed.'+ext),d/('model.'+ext))
  cfg=re.sub('(?m)^AoA = .*','AoA = '+aa,(g/'model.vspaero').read_text()).replace('Beta = 0','Beta = '+str(beta))
  (d/'model.vspaero').write_text(cfg)
  run(['vspaero.exe','-omp','3','model'],'run.log')
 assert 'Total setup and solve time' in (d/'run.log').read_text()
 p=np.loadtxt(d/'model.polar',skiprows=3,ndmin=2)
 h=np.array([[float(l.split()[i]) for i in (6,9,22)] for l in (d/'model.history').read_text().splitlines() if l.split()[:1] in (['14'],['15'])])
 assert np.allclose(p[:,[6,9,22]],h[1::2])
 print(folder,(d/'geo.log').read_text()[-170:],abs(h[1::2]-h[::2]).max(axis=0),flush=True)
case('polar4',.55,'-18, -15.4, -12, -8, -4, 0, 2, 4, 6, 8, 10, 12',0)
case('slope4',.85,'-12, -8, 0, 4, 8, 12',0)
case('side4',.55,'2',4)
