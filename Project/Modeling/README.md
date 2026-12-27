# MMME1050 | AG03 + NACA0006 | V2

## 打开与复算

解压后先查看 Fuselage.step（26 件）和 Glider.step（69 件，已含机身）。两者共用全局零点，勿叠加计重。前缘 X=0，向尾为正，Y 沿翼展，Z 向上，尺寸 mm，质量 g。Reference.step 为来自 XFL 的近似气动包络，内部相交，排除出制造和质量计算。原 geometry.py 引用的机身 XML 及三个尾翼截面 TXT 未附，无法逐点复原原五实体。这里采用同版 XFL 的翼型、角度和站位，重新定义承力机身。保留固定尾翼、主翼 +2°、平尾 −2°、翼展 680、弦长 110、尾翼基准 340。侧板式机身外形不等于原流线外形。

### Windows 桌面 SOLIDWORKS

含已导出的 69 个独立 STEP。无需 Python 即可使用以下本地生成程序。先保存并关闭其他 SW 文档，设置有效的默认装配体模板，在解压目录用 Windows PowerShell 运行其中一项。

```powershell
.\MakeNative.ps1 -FuselageOnly
.\MakeNative.ps1
```

第一条以 26 个 SLDPRT 组装 Fuselage_V2.SLDASM，第二条以 69 个 SLDPRT 组装 AG03_V2.SLDASM。两次运行之间关闭上次的模型。每次生成新的 Native_时间戳 文件夹，保留全部零件与装配文件，搬移用 Pack and Go。依赖 Windows x64、.NET Framework 4.x 编译器及本机 SW API。自动定位失败时追加 -InteropDir "本机含两个 SolidWorks.Interop DLL 的文件夹"。脚本复制本机互操作 DLL 到解压目录并编译 Build.cs，导入期间临时关闭 3D Interconnect，结束导入时恢复原设置。查看 native.log 的 DONE、体积、组件状态和干涉数。当前环境只验证过几何和清单，未编译或运行 Windows 程序。如本机 API 不兼容，直接在 SW 打开机身或整机 STEP，检查装配层次和单位后另存。

导入实体采用同一全局坐标固定装配，未生成 SW 草图尺寸树、运动配合或材料库。颜色只标示分类。请按 bom.csv 设置材料后再使用 SW 质量属性。参数源为 fuselage.json 和 geometry.py。更改后在工程副本运行，生成件会被覆盖。

```powershell
py -m pip install cadquery==2.7.0 ezdxf numpy matplotlib
py geometry.py
py budget.py
py preview.py
```

|参数|默认值及用途|
|---|---|
|nose_x / end_x|−145 / 405，合计 550|
|outer_width|12.8，等宽盒身。修改后复核中央翼肋与翼座接触|
|nose_depth / pod_depth / end_depth|10 / 20 / 5.6，分段线性变深|
|side_sheet / deck_sheet|0.8 / 0.8，侧板与上、下板|
|former_sheet|1.6，隔框及托板|
|wing_seat_sheet / tail_seat_sheet|1.6 / 1.6，翼座沿 Y 板厚|
|bulkheads|14 个隔框起点，与托板、盖板、折点联动检查|
|windows / window_margin|true / 3.2，可关闭侧板开孔|

生成器只对本附件 XFL 有效。改尺寸后复核翼座、隔框、托板、窗边余量和侧板排样。不能保证任意组合可用。SidePair_mm.dxf 为两片侧板 1:1 轮廓，单位 mm，长纹沿 X。检查 550 mm 全长，按实际刀具补偿，默认尖角，实切前评估开孔圆角和最薄边。五个孔位避开主翼承力段与尾座，最后一段封闭。机头上方留配重入口，未设计配重固定扣。夹具上先立隔框再粘侧板、底板和顶板，最后安装翼座。薄涂木工胶，泡沫用经样片测试的相容胶，翼座胶接面留裸木。固定滑翔配置省去活动铰链和操纵链。

## 材料与设计边界

依据所附 MMME1050 第 3–5 节。轻木 160 kg/m³，顺纹与横纹弹性模量分别 3.26 和 0.16 GPa，长纹沿机身长度、主梁展向、翼肋弦向。机身板材选 0.8 与 1.6，主翼肋 1.6，前缘及主梁用 3.2 板沿弦向取厚，后缘条从 1.6 板修形，末端加厚到 0.5。3 mm Depron 平尾和垂尾按 50 kg/m³ 计算。NACA0006 只用于参考外形，平板尾翼及修钝后缘需重新验证气动特性。未用学校排除的铝材。学校板价每张 £2.55、£2.78、£3.48，3 mm Depron £3.50，Easy Coat £3.66；各一张合计 £15.97，仅作采购示例，未验证全套排样，不含胶和损耗。

开窗机身 4.0948 g，无孔对照 4.6856 g，节约 0.5908 g。轻木总质量 10.3381 g 已含机身，泡沫 3.0762 g，按原翼型弧长估算 60 g/m² 双面覆膜 9.0539 g，忽略修钝小差异、翼尖和搭接。预算合计 22.468 g。budget.py 支持 --overlap 0.05 测试 5% 搭接，重复 --extra 克数 X毫米 录入固化胶增重、配重和设备。XCG 约 105.08 mm，未配平，不能作为放飞依据。未核验弯扭、胶接、冲击、重心容限或静稳定性。

check.log 和 no_windows.log 分别为两方案的几何检查。逐件 STEP 回读体积相对误差要求小于 0.01%，原始实体交叠候选阈值 0.0001 mm³，未校核胶缝间隙。开窗整机回读体积差约 0.003%。几何可读不代表通过制造或飞行验证。
