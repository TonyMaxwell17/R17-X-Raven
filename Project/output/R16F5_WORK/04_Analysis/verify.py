from pathlib import Path
import numpy as np,csv
import pypdfium2 as pdf
from PIL import Image
D=pdf.PdfDocument('../02_Manufacturing/R16F4_1to1.pdf')
pic=Image.new('RGB',(1350,320),'white')
for j,page in enumerate(D):
 img=page.render(scale=.267).to_pil();pic.paste(img,(450*j,0))
pic.save('inspect.png')
u=np.load('F4pts.npz');p=u['p'];names=u['id']
for key in ['ShoeR','PadR','WR_LE']:
 q=p[names==key]
 a=np.deg2rad(2);b=np.deg2rad(3)
 x,y,z=q.T;U=x*np.cos(a)-z*np.sin(a);V=z*np.cos(a)+x*np.sin(a)-abs(y)*np.tan(b)
 print(key,np.ptp(U),np.ptp(V)*np.cos(b))
seen={'Belly'};ls=list(csv.reader(open('joints.csv')))[1:]
for i in range(67):
 for a,b,t in ls:
  if float(t)<.001 and (a in seen or b in seen):seen.update([a,b])
print('connected',len(seen),set(names)-seen)
for f in Path('xf').glob('*/polar.txt'):
 a=np.loadtxt(f,skiprows=12,ndmin=2);print(f,len(a),a[:,1].max(),a[:,0].min(),a[a[:,0]==4,2])
print('intersection max',max(float(r[2]) for r in list(csv.reader(open('overlaps.csv')))[1:]))

