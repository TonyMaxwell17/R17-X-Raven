import csv,math, pathlib
r=list(csv.reader(open("BOM.csv",encoding="utf-8-sig")))[1:]
M=math.fsum(float(a[4]) for a in r)
x,y,z=[math.fsum(float(a[4])*float(a[i]) for a in r)/M for i in (5,6,7)]
print(M,x,y,z)
for line in open("aero/model.polar").readlines()[3:]:
 if not line.strip():continue
 d=list(map(float,line.split()))
 print(d[2],d[22]+(x*d[32]-z*d[30])/110,0.6*3.75**2*.0748*d[6],M*.00980665,math.sqrt(M*.00980665/(.6*.0748*math.hypot(d[6],d[9]))))
from pypdf import PdfReader
pdf=PdfReader(next(pathlib.Path('../../Materials').glob('*Launch*.pdf')))
for i in [12,13,21,22]: print(i,pdf.pages[i-1].extract_text()[:950])
