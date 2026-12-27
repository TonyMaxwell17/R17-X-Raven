from pathlib import Path
import subprocess,sys
p=Path(__file__).resolve().parents[3]/'output/R4/aero/fit.py'
subprocess.run([sys.executable,p.name],cwd=p.parent,check=True)
