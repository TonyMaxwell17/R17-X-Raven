import csv,math,argparse
p=argparse.ArgumentParser()
p.add_argument('--extra',nargs=2,type=float,action='append',default=[],metavar=('G','X_MM'),help='repeat for cured glue, ballast and other items')
p.add_argument('--overlap',type=float,default=0,help='fraction of film area')
a=p.parse_args()
with open('bom.csv') as f: rows=list(csv.DictReader(f))
mass=sum(float(r['grams']) for r in rows)
moment=sum(float(r['grams'])*float(r['x_mm']) for r in rows)
with open('AG03.dat') as f:
 next(f); pts=[tuple(float(t)*110 for t in line.split()) for line in f]
theta=math.radians(2)
for (x,z),(u,v) in zip(pts,pts[1:]):
 m=math.hypot(u-x,v-z)*680*60e-6*(1+a.overlap)
 mass+=m;moment+=m*((x+u)*math.cos(theta)+(z+v)*math.sin(theta))/2
for m,x in a.extra:mass+=m;moment+=m*x
print(f'{mass:.3f} g, xCG = {moment/mass:.2f} mm, x/c = {moment/mass/110:.3f} (partial budget only)')
