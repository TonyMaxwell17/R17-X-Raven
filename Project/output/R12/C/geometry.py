from pathlib import Path
import numpy as np, math, shutil
base=Path('../../R11/aero')
shutil.copyfile(base/'tail.dat','tail.dat')
for chord,name in [(112,'root'),(68,'tip')]:
    f=.04;r=1/chord;R=(1-r)**2/(8*f)+f/2
    a0=math.asin((1-r)/2/R)
    a=np.linspace(-a0,a0,91)
    dirs=np.c_[np.sin(a),np.cos(a)]
    top=dirs*(R+r)+[(1+r)/2,f-R]
    bot=dirs*(R-r)+[(1+r)/2,f-R]
    an=np.linspace(-a0,-a0-math.pi,23)
    le=np.c_[np.sin(an),np.cos(an)]*r+[r,0]
    np.savetxt(name+'.dat',np.r_[top[::-1],le[1:-1],bot],header=name,comments='',fmt='%.9f')
s=(base/'r11.vspscript').read_text().replace('ReadFileAirfoil(GetXSec(surf,j),f);','ReadFileAirfoil(GetXSec(surf,j),n=="Main"?(j==0?"root.dat":"tip.dat"):f);')
s=s.replace('aAlphaStart(1,2)','aAlphaStart(1,0)').replace('aAlphaEnd(1,6.5)','aAlphaEnd(1,4.5)')
Path('design.vspscript').write_text(s)

