from screen import *
dry=(29.42713896,50.3190167,-4.43147092)
xb,zb=-93,-18.5
def masses(b):
    M,X,Z=dry
    return (M+b,(M*X+b*xb)/(M+b),(M*Z+b*zb)/(M+b))
grid=[(.004,4),(.006,4),(.008,4),(.009636,4),(.012,4),(.006,3.8),(.008,3.8),(.009636,3.8),(.012,3.8),(.006,4.2)]
if __name__=='__main__':
 b=np.arange(3.20,4.51,.01)
 m,x,z=masses(b)
 data=np.array([screening(m,x,z,d,v) for d,v in grid])
 r=np.c_[b,data[0,:,:4],data[:,:,7].T,data[:,:,8].min(axis=0),data[:,:,9].max(axis=0)]
 np.savetxt(HERE/'fixed.csv',r,delimiter=',',fmt='%.6f',header='ballast,m,x,z,a,R004,R006,R008,R009636,R012,R38_006,R38_008,R38_009636,R38_012,R42_006,vmin,vmax',comments='')
 for i in r[20:92:3]:print(' '.join(f'{n:.3f}' for n in i))
