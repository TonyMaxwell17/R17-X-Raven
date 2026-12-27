rows=list(csv.DictReader(open('work/results.csv')))
head('FLIGHT MODEL','Tail mass and drag can erase Raven’s range advantage',
     'With nominal inputs, Raven flies farther in 2,248 of 2,820 paired simulations. Its median first-contact distance is 4.435 m.',2)
t(38,143,'First-contact range and flight flags',17,ink,1);t(1002,143,'Equal launcher work   /   0.50 m stroke   /   17.4° rail   /   zero cart mass',12.7,gray,0,'r')
cols=[38,345,490,630,766,878,994]
titles=['Configuration','Mass (g)','P10 (m)','Median (m)','P90 (m)','Deep','Steep']
for x0,s in zip(cols,titles):t(x0,171,s,12.5,gray,1,'l' if x0==38 else 'r')
line(38,180,1002,180,gray)
for j,r in enumerate([['R16-F5 reference','41.510','3.851','4.339','4.822','10','1,312'],['R17-X on slide 26','41.812','3.957','4.435','4.874','57','1,298'],['R17-X with final CAD data','41.816','3.957','4.435','4.874','57','1,298']]):
 yy=201+j*26
 for x0,s in zip(cols,r):t(x0,yy,s,14,aqua if j==2 else ink,j==2,'l' if x0==38 else 'r')
 line(38,yy+8,1002,yy+8,pale)
t(38,282,'P10 is the 10th percentile of range. Deep counts high-angle-of-attack cases. Steep counts a touchdown pitch below −25° or sink rate above 2 m/s.',12.4,gray,limit=967)
t(38,322,'Raven’s P10 range minus F5’s P10 range (cm)',17,ink,1)
t(38,344,'Whiskers show paired 95% bootstrap intervals from 1,000 resamples.',12.7,gray)
bx=89; ex=588; by=543; yscale=8.12
cy=lambda v:by-(v+8)*yscale
cx=lambda k:bx+52+131*k
for i in [-8,-4,0,4,8,12]:
 yy=cy(i)
 t(bx-11,yy+4,str(i).replace('-','−'),12,gray,0,'r')
 line(bx,yy,ex,yy,gray if i==0 else pale,1.15 if i==0 else .7)
for j in range(4):
 t(cx(j),by+20,'%.2f'%(j/10),12.5,ink,0,'c')
for j,(col,lab) in enumerate([(aqua,'Baseline drag'),(rust,'Extra drag on Raven (ΔCD = +0.003)')]):
 a=115+j*163;line(a,366,a+21,366,col,2.2);t(a+28,370,lab,12.6,col,1)
 for k,r in enumerate(rows[j::2]):
  x0=cx(k)+(-7 if j==0 else 7)
  y0,yl,yh=[cy(float(r[el])) for el in ['dp10','low','high']]
  if k:line(xp,yp,x0,y0,col,1.9)
  line(x0,yl,x0,yh,col,1)
  for yr in [yl,yh]:line(x0-4.5,yr,x0+4.5,yr,col,1)
  c.setFillColor(HexColor(col));c.circle(x0,H-y0,3.9,stroke=0,fill=1)
  t(x0+(9 if not j and k!=3 else -9),y0+(-7 if not j else 16),('%+.1f'%float(r['dp10'])).replace('-','−'),12.1,col,1,'l' if not j and k!=3 else 'r')
  xp,yp=x0,y0
t(339,587,'Extra tail mass before rebalancing (g)',13,ink,1,'c')
t(627,322,'What changes the decision?',17,ink,1)
def block(y,lab,ls):
 t(627,y,lab,14,aqua,1)
 for j,s in enumerate(ls):t(627,y+19+16*j,s,12.8,ink,limit=375)
block(350,'Adding 0.20 g at the tail adds 0.40 g in total.',[
'At x = 338 mm, the extra weight needs a further 0.198 g',
'of nose ballast at x = −248 mm to keep CG at 46.25 mm.',
'With added drag, the P10 difference falls to −0.23 cm.'])
block(433,'At 0.30 g, the combined penalty reverses the lead.',[
'P10 falls 4.42 cm behind F5. The 95% interval runs from',
'−6.68 to −1.42 cm. These intervals capture sampling',
'variation within the model. Flight testing remains open.'])
block(516,'The front pin explains only part of the risk.',[
'54 of 57 deep cases occur in the lowest speed quintile.',
'Disabling front-pin contact leaves 7 flagged cases.',
'Weigh the finished tail and verify the launcher interface.'])
t(38,615,'The model uses nine available SU2 polar points, a 0.50 ms time step and a median Raven launch speed of 3.99 m/s. F5 stays unchanged in each comparison.',11.8,gray,limit=967)
foot('Sources   /   R17-X PDR, pp. 18 and 26.   R4.1 mass and inertia audit, sw_pts_raw.csv, step4_full_2820_validation.py.   Combined mass and drag cases use the final CAD data.')

