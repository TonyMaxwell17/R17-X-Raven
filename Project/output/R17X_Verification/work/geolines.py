from pathlib import Path
code=Path('work/geo.py').read_text(encoding='utf8').split('pts=np.concatenate(pts)')[0]
exec(code)
np.savez('work/lines.npz',points=np.concatenate(pts),sizes=np.array(list(map(len,pts))))
g.finalize()

