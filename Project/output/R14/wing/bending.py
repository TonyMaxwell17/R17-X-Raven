"""Spar screening. Station coordinate is projected y. All lengths mm, forces N, E MPa."""
from wing import *
def section_envelope(eta):
 c=cr+(ct-cr)*eta;j=np.argmin(foil[:,0])
 x=np.linspace(26.,30.,41)
 q=(x-eta*sweep)/c
 top=c*np.interp(q,*foil[:j+1][::-1].T)
 bot=c*np.interp(q,*foil[j:].T)
 # Inscribed rectangle, bending normal to chord
 return min(top)-max(bot)
def evaluate(mass_g=49.479,eb=6000.,ep=6000.,join=True):
 y=np.linspace(0,347,695)
 c=cr+(ct-cr)*y/span
 v=np.array([section_envelope(i/span) for i in y])
 ei=(np.where((y<49)&join,2*(ep+eb),4*eb))*v**3/12
 force=1.1*mass_g*.001*9.80665/2
 w=force*c/np.trapezoid(c,y)
 mom=np.array([np.trapezoid((y[i:]-s)*w[i:],y[i:]) for i,s in enumerate(y)])
 curv=mom/ei
 stress=eb*curv*v/2
 plystress=(ep*curv*v/2)[y<49]
 d=np.trapezoid((span-y)*curv,y)
 print('mass Espar Eply load h0 htip M0 peakSpar peakPly tip',*[round(i,5) for i in [mass_g,eb,ep,force,v[0],v[-1],mom[0],stress.max(),plystress.max() if join else 0,d]])
 return np.c_[y,c,v,ei,mom,stress]
if __name__=='__main__':
 evaluate(41.067,6000,6000)
 evaluate(49.479,4000,4000)
 data=evaluate()
 np.savetxt(folder/'spar.csv',data[::10],delimiter=',',header='y_mm,chord_mm,h_mm,EI_Nmm2,M_Nmm,sigma_spar_MPa',comments='',fmt='%.5f')
