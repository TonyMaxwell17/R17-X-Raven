from pathlib import Path
s=Path('prep.py').read_text(encoding='utf-8-sig')
Path('polar_table.py').write_text('from pathlib import Path\nimport numpy as np\ndef read'+s.split('def read')[1].split('u=np.load')[0])
f=Path('nest.py');s=f.read_text()
if 'partnames=' not in s:
 s=s.replace('R=random.Random',"""partnames={
'B1':'SideL SideR Belly DeckSeal DeckWing BalanceBed Bow0 Bow1 Bow2 LapL LapR FinKey TaperSideL TaperDeck TaperFloor TaperSideR PadR PadL'.split(),
'B2':'Frame0 Frame1 Frame2 Frame3 Frame4 Frame5 Frame6 DriveFrameF DriveFrameA End TailWeb KeyWeb'.split()+['W'+k+'_Rib%02d'%j for k in 'RL' for j in range(9)]+['WR_TE','SeatR','WL_TE','SeatL'],
'B4':'WR_Spar WR_LE ShoeR WL_Spar WL_LE ShoeL TailSpar Saddle'.split(),'M5':['Fin','FinCollar','Stab'],'P2':['HookBase','JoinerF','JoinerA']}
R=random.Random""").replace('audit.append([layer,x,y,w,h])','audit.append([layer,x,y,w,h,partnames[layer][next(j for j,i in enumerate(group) if i[5] is seq)]])').replace("'width','height'","'width','height','part'")
 f.write_text(s)
Path('README.txt').write_text("""R16-F4 FINAL | 计算索引
在 04_Analysis 下运行。历史原件无需改写。建议复制本目录后再复算以保留冻结数据。
1. Python 3.13 + numpy pandas scipy numba matplotlib。python polar_table.py 从 polar4 / slope4 的原始 .lod 与 .polar 生成 new.npz。side4 为侧滑单点。polars.csv、neg.csv、mass.json、state.txt、Fpts.npz 是 F 配对基准，禁止与 F4 文件混用。
2. python analysis4.py → contact.py → structure.py → charts.py → report.py（按顺序分别执行）。analysis4.py 固定种子。samples.csv 的行号从0开始，对应 F_all.csv 和 F4_all.csv。q rad/s，角度°，时间 s，位置 m，接触间隙 mm。rangeCG 为触地点相对离架重心垂足；scoreRail 相对假定轨端线。fail=0 表示积分到接地。globalProxy 是整机失速代理，outside 为求解表域提示。itExtrap 标记尾角差分范围，gapRisk 为下沉模型前后托扫掠，pin12Risk 仅终点包络。front50 仅前50ms，trackLower 是无限平面，finiteLower 为有限轨下界。nPeak 为升力倍数，struct3g 不代表强度实测。
3. 复算实体用 Python 3.12 + cadquery-ocp、numpy、reportlab、pypdfium2、Pillow。mass4.py 取 parts 的STEP，fitcheck.py 检查接触，export4.py 生成STEP及F4pts。nest.py 读 patterns.py 输出五种料板及模板。verify.py 核对模板和接触。CAD重制才需要历史 ../../R16F_Final 原件及 model.py。native 目录附 SolidWorks 2026 C# 源文件及验证记录，依赖本机 SolidWorks.Interop。请勿在冻结目录重复执行建模脚本。
4. 新算气动仅在独立空目录下进行，solve4.py 使用相邻项目上级的 OpenVSP 3.57.1，xf.py 用 XFOIL 6.99 和历史 R10FA_Final 的29k点。成套结果已附，已有结果不必重算。VLM 为三维翼面模型，非粘性分离流直接求解。名义负迎角修正、低Re尾效、俯仰阻尼、附加阻力和刚体接触外推的限制详见工程报告。
5. 工程数据依据 Materials/2627_AERO1004_Sem1 Launch Presentation.pdf 第12、13、22页，UNNC_Week1_Project Materials Budget Costs.pdf 第1页。evidence 为课程接口图。R16F4_HookREF.step 仅校核空间。所有坐标与质量限值见工卡和冻结表。
""",encoding='utf-8-sig')

