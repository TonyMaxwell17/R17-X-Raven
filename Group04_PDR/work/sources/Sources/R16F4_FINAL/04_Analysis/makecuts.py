from pathlib import Path
F=Path('../../R16F_Final')
s=(F/'patterns.py').read_text().replace('R16-F','R16-F4').replace('R16F_1to1.pdf','../02_Manufacturing/R16F4_1to1.pdf').replace('NOSE SEAL','DeckSeal').replace('X -298 to -262','X -6 to 30').replace('-266 / ','').replace('124 / 198','124 / 181 + drive 1 / 21').replace('18,18,18,18,18,18','18,18,18,18,18,18,18').replace('228,177','253,177').replace("rect(435,216","""rect(270,177,30.1,14,'B1 Lap L')
rect(310,177,30.1,14,'B1 Lap R')
rect(350,177,10,22,'B1 FinKey')
rect(378,177,11.193,12.392,'B2 TailWeb','B2')
rect(412,177,6.695,7.144,'B2 KeyWeb','B2')
note(455,181,'Hand notch key web 1 wide to Z -8.')
rect(435,216""").replace("    note(x,y-5,'B1   Tail '","""    if dz==3:slot(x+121*L/154.75,y+8,10*L/154.75,1)
    note(x,y-5,'B1   Tail '""").replace('def rect(','''def slot(x,y,w,h):
 pts=[(x-w/2,y-h/2),(x+w/2,y-h/2),(x+w/2,y+h/2),(x-w/2,y+h/2)]
 poly(pts,'INNER')
 if 'items' in globals():items[-1][-1].append(pts)
def rect(''').replace("open('R16F_panels.dxf','w').write('\\n'.join(d)+'\\n')",'pass')
s=s[:s.index(' X=np.linspace')]+""" u,v=(42.035,50.035) if j%9==0 else (44.035,48.035)
 def curve(l,r,b):
  return [(x+t-4,y+np.interp(t,*b.T)) for t in np.linspace(l,r,1+int(abs(l-r)))]
 poly(curve(4,u,a[i::-1])+[(x+u-4,y+.3),(x+v-4,y+.3)]+curve(v,145,a[i::-1])+curve(145,4,a[i:]),'B2')
"""+s[s.index('for j in range(18)'):]
s=s.replace('rib(x,y,4,42.035 if j%9==0 else 44.035);rib(x+48,y,50.035 if j%9==0 else 48.035,145)','rib(x,y,4,145)').replace('Short root pair at top. Sand 3 deg bevels to fit spars.','Top row = 8 mm root slots. Cut others 4 mm. Fit bridge under spar.').replace('347,9','347,7.5').replace('347,5','347,5.2').replace('8.4','7.2').replace(" rect(278,y,16,4,'B1 shim','B1')","").replace('286,2.7','286,2').replace('41,2,','41,5,').replace('fin foot','fin collar').replace('Shims, shoes','Pads, shoes').replace('rect(280,10','rect(280,10').replace("note(20,35,","slot(305.25,36,10,1)\nnote(20,35,")
s=s[:s.index('c.save()')]+"""c.showPage()
c.scale(mm,mm);c.setLineWidth(.13)
note(20,394,'R16-F4    /    JIG BOARD    +    SANDING GAUGES    /    1:1    /    A2',6)
def jig(x,y,ps):
 poly([(x+u,y+v) for u,v in ps],'JIG')
for x,y,w,ang,label in [(20,344,347,3,'Half span / reverse for LH'),(20,306,155,2,'Wing chord'),(200,306,208,.55,'HT chord extension x4'),(420,306,120,8.1,'Shoe sole')]:
 h=w*np.sin(radians(ang));b=w*cos(radians(ang))
 jig(x,y,[(0,0),(b,0),(b,10+h),(0,10)])
 note(x,y-6,f'{label}   {ang} deg   rise {h:.3f}')
for j,(data,L,title) in enumerate([('negative/main.dat',155,'AG03'),('polar4/HT.dat',52,'HT 3.80'),('negative/tail.dat',56,'Fin root'),('negative/tail.dat',48,'Fin tip')]):
 x=[20,210,330,460][j]
 jig(x,274,np.loadtxt(data,skiprows=1)*L);note(x,262,title)
note(20,242,'Panel plan / LE at bottom. Rib centrelines. Reverse on light table for LH. Set dihedral after panel cure.',3.5)
jig(20,74,[(0,0),(347,0),(347,155),(0,155)])
for h in [4,44.035,48.035,145]:c.line(20,74+h,367,74+h)
for u in [7,49,91,132,160,206,253,300,346]:
 c.line(20+u,74,20+u,229);note(17+u,68,str(u))
for j,t in enumerate([0,62,120,154.75]):
 w=16-12*t/154.75;h=18-14*t/154.75;x=395+j*44
 jig(x,200,[(0,0),(w,0),(w,h),(0,h)]);note(x,192,f'X {200+t:g}')
note(395,227,'Inside boom spacers / remove temporary forms')
jig(398,73,[(0,0),(70,0),(0,105)]);note(398,65,'Fin square / 90 deg')
jig(490,75,[(0,0),(18,0),(18,20),(0,20)])
note(490,67,'Body check 18 x 20')
note(20,45,'Use removable card or offcuts. Transfer the chord lines to the gauges. Do not bond jigs to the aircraft.',3.4)
c.line(20,20,120,20);note(125,19,'100 mm');c.save()
"""
Path('patterns.py').write_text(s)
s=(F/'nest.py').read_text().replace(' x,y=zip(*seq);',' if layer in ("JIG","INNER"):return\n x,y=zip(*seq);').replace("Path('cut').mkdir(exist_ok=True)","").replace("cut/","../02_Manufacturing/").replace("  for a,b in holeset:ent(0,'CIRCLE',8,'PIN',10,x+a-u,20,y+b-v,40,.95)","""  for hole in holeset:
   for (a,b),(e,f) in zip(hole,hole[1:]+hole[:1]):line(x+a-u,y+b-v,x+e-u,y+f-v,'INNER')""").replace(' print(layer,len(placed),len(group),trial)',""" def area(poly):return abs(sum(a*f-b*e for (a,b),(e,f) in zip(poly,poly[1:]+poly[:1])))/2
 print(layer,len(placed),len(group),trial,100*sum(area(t[-2])-sum(map(area,t[-1])) for t in group)/W/H)""")
Path('nest.py').write_text(s)

