"""R17-X A. Gross rectangular blank packing, NOT cutting paths. Run after geometry_check.py.
Source parts and inputs are read-only. Units mm, g, RMB. Board U is the grain direction.
"""
from pathlib import Path
import csv, math, hashlib,json,itertools
from geometry_check import D,P,R,C,readcsv,writecsv,sha
from collections import Counter
sources_root=D if (D/'Materials').is_dir() else P
U=sources_root/'Materials/UNNC_Week1_Project Materials Budget Costs.pdf'
L=sources_root/'Materials/2627_AERO1004_Sem1 Launch Presentation.pdf'
assert sha(L)=='20e9d89a6fc218ffa53a75c121236a042c7315af9aed3f5fdf2e3405c083c18a','Confirm new launcher information first.'
assert sha(U)=='0d9daebaecf5e112a2fc5285bea239a2513a5dbccfa05f4a9ce3540165d00667','Confirm new price list and board sizes first.'
S={'B1':(1000,100,1,7.5),'B2':(1000,100,2,9),'B4':(1000,100,4,13),'P2':(460,457,2,30),'MPP3':(900,500,3,9.5),'EC':(1000,600,0,13.5)}
M={'B1':'Balsa','B2':'Balsa','B4':'Balsa','P2':'Birch','MPP3':'MPP','EC':'Film'}
A={r['id']:r for r in readcsv(C/'sw_parts_audit.csv')}
G={r['id']:r for r in readcsv(D/'STEP_extents.csv')}
F=readcsv(D/'film_sections.csv')
bom={r['part']:float(r['mass_g']) for r in readcsv(C/'r4_1_corrected_bom.csv')}
assert len(A)==81 and len(G)==77 and len(F)==68
parts=set(A)-{'HookREF','BlockSPACE'}
for k in parts: assert abs(bom[k]-float(A[k]['mass_g']))<1e-8
stocks=[]; gap=2.5; edge=2.0
def add(s,k,w,h,count=1,note='',kind='flight',check=True):
    assert w>0 and h>0
    if kind=='flight':
        assert A[k]['material']==M[s],k
        if check:
            fit=[float(G[k][a+'_mm']) for a in 'UVT']
            assert all(need<cap+0.001 for need,cap in zip(fit,(w,h,S[s][2]*count))),(k,w,h,count,fit)
    for n in range(1,count+1):
        stocks.append(dict(board=s,part=k,piece=n,label=k+(f'/{n}' if count>1 else ''),purpose=kind,
                       blank_U_mm=w,blank_V_mm=h,note=note))
def coupon(s,name,w,h,n=1,note=''):
    add(s,name,w,h,n,note,'reserve')
def taper():
    # Outer side in its developed plane. Deck and bottom unfold about Y generators.
    q=[(200,9,-26,-6),(313.601,4.5,3.5,11.2),(365.601,3.5,5.2,11.2)]
    points=[(float(r['x']),abs(float(r['y'])),float(r['z'])) for r in readcsv(C/'sw_pts_raw.csv') if r['id']=='Taper']
    for x,y,lo,hi in q:
        assert (x,y,lo) in points and (x,y,hi) in points
    def path(j):
        lengths=[0]
        for a,b in zip(q,q[1:]): lengths.append(lengths[-1]+math.hypot(b[0]-a[0],b[j]-a[j]))
        return lengths
    t=math.radians(9); c,s=math.cos(t),math.sin(t)
    uv=[(u*c+z*s,-u*s+z*c) for u,(_,_,lo,hi) in zip(path(1),q) for z in [lo,hi]]
    du,dv=[max(z)-min(z) for z in zip(*uv)]
    results=[]
    for role,w,h,wu,hv in [('left',du,dv,180,25),('right',du,dv,180,25),('floor',path(2)[-1],18,180,20),('top',path(3)[-1],18,180,20)]:
        assert w+1<wu and h+1<hv,(role,w,h)
        results.append(dict(panel=role,developed_U_mm=round(w,4),developed_V_mm=round(h,4),blank_U_mm=wu,blank_V_mm=hv))
        add('B1','Taper',wu,hv,note='展开估算 '+role,check=False)
        stocks[-1]['label']='Taper/'+role;stocks[-1]['piece']=len(results)
    writecsv('Taper_panels.csv',results)
