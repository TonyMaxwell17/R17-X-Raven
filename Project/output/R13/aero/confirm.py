from test import *
tasks=[(name,re,n,'lift') for name in ('T10','AG03') for re in (19500,15000,24000) for n in (9,5)]+[('T10',24000,n,'alpha') for n in (9,5)]
with ThreadPoolExecutor(4) as pool:list(pool.map(run,tasks))
