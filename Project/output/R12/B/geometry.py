from pathlib import Path
from math import *
from shutil import copyfile
import sys
here=Path(__file__).resolve().parent
base=here.parents[1]/'R11/aero'
dest=Path.cwd()
copyfile(base/'tail.dat',dest/'tail.dat')
if len(sys.argv)==1:copyfile(base/'main.dat',dest/'main.dat')
else: copyfile(sys.argv[1],dest/'main.dat')
s=(base/'r11.vspscript').read_text()
b=.345/cos(radians(4))
dx=(.009-b*sin(radians(4))*sin(radians(3)))/cos(radians(3))
s=s.replace('1.614984126314488',str(degrees(atan(dx/b)))).replace('16.69924423399362',str(degrees(atan(.0225/.075)))).replace('6.940983428742579',str(degrees(atan(.012/.105))))
s=s.replace('0.112,0.068','0.096,0.060').replace('0.115,0.054,0.032','0.105,0.048,0.030').replace('0.080,0.060,0.032','0.075,0.055,0.030')
s=s.replace('0.0621','0.05382').replace('acref(1,0.09)','acref(1,0.078)').replace('22500','19500')
(dest/'design.vspscript').write_text(s)

