from target import *
for i in [(3.5,0),pair(37,5.55),pair(40,5.65),pair(42,6.05)]:
 for k in [.75,.70,.68,.65,.62,.60,.57]:
    t=[calc(*i,k,v) for v in [3.8,4,4.2]]
    print(' '.join('%.3f'%u for u in [state(*i)[0],k,*[y['contact_m'] for y in t],*[y['last_min_clearance_m'] for y in t],min(y['vmin'] for y in t),max(y['vmax'] for y in t)]))

