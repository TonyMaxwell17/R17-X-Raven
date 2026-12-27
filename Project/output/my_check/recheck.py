"""独立复算 v2：R4-R17 首触距离（自写积分器，不调用项目脚本）
口径：
  T  = 瞬时配平发射（离架即在配平迎角，gamma=17.4°）—— R4~R14 报告用的假设
  R  = 真实发射姿态（机体俯仰=gamma-8.1°，机械导出的 alpha0=-8.1°），带俯仰惯量，
       俯仰力矩用各版本自己报告的静裕度 SM 和极曲线斜率重建
  R2 = 同上但俯仰惯量 x2（敏感性）
量到机体最低点触地（重心离地 30 mm）。
"""
import math
import numpy as np
from pathlib import Path

ROOT = Path(r"C:\Users\18008\Desktop\Aerospace\Project\output")
g, rho = 9.80665, 1.20
DEG = math.pi / 180


def read_vsp(p):
    d = np.loadtxt(p, skiprows=3)
    o = np.argsort(d[:, 2])
    return d[o, 2], d[o, 6], d[o, 9], d[o, 22], d[o, 30], d[o, 32]


class Pol:
    """线性外插的极曲线：alpha(deg) -> CL, CD"""

    def __init__(self, a, CL, CD):
        self.a, self.CL, self.CD = np.asarray(a, float), np.asarray(CL, float), np.asarray(CD, float)
        # 端点斜率用于外插
        self.sCL_lo = (self.CL[1] - self.CL[0]) / (self.a[1] - self.a[0])
        self.sCL_hi = (self.CL[-1] - self.CL[-2]) / (self.a[-1] - self.a[-2])
        self.sCD_lo = (self.CD[1] - self.CD[0]) / (self.a[1] - self.a[0])
        self.sCD_hi = (self.CD[-1] - self.CD[-2]) / (self.a[-1] - self.a[-2])

    def __call__(self, al):
        if al < self.a[0]:
            return self.CL[0] + self.sCL_lo * (al - self.a[0]), max(1e-4, self.CD[0] + self.sCD_lo * (al - self.a[0]))
        if al > self.a[-1]:
            return self.CL[-1] + self.sCL_hi * (al - self.a[-1]), max(1e-4, self.CD[-1] + self.sCD_hi * (al - self.a[-1]))
        return float(np.interp(al, self.a, self.CL)), float(np.interp(al, self.a, self.CD))

    @property
    def cla(self):
        return float(np.polyfit(self.a, self.CL, 1)[0])  # per deg


class AC:
    def __init__(self, name, m, S, c, dCD, pol, atrim, SM, report):
        self.name, self.m, self.S, self.c, self.dCD = name, m, S, c, dCD
        self.pol, self.atrim, self.SM, self.report = pol, atrim, SM, report

    def coef(self, al):
        CL, CD = self.pol(al)
        return CL, CD + self.dCD

    def cm(self, al):
        # 关于重心的俯仰力矩系数，线性静稳定项
        return -self.SM * self.pol.cla * (al - self.atrim)


def sim(ac, V0=4.0, h0=1.05, gam0=17.4, alpha0=None, Iyy=1.30e-3, Cmq=8.0, dt=2e-4, hbelly=0.030):
    at = ac.atrim if alpha0 is None else alpha0
    th, gam, V, x, h, q = (gam0 + at) * DEG, gam0 * DEG, V0, 0.0, h0, 0.0
    t = 0.0
    while h > hbelly and t < 15:
        al = (th - gam) / DEG
        CL, CD = ac.coef(al)
        qS = 0.5 * rho * V * V * ac.S
        L, D = qS * CL, qS * CD
        M = qS * ac.c * 1e-3 * (ac.cm(al) - Cmq * (q * ac.c * 1e-3) / (2 * V))
        dV, dgam = -D / ac.m - g * math.sin(gam), (L / ac.m - g * math.cos(gam)) / V
        dth, dq = q, (M / Iyy if Iyy > 0 else 0.0)
        # RK2
        V1, gam1, th1, q1 = V + dV * dt, gam + dgam * dt, th + dth * dt, q + dq * dt
        al1 = (th1 - gam1) / DEG
        CL1, CD1 = ac.coef(al1)
        q1S = 0.5 * rho * V1 * V1 * ac.S
        L1, D1 = q1S * CL1, q1S * CD1
        M1 = q1S * ac.c * 1e-3 * (ac.cm(al1) - Cmq * (q1 * ac.c * 1e-3) / (2 * V1))
        V += 0.5 * (dV + (-D1 / ac.m - g * math.sin(gam1))) * dt
        gam += 0.5 * (dgam + (L1 / ac.m - g * math.cos(gam1)) / V1) * dt
        th += 0.5 * (dth + q1) * dt
        q += 0.5 * (dq + (M1 / Iyy if Iyy > 0 else 0.0)) * dt
        x += V * math.cos(gam) * dt
        h += V * math.sin(gam) * dt
        t += dt
        if not (0.5 < V < 20) or abs(gam) > 1.4 or abs(th) > 1.5:
            return None
    return dict(R=x, t=t)


