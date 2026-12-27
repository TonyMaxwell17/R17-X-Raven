from model import *
lines=['<svg xmlns="http://www.w3.org/2000/svg" width="1080" height="730" font-family="Arial,Microsoft YaHei" font-size="14" fill="#18374b"><rect width="1080" height="730" fill="white"/><text x="48" y="40" font-size="23">17.4° 离架 · 纵向动力学条件算例</text><text x="610" y="40" fill="#bd552d">R10 对照（越界段仅示意）</text><text x="845" y="40" fill="#067775">R10-S 候选 1</text>']
for i,(title,c,lo,hi) in enumerate([('重心高度 (m) / 水平位移 (m)',2,0,1.6),('迎角 (°) / 时间 (s)',3,-5,35),('速度 (m/s) / 时间 (s)',4,1,5),('局部升力余量 / 时间 (s)',5,-.8,1)]):
 x=70+i%2*520;y=100+i//2*305;end=6 if not i else 2
 lines.append(f'<text x="{x}" y="{y-15}" font-size="16">{title}</text>')
 for v in np.linspace(lo,hi,5):
  Y=y+220*(hi-v)/(hi-lo);lines.append(f'<path d="M{x} {Y}h435" stroke="#d7e0e6"/><text x="{x-8}" y="{Y+5}" text-anchor="end">{v:.2g}</text>')
 for v in np.linspace(0,end,5):lines.append(f'<text x="{x+435*v/end}" y="{y+242}">{v:g}</text>')
 if i==3:lines.append(f'<path d="M{x} {y+220*hi/(hi-lo)}h435" stroke="#962e38" stroke-dasharray="4 4"/>')
 for name,color in [('R10','#bd552d'),('R10S','#067775')]:
  a=np.loadtxt(name+'.csv',delimiter=',')
  p=' '.join(f'{x+435*r[int(i==0)]/end:.2f},{y+220*(hi-r[c])/(hi-lo):.2f}' for r in a)
  lines.append(f'<polyline fill="none" stroke="{color}" stroke-width="2.4" points="{p}"/>')
