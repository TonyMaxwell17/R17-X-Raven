"""Field calculator, grams and mm. Standard library only. No release decision."""
import math,sys,csv,itertools
def corners(M,x,m,b,limits):
    # Independent signed intervals. For positive denominator, extrema occur on vertices.
    if min(M,m)<=0 or any(u<0 for u in limits) or M<=limits[0] or m<=limits[2] or M+m<=sum(limits[i] for i in [0,2,4,5,6]):
        raise ValueError("Invalid uncertainty or mass interval")
    vals=[]
    for dm,dx,db,du,gb,gd,gt in itertools.product(*[(-u,u) if u else (0.,) for u in limits]):
        vals.append(((M+dm)*(x+dx)+(m+db)*(b+du)+gb*b+gd*(-152.)+gt*275.)/(M+dm+m+db+gb+gd+gt))
    return min(vals),max(vals),len(vals)

def main(file):
    with open(file,encoding='utf-8-sig') as f: rows=list(csv.DictReader(f))
    if not rows: raise ValueError('Empty register')
    for r in rows:
        def nums(keys):
            a=[float(r[k]) for k in keys.split()]
            if not all(map(math.isfinite,a)): raise ValueError('Non-finite input')
            return a
        M,x,m,b,y,L,W,H,g,s=nums('M_g X0_mm mb_g xb_mm yb_mm L_mm W_mm H_mm gap_mm squeeze_mm')
        limits=nums('dM_g dX0_mm dmb_g dxb_mm dBlock_g dDeck_g dTail_g')
        if M<=0 or min(L,W,H,m)<=0 or b>=45.75: raise ValueError('Invalid mass, coordinate or size')
        masses=[M*(x-t)/(t-b) for t in [45.75,46.25,46.5]]
        u,v,n=corners(M,x,m,b,limits)
        nominal=(M*x+m*b)/(M+m)
        print(r['run_id'],'| PRODUCTION HOLD')
        print('Targets X 45.75 / 46.25 / 46.50 mm -> required g:',*[round(e,6) for e in masses])
        print('X with weighed block = %.4f mm, mass = %.4f g, delta block for target = %+.5f g'%(nominal,M+m,masses[1]-m))
        print('X interval %.4f .. %.4f mm (%d corners), inside window:'%(u,v,n),45.75<=u and v<=46.5)
        print('Minimum envelope density %.4f g/cm3, check actual shape and volume'%(1000*m/(L*W*H)))
        print('Centred rectangular envelope screen:',L<=20 and W<=12 and H<=11.8 and .1<=g<=.3 and 0<=s<=.25 and abs(b+248)+limits[3]<=.25 and abs(y)<=.25)
        if min(masses)<0: print('Negative requirement at one target. Stop and recheck the measured mass distribution.')
        print('Only for a centred rectangular trial with equivalent masses included once. Verify actual fit, density, centroid, calibration and cured CG separately.')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Usage: python field_trim.py completed_register.csv')
    try: main(sys.argv[1])
    except (ValueError,KeyError,TypeError) as e: raise SystemExit('HOLD | incomplete or invalid input: '+str(e))
