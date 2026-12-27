from pathlib import Path
s=Path('contact.py').read_text().replace('np.full(12','np.full(13').replace('   for k in range(len(B)):','''   along=rr.T@fwd
   behind=340-(P[13]-1.05+.34*m.sin(G))*m.sin(G)*1000-1000*(y[:3]@fwd)
   # certified lower bound within the finite rail via weak duality: s>=0 behind rail end
   u0=u1=u2=u3=u4=9999.
   for k in range(len(B)):''').replace('    gaps[9]=min(gaps[9],g0)','''    sk=behind-along[0]*(B[k,0]*1000+C[0])-along[1]*1000*B[k,1]-along[2]*(B[k,2]*1000+C[2])
    u0=min(u0,g0);u1=min(u1,g0-.1*sk);u2=min(u2,g0-.15*sk);u3=min(u3,g0-.2*sk);u4=min(u4,g0-.3*sk)
   gaps[9]=min(gaps[9],u0);gaps[12]=min(gaps[12],max(u0,u1,u2,u3,u4))''').replace("pinAtSlack'","pinAtSlack finiteLower'").replace('9:12','9:13').replace('y[9:13]','y[9:12]').replace('out.trackLower<0','out.finiteLower<0')
Path('contact.py').write_text(s)