Path('comparison.svg').write_text(''.join(lines)+'<text x="55" y="698">曲线终点为接触前最后积分点。主翼超限后的轨迹采用未标定的削峰与增阻模型，不能用于实飞验收。</text></svg>',encoding='utf8')
def read(f):return list(csv.DictReader(open(f)))
def table(header,rows):return '| '+' | '.join(header)+' |\n|'+'---|'*len(header)+'\n'+'\n'.join('| '+' | '.join(map(str,r))+' |' for r in rows)
a=read('screening.csv');b=read('top5.csv')
def pair(name,re,col='peak'):return ' / '.join([r[col] for r in a if r['foil']==name and r['Re']==str(re)][::-1])
s="""# R10-S｜固定导轨工程审查

**未达到定型条件。** 仅用于比较和排除。严禁据此下料。旧版未改动，未进入 SolidWorks。

## 1　翼型

XFOIL 6.99，−4° 至 14°，步长 0.5°，0° 分向两端扫，最多 220 次迭代。各格 Ncrit 9 / 5。峰值取收敛样本最大值，阻力只在相邻收敛点间插值。共 1227 / 1332 点收敛。

"""
s+=table(['翼型','Re 14000','Re 18000','Re 23000','18000 时 Cd (Cl=0.60)'],[[name,*[pair(name,re) for re in [14000,18000,23000]],pair(name,18000,'CD_at_0.60')] for name in ['ag03','e61','naca5405','naca6405','goe417a','s4083']])
s+="""

E61 的 N9 在 18000 和 23000 序列各仅有 9、10 点收敛，表中原始峰值不能代表上限。另对 1.5° 至 14° 逐点重新初始化，52 点收敛 51 点，补算峰值分别 1.1405、1.2389，18000 仍低于门槛。见 E61_repeat.csv。E61、Goe 417a 与 S4083 来自 UIUC，AG03 来自项目，NACA 由 XFOIL 生成。NACA 6405 在 18000 的两档峰值均达到 1.15，但 N9 从 10.5° 至 11° 的 Cl 从 0.8921 跳至 1.1685，Cm 从 −0.1289 到 −0.1025。该变化不在 Cl=0.60 附近，但无法确认平缓失速。14000 的 N9 峰值亦不足。NACA 6405 仅作条件候选。100 mm 弦的最厚处约 5 mm，原 6.8 mm 梁高无法装入，估算按 4 × 4 mm，强度未验。矩形翼不能保证无翼尖失速。

## 2　机体与动力学

从 R4 分件和 BOM 改算。主翼 680 × 100 mm，零安装角。VSPAERO 3 m/s，Re 19890，S 0.068 m²，参考原点主翼前缘，平尾 200 × 40 mm，四分之一弦间距 300 mm，尾角 −8 至 0° 每 2°，迎角 −4 至 12° 每 1°。共 85 点。末两步最大绝对差 CL 0.00377、CD 0.00145、Cm 0.00270。其他面积与尾臂用尾载荷增量和移轴近似。单速度系数用于全程，未校正翼型黏性阻力随速度变化。平尾平均条带载荷用作 CLt 近似。升力、阻力、力矩并未经过风洞标定。

质量估算使用 R4 材料、库存厚度修正、18 个翼肋、60 g/m² 膜与 5% 搭接。垂尾质量按 75 × 40 mm 缩放，气动仍采用 R4 垂尾随尾座前移。惯量由分件平行轴与局部回转半径估算。封装与触地包络按 R4 外形点纵向调整。无实体改造或精确质量闭合。现有板材采购 ¥85，螺母及其他新增支出未确认。未签署预算、装盒或结构放行。

四爪钢螺母按估算外法兰直径 10、厚 0.8、筒径 4.4、总高 5、孔径 2.5 mm，密度 7.85 g/cm³，环形体约 0.802 g，取 0.80 g，忽略冲爪及牙型。这是代表尺寸，未核实供货规格。侧舱 24 × 12 × 9 mm、前舱 12 × 10 × 8 mm，常规平放单层仅容 2+1 颗。即使仅按外包络，原舱也没有验证 7–8 颗的装入路径。故下表均为力矩等效算例，需重新设计舱容。

## 3　未达标的五组对照

5805 组探索包含 0.7–1.1 g 的整颗质量敏感性，正式对照限定 0.8 g，按名义轨迹在插值范围内、最低速至少 2.2 m/s、几何去重、名义距离排序。未用惯量与平尾载荷不合格的结果冒充通过。全部采用 −1° 机翼离架迎角。重心从主翼前缘后量。I 为 10⁻³ kg·m²，配重为前 / 侧。

"""
s+=table(['序','平尾 mm','尾臂 mm','尾角 °','VH','克','颗','X mm','SM %','I','配平 CLt','首触 m','超限 s'],[[r['rank'],str(int(float(r['b'])))+'×'+str(int(float(r['c']))),int(float(r['arm'])),round(float(r['tail']),1),round(float(r['VH']),3),round(float(r['mass']),3),str(int(float(r['front'])))+'/'+str(int(float(r['side']))),round(float(r['cg']),2),round(float(r['SM'])*100,2),round(float(r['I'])*1000,4),round(float(r['CLt']),3),round(float(r['distance']),3),r['time_over_limit_s']] for r in b])
s+='\n\n所有名义轨迹均在 9.3 m 前触地，该站净空无值。两种冲量下均为 0/3000 过 10 m。中位数与 P10 包括已完成但有外推的轨迹，按 m 给出。零超限只检查主翼。\n\n'
s+=table(['序','J0 中位 / P10','JU 中位 / P10','零超限 % J0 / JU','全程域内数 J0 / JU'],[[r['rank'],*[' / '.join(f'{float(r[j+k]):.3f}' for k in ['_median','_P10']) for j in ['J0','JU']],' / '.join(f'{100*float(r[j+"_zero_stall_rate"]):.1f}' for j in ['J0','JU']),r['J0_domain']+' / '+r['JU_domain']] for r in b])
s+="""

固定名义导轨 17.4°，4 m/s，重心 1.05 m，ρ 1.2。使用请求的正态标准差和均匀区间，共用种子 10174。J0 为零，JU 为 0 至 0.003 N·s 均匀残余牵引冲量，按最终重心和惯量换算角速度。离架速度已包含牵引，不重复加速。标准钩实际受力点及托架角待量。

局部超限量 e=max(0,cl−clmax)。全机升力系数减 0.85e，阻力加 0.18e+0.6e²，主翼四分之一弦处扣减升力矩。越出迎角网格后用 12° 过渡带混合至平板近似并标记。未复现实测动态失速和恢复。若保守限制跳升前升力，五组首触均约 3.7 m。结果对超限处理高度敏感。未将碰线等同坠机。

[四联轨迹](comparison.svg) 以 R10 trial.json 和 R10D 的 R10 气动列作共同积分器对照，原机机身离架迎角假设 0°，惯量估算 0.00047。原机发生大迎角越界，不能把模拟距离当作真实基准。详见 [极曲线](polar.csv)、[筛选](screening.csv)、[全机系数](aero/data.csv)、[前五组统计](top5.csv) 和 [输入文件指纹](inputs.txt)。"""
Path('README.md').write_text(s,encoding='utf8')

