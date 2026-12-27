from pathlib import Path
q=Path(__file__).parent
s=(q/'original.txt').read_text('utf8').replace('parents[2]/"Modeling"','parents[2]/"Modeling"').replace("project=root.parent/'AG03_V3'","project=root.parent/'output/AG03_UNNC_retrim'").replace("project/'03_Airfoils'","root.parent/'AG03_V3/03_Airfoils'").replace("v2=Path.home()/'Documents/1/3'","v2=root")
s=s.replace('3.2,3.2','3,3').replace('31,34.2,3.2','31,34,3').replace('101,111,1.6','101,111,2').replace('339.2','339').replace("3.2,31","3,31").replace("34.2,101","34,101").replace('y-.8,1.6),1.6','y-1,2),2')
s=s.replace('Depron','MPP').replace("else 50;mass","else 50;mass")
a,b=s.split('def board(a,b,kind):')
b=b.replace('low+2.4','low+3').replace('-.85','-1.05').replace('+.8','+1').replace('-.8','-1').replace('),.8,','),1,').replace("bulk=cfg['bulkheads']","bulk=cfg['bulkheads'][:-1]+[400]").replace('1.6','2')
b=b.replace("  yy=min","  seat=1 if n=='TailSeat' else 2\n  yy=min").replace('yy-2 if','yy-seat if').replace('y+2,z','y+seat,z').replace('y+2,8','y+seat,8').replace('key=cz),2','key=cz),seat')
b=b.replace("cfd=body", "print(total,solid,film,fc);sys.exit(0)\ncfd=body")
s=a+'def board(a,b,kind):'+b
(q/'geometry.py').write_text(s,'utf8')
