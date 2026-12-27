from compare import *
exec(Path('rounded.py').read_text().split("roundplate('A40')")[0])
roundplate('A40m',.04,2/78)
roundplate('A40t',.04,2/60)
roundplate('A40b',.04,2/96)
pairs=[('A40m',19500),('A40t',15000),('A40b',24000),('AG03',19500),('AG03',24000)]
tasks=[(name,re,n,'alpha') for n in [5,9] for name,re in pairs]+[(name,re,9,'lift') for name,re in pairs]
with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))
