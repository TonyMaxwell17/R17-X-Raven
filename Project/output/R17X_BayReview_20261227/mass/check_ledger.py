"""Independent standard-library verification of mass_ledger.csv without gmsh or NumPy."""
import csv,itertools,math,pathlib
from collections import defaultdict
from decimal import Decimal as D, getcontext
getcontext().prec=40
here=pathlib.Path(__file__).resolve().parent
def load(file):
    with (here/file).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))
def key(row): return (row['model'],row['target_mm'],row['tail_extra_g'])
table=defaultdict(list)
for row in load('mass_ledger.csv'): table[key(row)].append(row)
tensors=load('mass_inertia.csv')
assert len(table)==len(tensors)
errors=[]
def cmp(a,b,t):
    assert abs(a-D(b))<=D(t), (a,b,t)
for out in tensors:
    parts=table[key(out)]
    names=[a['part'] for a in parts]
    assert len(set(names))==len(names) and 'BlockSPACE' not in names and all(s in names for s in ['HookREF','ballast','BlockBond'])
    assert sum(k.startswith('Film') for k in names)==4
    M=sum(D(p['mass_g']) for p in parts)
    cmp(M,out['total_g'],'1e-12')
    c={i:sum(D(p['mass_g'])*D(p[i+'_mm']) for p in parts)/M for i in 'xyz'}
    for i in 'xyz': cmp(c[i],out['CG_'+i+'_mm'],'1e-10')
    cmp(c['x'],out['target_mm'],'1e-10')
    for i,j in itertools.product('xyz',repeat=2):
        # Second moment form using coordinates relative to CAD origin, then translate to CG.
        def m2(v):
            return sum(v[k]**2 for k in 'xyz' if k!=i) if i==j else -v[i]*v[j]
        J=sum(D(p['mass_g'])*(D(p['specific_I'+i+j+'_mm2'])+m2({k:D(p[k+'_mm']) for k in 'xyz'})) for p in parts)
        I=(J-M*m2(c))*D('1e-9')
        cmp(I,out['I'+i+j+'_kg_m2'],'1e-16')
        cmp(I,sum(D(p['at_CG_I'+i+j+'_kg_m2']) for p in parts),'1e-16')
        errors.append(abs(I-D(out['I'+i+j+'_kg_m2'])))
print('Decimal ledger replay | cases =',len(table),'| max absolute I error (kg m^2) =',max(errors))
