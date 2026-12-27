from pathlib import Path
import sys
root=Path(__file__).resolve().parents[2]/'.agents/skills'
for name,tool,desc in [
('aircraft-requirements','rules/budget.py','学校材料表与启动讲义见 rules/requirements.md。按整板数乘单价求和，mm、元。运行后检查 blanks.csv 相邻毛坯间距至少 2 mm，基准 85 元。'),
('aircraft-sizing','mass.py','由 aircraft.yaml、parts.json、delta.json 计算 Σm 与 Σmx/Σm，单位 g、mm。对称安装时 BOM.csv 的 Y 应接近零。参考交接第 5 节。'),
('aerodynamic-analysis','aero/fit.py','读取 polar 与 history，用 2、3.5、5 度二次插值，速度 3–4 m/s。3.75 m/s 中点 CL 应约 0.5233。参考 aero/README.md。'),
('stability-analysis','engineering.py','用 BOM.csv 和局部拟合计算 −Cmα/CLα，单位一致，静稳定时为正。参考 aero/README.md 的力矩移轴，基准约 0.32。'),
('structural-analysis','engineering.py','用 BOM.csv 重量筛查等截面均布悬臂 FL³/(8EI)，N、mm、MPa。按欧拉梁理论，E 翻倍时挠度减半，参见报告结构节。'),
('parametric-cad','model.py','由 V3 STEP 和 aircraft.yaml 更新副本。仅在独立副本运行，会写入 R4.step。按 max−min 核包络，翼展 680 mm。参考交接第 4 节。'),
('design-verification','verify_cg.py','独立读取 BOM.csv 与 polar 以 Cm+(X Fz−Z Fx)/110 核对配平，位置 mm，力用系数。基准 3.5 度近零，见 review.md。')]:
 d=root/name;d.mkdir(parents=True,exist_ok=True)
 (d/'SKILL.md').write_text(f'---\nname: {name}\ndescription: AG03 R4 {desc}\n---\n在项目 Python 环境运行 run.py。{desc}\n',encoding='utf8')
 (d/'run.py').write_text(f"from pathlib import Path\nimport subprocess,sys\np=Path(__file__).resolve().parents[3]/'output/R4/{tool}'\nsubprocess.run([sys.executable,p.name],cwd=p.parent,check=True)\n",encoding='utf8')
