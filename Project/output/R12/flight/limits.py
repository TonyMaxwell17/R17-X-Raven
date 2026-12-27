from target import *
allrows=[]
def check(b,r,v,d,lo,hi):
    # Local bracket for crossing or glide-length discontinuity. No claim of global monotonicity.
    def y(k):return calc(b,r,k,v,d)
    assert y(lo)['contact_m']>=15 and y(hi)['contact_m']<15
    for _ in range(7):
        mid=(lo+hi)/2
        if y(mid)['contact_m']>=15:lo=mid
        else:hi=mid
    good,bad=y(lo),y(hi)
    print(v,pretty(good),round(lo,5),'->',round(hi,5),round(bad['contact_m'],4))
    allrows.extend([good,bad])
if __name__=='__main__':
    for v in [3.5,3.8,4,4.2]:
        check(3.5,0,v,D,.46,.85)
    for d in [.006,.004,0]:
        check(3.5,0,4,d,.6,.90)
    for m,a in [(40,5.65),(42,6.05)]:
        check(*pair(m,a),4,D,.59,.70)
    save('thresholds.csv',allrows)
    data=[]
    for b,r in [(3.5,0),pair(37,5.55),pair(40,5.65),pair(42,6.05)]:
        for k in [1,.7,.68,.65,.60]:
            data.extend(calc(b,r,k,v) for v in [3.5,3.8,4,4.2])
    save('speed.csv',data)
