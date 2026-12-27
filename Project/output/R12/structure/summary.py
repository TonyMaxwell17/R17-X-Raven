from assess import *
for case in ('A0','A2','B0','B1','B2'):
 r,bom=trim(case)
 def mass(t):return sum(m for k,mat,m,*vs in bom if k.startswith(t))
 Y=case[0]=='B'
 H=96/112 if Y else 1
 print(case, np.round([mass(('Web','Pan')),mass('Film'),mass(('WR_','WL_','Joiner')),mass(('Shoe','Stab','Fin','Keel')),r[6]*.00980665/(.05382 if Y else .0621),r[6]/35.497/H**3,r[6]/35.497/H**2],4))
