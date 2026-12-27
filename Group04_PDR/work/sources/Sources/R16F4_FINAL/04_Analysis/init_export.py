from pathlib import Path
s=Path('../../R16F_Final/export.py').read_text()
s=s[:s.index('for name,subs')].replace("('F',Path('.')),('D',Path('../R16-D_Final')),('C',Path('../R16C_Verified'))","('F4',Path('.')),").replace("name=='F'","name=='F4'").replace("name!='F'","name!='F4'")
Path('export4.py').write_text(s)