taper()
for k in ['SideL','SideR','Belly','DeckSeal','DeckWing','BalanceBed','Bow0','Bow1','Bow2','FinKey']:
    a,b=[math.ceil(float(G[k][i+'_mm'])) for i in 'UV']
    add('B1',k,a+2,b+2,note='纹沿 U，斜面修齐')
for k in sorted(parts):
    if k in ['LapL','LapR','TailWeb','KeyWeb','BoomGusset','DriveFrameF','DriveFrameA','End','HookShim','TailSpar','SeatL','SeatR','DoublerL','DoublerR'] or k.startswith('Frame') or '_Rib' in k:
        a,b=[math.ceil(float(G[k][i+'_mm'])) for i in 'UV']
        add('B2',k,a+2,b+2,note='按原曲面修至成件' if k.startswith('Lap') else '纹沿 U')
for side in 'LR':
    add('B4','W'+side+'_LE',426,12,2,'两层同向，先试胶重及成形；不允许增加外廓')
    add('B4','W'+side+'_TE',428,25,note='含后掠、扭转的整条仿形量')
    add('B4','W'+side+'_Spar',426,10,note='展向长纹，测板厚')
    add('B4','Shoe'+side,21,11,4,'四层沿 Y 叠至 16，胶厚需修抵')
    add('B4','Pad'+side,18,94,note='U 沿展向，仿形至竖厚 1 mm，严禁按 2 mm 成件')
    add('P2','ShoeCap'+side,22,19,note='试磨至竖厚 0.80，验证层间和承压')
    for area,u in [('in',188),('out',284)]:
        k=f'Film{side}_{area}'
        sec=[float(f['wrap_mm']) for f in F if f['id']==k]
        assert max(sec)*1.05+20<345 and float(A[k]['area_mm2'])*1.05<u*345
        add('EC',k,u,345,note='一片上下包覆，U 沿展向，缩率待测',check=False)
add('B4','Saddle',48,6)
for k in ('JoinerF','JoinerA'):add('P2',k,76,12,note='表层长纹沿展向')
add('P2','HookBase',40,20,note='表层长纹沿机身')
add('MPP3','Stab',286,56);add('MPP3','Fin',100,58);add('MPP3','FinCollar',46,10)
assert {r['part'] for r in stocks}==parts
# Coupons counted in board utilization, never in the mass or the CAD part count.
coupon('B1','5N_Belly',66,18)
coupon('B2','5N_Shim',40,20)
coupon('P2','5N_Base',40,20)
coupon('B4','10N_Shoe',21,11,4)
coupon('B4','10N_Pad',18,94,note='展向纹')
coupon('B4','10N_Spar',55,10)
coupon('B2','10N_Rib045',138,12,2)
coupon('B2','10N_Doubler',55,10)
coupon('P2','10N_Cap',22,19)
coupon('EC','10N_Film',345,80)
coupon('B1','Bay_Side',102,22,2)
coupon('B1','Bay_Skin',102,18,2)
coupon('B1','Bay_Bed',67,18)
coupon('B2','Bay_Frame',18,20,2)
coupon('B1','Lap_test',42,14,6,'三组搭接片')
for s in S:
    coupon(s,'Check_'+s,40 if s in ('B1','B2','B4') else 100,10 if s in ('B1','B2','B4') else 60,note='切缝、密度或缩率参考')
def overlaps(a,b):
    x,y,w,h=a;u,v,p,q=b
    return x<u+p and y<v+q and u<x+w and v<y+h
def cut(space,r):
    if not overlaps(space,r):return [space]
    x,y,w,h=space;u,v,p,q=r
    return [s for s in [(x,y,u-x,h),(u+p,y,x+w-u-p,h),(x,y,w,v-y),(x,v+q,w,y+h-v-q)] if min(s[2:])>0]
def remove_subsets(spaces):
    out=[]
    for x,y,w,h in sorted(set(spaces)):
        if not any(a<=x and b<=y and x+w<=a+c and y+h<=b+d and (x,y,w,h)!=(a,b,c,d) for a,b,c,d in spaces):
            out.append((x,y,w,h))
    return out