def mk(name, m, S, c, dCD, vsp, atrim, SM, report):
    a, CL, CD, *_ = read_vsp(ROOT / vsp)
    return AC(name, m, S, c, dCD, Pol(a, CL, CD), atrim, SM, report)


D = [
    mk("R4",   0.032260, 0.074800, 110, 0.0080, r"R4\aero\model.polar",   3.50, 0.236, 8.87),
    mk("R10",  0.030371, 0.074800, 110, 0.0080, r"R4\aero\model.polar",   4.89, 0.266, 10.82),
    mk("R11",  0.035500, 0.053820,  78, 0.0111, r"R11\aero\model.polar",   5.28, 0.270, 12.11),
    mk("R12",  0.031920, 0.053820,  78, 0.0111, r"R12\B\model.polar",      5.00, 0.270, 12.34),
    mk("R13",  0.030500, 0.053820,  78, 0.0069, r"R13\aero\model.polar",   4.60, 0.258, 12.51),
    mk("R13S", 0.036060, 0.053820,  78, 0.0069, r"R13\aero\model.polar",   4.70, 0.258, 12.86),
    mk("R14",  0.041067, 0.059684,  86, 0.0064, r"R14\aero\model.polar",   2.97, 0.299, 12.63),
    mk("R14S", 0.049480, 0.059684,  86, 0.0064, r"R14\aero\model.polar",   4.85, 0.282, 12.78),
]

# F5：气动数据库 new.npz（CL, CD0, CDi）
d = np.load(ROOT / r"R16F5_FINAL\04_Analysis\new.npz")
a5, b5 = d['a'], d['b']
D.append(AC("R16F5", 0.041510, 0.10757, 155, 0.012, Pol(a5, b5[:, 0], b5[:, 1] + b5[:, 2]), 3.50, 0.1043, 4.46))

# R17：三维 RANS 极线（V4 最终构型，翼根基准已修正的那组）
r = np.genfromtxt(ROOT / r"R17_Raven_Trim_1798287174680\rans_v4_results.csv", delimiter=",", names=True)
o = np.argsort(r['aoa'])
D.append(AC("R17_V4", 0.041438, 0.114525, 138, 0.0,
            Pol(r['aoa'][o], r['CL'][o], r['CD'][o]), 3.60, 0.0843, 4.58))

hdr = f"{'版本':8s}{'配平α°':>7s}{'CL':>6s}{'CD':>7s}{'L/D':>6s}{'口径T':>8s}{'口径R':>8s}{'Iyy×2':>8s}{'报告':>7s}"
print(hdr)
for ac in D:
    CL, CD = ac.coef(ac.atrim)
    t = sim(ac)
    rr = sim(ac, alpha0=-8.1)
    r2 = sim(ac, alpha0=-8.1, Iyy=2.6e-3)
    f = lambda z: f"{z['R']:8.2f}" if z else "    --  "
    print(f"{ac.name:8s}{ac.atrim:7.2f}{CL:6.3f}{CD:7.4f}{CL/CD:6.2f}{f(t)}{f(rr)}{f(r2)}{ac.report:7.2f}")
