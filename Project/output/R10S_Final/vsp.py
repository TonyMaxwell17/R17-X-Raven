from pathlib import Path
import numpy as np,subprocess,shutil,concurrent.futures as cf
root=Path.cwd()
x=(1-np.cos(np.linspace(0,np.pi,101)))/2
m=.06;p=.4
b=np.where(x<p,p*p,(1-p)**2)
yc=m*np.where(x<p,2*p*x-x*x,1-2*p+2*p*x-x*x)/b
theta=np.arctan(2*m*(p-x)/b)
yt=.25*(.2969*np.sqrt(x)-.126*x-.3516*x*x+.2843*x**3-.1015*x**4)
top=np.c_[x-yt*np.sin(theta),yc+yt*np.cos(theta)]
bot=np.c_[x+yt*np.sin(theta),yc-yt*np.cos(theta)]
np.savetxt('6405.dat',np.vstack([top[::-1],bot[1:]]),header='NACA 6405',comments='')
def job(inc):
 d=Path('aero')/str(inc);d.mkdir(parents=True,exist_ok=True)
 shutil.copy('6405.dat',d/'main.dat');shutil.copy('../R4/aero/tail.dat',d)
 s=Path('../R4/aero/alt.vspscript').read_text().replace('0.110,0.110,0,2','0.100,0.100,0,0').replace('0.14,0.055,0.055,0.340299817,-1.4','0.10,0.040,0.040,0.315,'+str(inc)).replace('0.3403,0,true','0.315,0,true')
 for a,b in [('0.0748','0.068'),('acref(1,0.11)','acref(1,0.10)'),('3.75','3.0'),('27500','19890'),('AlphaStart(1,2)','AlphaStart(1,-4)'),('AlphaEnd(1,5)','AlphaEnd(1,12)'),('AlphaNpts(1,3)','AlphaNpts(1,17)')]:s=s.replace(a,b)
 (d/'case.vspscript').write_text(s)
 with open(d/'run.log','wb') as out:subprocess.run([root.parents[2]/'OpenVSP-3.57.1-win64/vspscript.exe','-script','case.vspscript'],cwd=d,stdout=out,stderr=out,timeout=260)
 print(inc,list(d.glob('*.polar')))
with cf.ThreadPoolExecutor(3) as pool:list(pool.map(job,[-8,-6,-4,-2,0]))
