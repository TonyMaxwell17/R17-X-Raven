from compare import *
def roundplate(name,f=.04,t=2/90):
    # true arc centreline, constant thickness, semicircular nose, blunt rear
    r=t/2
    R=(1-r)**2/(8*f)+f/2
    a0=math.asin((1-r)/2/R)
    a=np.linspace(-a0,a0,91)
    dirs=np.c_[np.sin(a),np.cos(a)]
    top=dirs*(R+r)+[(1+r)/2,f-R]
    bot=dirs*(R-r)+[(1+r)/2,f-R]
    an=np.linspace(-a0,-a0-math.pi,23)
    le=np.c_[np.sin(an),np.cos(an)]*r+[r,0]
    np.savetxt(name+'.dat',np.r_[top[::-1],le[1:-1],bot],header=name,comments='',fmt='%.9f')
roundplate('A40')
roundplate('A40r',.04,2/110)
roundplate('A50',.05)
roundplate('A55',.055)
tasks=[(name,re,n,'alpha') for n in (9,5) for re in (15000,22500) for name in ['A40','A40r','A50','A55','Arc4','P55','AG03']]
tasks+=[(name,re,9,'lift') for name in ['A40','A40r','A50','A55'] for re in (15000,22500)]
with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))
