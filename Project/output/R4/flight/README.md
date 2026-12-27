# 双舱 R4 无动力飞行复算

在此目录用 PowerShell 运行。vertices.py 在 R4.step 改变后更新轮廓，glide.py 读取上级 BOM.csv 和 aero/fit.py，调用本机 Aerospace/tmp/avenv 的 Aviary 1.0.1 FlightPathEOM.compute。使用其空中段英制两自由度方程和 SciPy RK45，另用 SI 方程对算。未套用客机油耗模型。

```powershell
$py="$HOME/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe"
& $py vertices.py
& $py glide.py
```

团队条件按离架重心高 1.05 m、沿 17.4° 轨道 4 m/s、无风处理。机身迎角每步解 Cm=0，约 3.50°，初始机身仰角约 20.9°。L,D = ρV²S(CL,CD+ΔCD)/2，ρ=1.2 kg/m³，S=0.0748 m²。速度率 = −D/m−g sin γ，航迹倾角率 = (L/m−g cos γ)/V，水平与高度率 = V(cos γ,sin γ)。耗散功按两项阻力分别积 ∫DVdt。SI 采用 g=9.80665 m/s²，Aviary 内部重力加速度取 32.2 ft/s²，导致名义工况能量残差 0.000034 J。

以初始重心投影为原点，将 R4.step 顶点及假设钩底 (−57.2,−32) mm 在纵平面随俯仰角旋转，最低点落地终止。实际发射器标线与初始重心水平偏差需另加。result.csv 最后一列为接地点，xCG_m 是重心位移。trajectory.csv 为附加阻力系数 0.008 的 Aviary 时程。附加阻力系数 0、0.008、0.016 是考察机身、挂钩和接缝等未知阻力的假设，未实测，范围不代表置信区间。

名义首触 8.87 m，SI 对算 8.874 m。速度 2.60–4.30 m/s 超出气动插值域时按最近 3 或 4 m/s 的系数计算，动压仍随实际速度变化。两套积分共用气动和触地条件。俯仰惯性、非定常分离、横侧运动、地效和曲面顶点之间的轮廓误差尚未计入，不能据此保证实际航程。