def pack(s,sort_key,criterion):
    W,H=S[s][:2]
    free=[(edge,edge,W-edge*2+gap,H-edge*2+gap)]
    packed=[]
    for e in sorted([i for i in stocks if i['board']==s],key=sort_key,reverse=True):
        w,h=e['blank_U_mm']+gap,e['blank_V_mm']+gap
        available=[]
        for x,y,a,b in free:
            if a>=w and b>=h:
                d,f=sorted([a-w,b-h]);area=a*b-w*h
                rank=[(y,x,d),(x,y,d),(d,f,y,x),(area,d,f,x),(f,d,y,x),(d,y,x,f),(d,x,y,f)][criterion]
                available.append((rank,x,y))
        if not available:return None
        _,x,y=min(available);r=(x,y,w,h)
        free=remove_subsets([v for z in free for v in cut(z,r)])
        packed.append(dict(e,x_mm=x,y_mm=y))
    return packed
def dist(r,z):
    x,y,w,h=[r[k] for k in ('x_mm','y_mm','blank_U_mm','blank_V_mm')]
    a,b,c,d=[z[k] for k in ('x_mm','y_mm','blank_U_mm','blank_V_mm')]
    return math.hypot(max(0,x-a-c,a-x-w),max(0,y-b-d,b-y-h))
def solve(s):
    W,H,th,cost=S[s]
    orders=[lambda u,v:(v,u),lambda u,v:(u*v,v),lambda u,v:(u,v),lambda u,v:(u+v,v),lambda u,v:(max(u,v),min(u,v)),lambda u,v:(v*(u**0.25),u)]
    candidates=[]
    for j,k in itertools.product(range(len(orders)),range(7)):
        pos=pack(s,lambda i:orders[j](i['blank_U_mm'],i['blank_V_mm']),k)
        if pos:
            endx=max(r['x_mm']+r['blank_U_mm'] for r in pos);endy=max(r['y_mm']+r['blank_V_mm'] for r in pos)
            candidates.append(((endx*endy,endx,j,k),pos))
    if not candidates:raise ValueError(f'NO validated blank arrangement for {s}')
    _,pos=min(candidates,key=lambda p:p[0])
    g=min(dist(a,b) for a,b in itertools.combinations(pos,2))
    border=min(min(r['x_mm'],r['y_mm'],W-r['x_mm']-r['blank_U_mm'],H-r['y_mm']-r['blank_V_mm']) for r in pos)
    assert g>=gap and border>=edge
    f=[r for r in pos if r['purpose']=='flight'];n=len(pos)
    util=100*sum(r['blank_U_mm']*r['blank_V_mm'] for r in pos)/(W*H)
    summary=dict(sheet=s,length_mm=W,width_mm=H,thickness_mm=th or '',quantity=1,cost_RMB=cost,flight_blanks=len(f),coupon_blanks=n-len(f),util_pct=round(util,3),min_gap_mm=g,min_edge_mm=border)
    print(summary)
    return pos,summary
def main():
    layout=[];summary=[]
    for s in S:
        for_row,summ=solve(s)
        layout.extend(for_row);summary.append(summ)
    for i,r in enumerate(layout,1):r['seq']=i
    assert len(layout)==len(stocks) and len({r['label'] for r in layout})==len(layout)
    for f,arr in [('blanks.csv',layout),('budget.csv',summary)]:writecsv(f,arr)
    total=sum(d['cost_RMB'] for d in summary)
    result=dict(cost_RMB=total,nominal_remaining_RMB=100-total,stock_items=len(summary),flight_CAD_mapped=len(parts),
                blanks=len(layout),adhesive_g=round(sum(v for k,v in bom.items() if k.endswith('Bond')),6),
                combos={'extra_B2':total+9,'extra_B4':total+13,'extra_B2_and_B4':total+22,'extra_B2_and_B1':total+16.5},
                film_wrap_max_mm=max(float(f['wrap_mm']) for f in F),
                film_effective_gsm=63,film_g_from_audit_area=sum(float(r['area_mm2'])*63e-6 for r in A.values() if r['material']=='Film'),
                pad_t_mm={side:float(A['Pad'+side]['vol_mm3'])/(92*16) for side in 'LR'},
                pad_bend_MPa={str(t):6*.5*6.30*7.8/(18*t*t) for t in [1,2]},
                sources={str(f.relative_to(P)):sha(f) for f in [L,U,C/'sw_parts_audit.csv',C/'r4_1_corrected_bom.csv',C/'R17_FINAL.step',C/'sw_pts_raw.csv',D.parent/'cad/A/SW/R17.sldmat']})
    print('TOTAL',total)
    (D/'budget_check.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
if __name__=='__main__':main()

