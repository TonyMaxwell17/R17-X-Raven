from target import *
if __name__=='__main__':
   rows=[]
   choices=[(3.5,0),(3.6,0),(3.7,0),(3.8,0),pair(37,5.55),pair(38,5.8),pair(39,5.9),pair(40,6.15),pair(41,6.35),pair(42,6.4)]
   for b,r in choices:
      series=[calc(b,r,1,v) for v in [3.8,4,4.2]]
      rows+=series
      print(pretty(series[1]),'low/high',*[round(t['contact_m'],2) for t in series[::2]])
   save('same_drag.csv',rows)
   p=np.loadtxt(here/'../../R11/aero/model.polar',skiprows=3)
   a=rows[1]['alpha_deg']
   cd0,cdi=np.polyval(np.polyfit(p[:,2],p[:,7:9],3),a)
   print(cd0,cdi,(cd0+cdi)*.317/cd0)
