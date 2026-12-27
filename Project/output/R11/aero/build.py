from math import *
from pathlib import Path
s=Path('../../R10/wing/wing.vspscript').read_text()
b=.345/cos(radians(4)); dx=(.011-b*sin(radians(4))*sin(radians(3)))/cos(radians(3))
s=s.replace('SetParmVal(w,"Sweep","XSec_1",0);','').replace('SetParmVal(w,"Sweep_Location","XSec_1",0);',f'''SetParmVal(w,"Sweep_Location","XSec_1",0);
SetParmVal(w,"Sweep","XSec_1",n=="Main"?{degrees(atan(dx/b))}:(fin?{degrees(atan(.024/.080))}:{degrees(atan(.014/.115))}));
SetParmVal(w,"Dihedral","XSec_1",n=="Main"?4:0);''')
s=s.replace('0.00001047','0').replace('0.0025','0.002').replace('0.345,0.090,0.090,0,2',f'{b},0.112,0.068,0,3').replace('0.14,0.055,0.055,0.340299817,-1.4','0.115,0.054,0.032,0.365,0').replace('0.0975,0.054875,0.05,0.3403','0.080,0.060,0.032,0.365').replace('aAlphaEnd(1,5)','aAlphaEnd(1,6.5)').replace('aAlphaNpts(1,3)','aAlphaNpts(1,4)')
Path('r11.vspscript').write_text(s)
