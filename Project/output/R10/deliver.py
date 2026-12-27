from avi import *
from PIL import Image,ImageDraw,ImageFont
import json
params=json.load(open('../R4/aircraft.yaml',encoding='utf-8-sig'))
params.update(side_M3_g=4.6,reference_alpha_deg=4.89133,trial_only=True)
json.dump(params,open('trial.json','w'),indent=2)
with open('trial.csv','w',encoding='utf-8-sig',newline='') as out:
 w=csv.writer(out);w.writerow(['group','id','material','quantity','g','X','Y','Z'])
 for row in B:
  if row[1]=='M3':row[4]=4.6
  w.writerow(row)
im=Image.new('RGB',(1380,660),'white');d=ImageDraw.Draw(im)
def label(x,y,s,size=25,color='#16334a'):d.text((x,y),s,font=ImageFont.truetype('C:/Windows/Fonts/msyh.ttc',size),fill=color)
label(58,22,'AG03    /    侧舱配重对首次触地的影响',36)
label(58,85,'模型最低点离地高度（m）     4 m/s    ·    17.4°    ·    初始重心高 1.05 m',23)
X=lambda x:95+x*105
Y=lambda y:540-y*260
for i in range(4):
 y=Y(i/2);d.line((95,y,X(11.5),y),'#d7e2e8',2);label(35,y-18,str(i/2))
for i in range(12):
 label(X(i)-10,550,str(i))
d.line((X(10),125,X(10),540),'#da7935',3)
for s,col,t in [('6.48916','#7890a2','R4   8.87 m'),('4.6','#007e72','4.60 g   10.82 m')]:
 a=np.loadtxt('path'+s+'.csv',delimiter=',')
 d.line([(X(x),Y(z)) for x,z in a[:,[1,5]]],col,5)
 label(770 if s!='4.6' else 965,170,t,23,col)
label(65,601,'横轴为重心水平位移（m）。首触距离另计接触点相对重心的水平偏移。',22)
im.save('paths.png')
print('SI',run(4.9,side=4.6))
