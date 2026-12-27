from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import os,shutil,subprocess
base=Path(__file__).resolve().parent
os.chdir(base)
def run(v):
    n='v'+str(v)
    for ext in ('csf','cuts','vkey','vspgeom'):
        shutil.copyfile('model.'+ext,n+'.'+ext)
    data=Path('model.vspaero').read_text().replace('Vinf = 3.75',f'Vinf = {v}').replace('ReCref = 21500',f'ReCref = {round(v*(21500/3.75))}')
    Path(n+'.vspaero').write_text(data)
    with open(n+'.log','w') as f:
        subprocess.run([str(base.parents[3]/'OpenVSP-3.57.1-win64/vspaero.exe'),'-omp','2',n],stdout=f,stderr=subprocess.STDOUT,check=True)
    print(n,flush=True)
with ThreadPoolExecutor(2) as pool:list(pool.map(run,[2,3,1.8,4.5]))
