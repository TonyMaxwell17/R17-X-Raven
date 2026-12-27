# 复核及脚本入口

在 Windows 上解压完整交付，保留文件夹结构。优先用短目录，先在一份新的工作副本中运行。脚本会重写该工作副本内相应分析表和图纸。不要执行 inputs 内历史模块的主入口。项目历史生成程序含删除旧目录的逻辑，已将 step5_incremental_cad_r4_1.py 另存为只读参考文本。打包前清单是 cad/original_sha256.csv。对源件的例外见 README.md。

制造排样用到的两份课程原始 PDF 已复制到 manufacture/Materials，复算时优先取此目录，按原 SHA-256 核对。仅供本项目核验。SHA256SUMS.txt 为交付前文件清单，不包含自身和编译缓存。validation.json 记录交付一致性检查结果及原总装保护例外。

## 1　核对已交付结果

在版本目录用 Python 运行以下命令。第一项用标准库独立汇总 18 套分件质量、三维质心及张量。第二项检查原生对照、STEP 数值表、截面、路径、全部储存的飞行数组与装箱网格，依赖 NumPy、pandas、PyMuPDF 与 ezdxf。

~~~powershell
python -B mass/check_ledger.py
python -B validate.py
~~~

现场先复制 mass/register.csv 为新的记录表，勿在示例上签字。mass/field_log.csv 用于逐状态称量。以下两行只复算设计示例。

~~~powershell
python -B mass/field_trim.py mass/example.csv
python -B mass/block_model.py mass/example.csv trial_new.csv
~~~

## 2　几何与质量

本次 Python 3.12.14，NumPy 2.3.5、pandas 3.0.1、SciPy 1.18.1、cadquery-ocp-novtk 8.0.1.2.0、Gmsh 4.13.1、ReportLab 4.4.9、ezdxf 1.4.5、PyMuPDF 2.3。Gmsh SDK 的 gmsh.py 与 gmsh-4.13.dll 须在 Python 搜索路径。图纸使用 Windows 黑体、Arial。机器如保留本次工作环境，可在项目内的版本目录使用下列方式。否则在独立环境安装对应依赖后使用该环境的 python。制造排样程序还读取项目 Materials 下的课程材料报价和发射讲义。排样和 DXF 无生产授权。

~~~powershell
$P = (Resolve-Path ../..).Path
$py = "$env:USERPROFILE\.cache\codex-runtimes\codex-primary-runtime\dependencies\python\python.exe"
$env:PYTHONUTF8 = '1'
$env:PYTHONPATH = "$P\tmp\r17_gmsh413;$P\tmp\r17x_bay_lib"
& $py -B mass/mass_audit.py
& $py -B mass/check_ledger.py
& $py -B analysis/geom.py
& $py -B analysis/bay.py
& $py -B analysis/supplement.py
& $py -B analysis/strength.py
& $py -B drawings/sheets.py
& $py -B manufacture/geometry_check.py
& $py -B manufacture/nest.py
& $py -B manufacture/rejected_stock.py
& $py -B manufacture/layout.py
& $py -B validate.py
~~~

analysis/supplement.py 可附加已填好的登记 CSV 路径，将尺寸和底胶改成对应记录的均质长方体，写出 analysis/field_envelope_编号.step。需保留其余非配重件不变。异形块另做实形积分。母模型和原装配不受这一步影响。STEP 实体状态可直接用 CAD 查看，工艺图 PDF 以原纸幅打印，不作页宽缩放。

## 3　飞行全量复算

使用独立 Python 3.13.9 环境，勿与 3.12 的 PYTHONPATH 混用。组件版本见 flight/flight_review.md。优先执行以下入口。它使用 inputs/output 和 inputs/reference，不需要回收站或旧求解路径。历史版本飞行报告中的四条单独命令只适用于旧目录仍在原位的情况。

~~~powershell
$env:PYTHONPATH = ''
$ac = "$env:USERPROFILE\anaconda3"
$env:Path = "$ac;$ac\Library\bin;" + $env:Path
& "$ac\python.exe" -B -u flight/replay_local.py
~~~

首次在原目录仍可访问时已核对 F5 全部 349 个文件。可移植重跑只核对归档内的 F5 数值输入子集 37 文件与原清单，并核整个 inputs 目录的输入指纹。脚本在 flight 下新建 test_ 子目录，仅重定向路径、运行目录命名和归档检查，保持解算方程与样本不变。解算采用独立缓存，不需再跑 CFD。已在此机从归档重复运行 20+7 批，逐项比较 27 个 NPZ 的所有数组，完全相同，见 flight/repeat.log。原始数值文件在 flight/run_20261227_120136_097770 和 flight/fine_20261227_120637_203674。程序生成的编译缓存不属于交付数据。

## 4　原生审计

正式交付已有重开记录，查看无需调用脚本。cad/recheck.ps1 为可选的独立复核，要求 SolidWorks 2026、.NET Framework 4.x 和全新空会话。它在同级新目录解压已保存的打包后源快照，校验后另建 scratch，编译 Verify.cs，仅在 scratch 执行 Pack and Go。启动时不应存在其他同名文件会话。不要将首次原目录传给旧的构建或打包程序。脚本不触发完全重建，审计结果以日志末行和实际 CSV 为准。补充运行在独立保存重开和导出之后停滞，其最后一步没有成功记录，见 cad/secondary_log。主交付 cad/A 有完整的导出后重开日志和四视图。原始路径变化、总装文件指纹例外及复核范围详见 README.md。

