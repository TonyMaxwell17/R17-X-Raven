# -*- coding: utf-8 -*-
"""Generate upgraded monochrome engineering figures for R16-F5 FINAL:
  1. timeline_bw.png        - Single chronological timeline R4 -> R16-F5
  2. V18_F5_CG_Rail_bw.png  - R16-F5 longitudinal balance & shared-pin rail interface
  3. V23_F5_Rail_bw.png     - 3,000 paired MC (F vs F4 vs F5) + F5 unhook clearance risks
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Wedge
from pathlib import Path

OUT = Path(r"C:\Users\18008\Desktop\Aerospace\Group04_PDR\work\bw_figs")
F4_ANA = Path(r"C:\Users\18008\Desktop\Aerospace\Group04_PDR\work\sources\Sources\R16F4_FINAL\04_Analysis")
F5_ANA = Path(r"C:\Users\18008\Desktop\Aerospace\Project\output\R16F5_FINAL\04_Analysis")
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
    "savefig.dpi": 260,
})

BLK = "#111111"
DGR = "#4A4A4A"
MGR = "#7A7A7A"
LGR = "#D8D8D8"
FILL = "#F3F3F3"
FILL2 = "#E2E2E2"


def draw_cg_symbol(ax, x, y, r=5.0, zorder=10):
    ax.add_patch(Circle((x, y), r, fc="#FFFFFF", ec=BLK, lw=1.0, zorder=zorder))
    ax.add_patch(Wedge((x, y), r, 0, 90, fc=BLK, ec="none", zorder=zorder + 1))
    ax.add_patch(Wedge((x, y), r, 180, 270, fc=BLK, ec="none", zorder=zorder + 1))


def ag03_profile(x0, z0, chord=155.0, inc_deg=2.0):
    u = np.linspace(0, 1, 60)
    yt = 0.062 * 5.0 * (0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u**2 + 0.2843 * u**3 - 0.1015 * u**4)
    yc = 0.024 * 4.0 * u * (1.0 - u) * (1.0 + 0.2 * (u - 0.5))
    xs = np.concatenate([u * chord, u[::-1] * chord])
    zs = np.concatenate([(yc + yt) * chord, (yc - yt)[::-1] * chord])
    th = np.radians(inc_deg)
    xr = x0 + xs * np.cos(th) + zs * np.sin(th)
    zr = z0 - xs * np.sin(th) + zs * np.cos(th)
    return xr, zr


# =========================================================================
# 1. timeline_bw.png — Single Chronological Timeline R4 -> R16-F5
# =========================================================================
def make_timeline():
    fig, ax = plt.subplots(figsize=(12.2, 2.55))
    ax.axis("off")
    ax.set_xlim(0, 138)
    ax.set_ylim(0, 28)

    xs = [5.5, 16.5, 28.5, 40.0, 51.5, 63.5, 74.5, 86.0, 98.0, 109.2, 120.4, 132.0]
    nodes = [
        (xs[0],  "R4",       "Twin-bay\n680x110"),
        (xs[1],  "R10",      "Ballast opt.\n4.60 g"),
        (xs[2],  "R10R/D/E", "Release\ntransient"),
        (xs[3],  "R10-S",    "6-airfoil\nXFOIL"),
        (xs[4],  "R10-FA",   "3-DOF C\n(= R15)"),
        (xs[5],  "R11",      "Tapered\nAR 7.67"),
        (xs[6],  "R12",      "15 m try\nbent plate"),
        (xs[7],  "R13–14S",  "Stall wall\ncl > peak"),
        (xs[8],  "R15->A/B", "Launcher\nre-base"),
        (xs[9],  "R16-C–F",  "155 mm c\nstd hook"),
        (xs[10], "R16-F4",   "Aero freeze\n(dual-pin)"),
        (xs[11], "R16-F5",   "Shared-pin\nFINAL (HOLD)"),
    ]

    stages = [
        (1.2,  20.8, "STAGE 1: EARLY BASELINE"),
        (23.8, 56.2, "STAGE 2: RELEASE & AIRFOIL SCREEN"),
        (59.0, 90.8, "STAGE 3: HIGH-AR & MASS EXPLORATION"),
        (93.5, 136.5, "STAGE 4: CONVERGENCE TO R16-F5 FINAL"),
    ]
    for x0, x1, lbl in stages:
        ax.plot([x0, x1], [23.8, 23.8], color=BLK, lw=1.0)
        ax.plot([x0, x0], [22.8, 23.8], color=BLK, lw=1.0)
        ax.plot([x1, x1], [22.8, 23.8], color=BLK, lw=1.0)
        ax.text((x0 + x1) / 2.0, 24.9, lbl, ha="center", va="bottom",
                fontsize=8.0, fontweight="bold", color=BLK)

    bw = 8.4
    for idx, (nx, code, sub) in enumerate(nodes):
        is_final = (idx == len(nodes) - 1)
        is_f4 = (idx == len(nodes) - 2)
        ax.add_patch(FancyBboxPatch((nx - bw / 2, 9.2), bw, 4.8,
                                    boxstyle="round,pad=0.22",
                                    fc=BLK if is_final else (FILL if is_f4 else "#FFFFFF"),
                                    ec=BLK, lw=1.4 if is_final else 1.0, zorder=3))
        ax.text(nx, 11.6, code, ha="center", va="center",
                fontsize=8.0, fontweight="bold",
                color="#FFFFFF" if is_final else BLK, zorder=4)
        ax.text(nx, 7.6, sub, ha="center", va="top", fontsize=7.1, color=DGR, linespacing=1.15)
        if idx < len(nodes) - 1:
            ax.annotate("", xy=(nodes[idx + 1][0] - bw / 2 - 0.35, 11.6),
                        xytext=(nx + bw / 2 + 0.35, 11.6),
                        arrowprops=dict(arrowstyle="->", color=BLK, lw=1.1), zorder=2)

    ax.annotate("", xy=(xs[8], 14.5), xytext=(xs[4], 14.5),
                arrowprops=dict(arrowstyle="->", color=DGR, lw=1.0, ls="--",
                                connectionstyle="arc3,rad=-0.16"), zorder=2)
    ax.text((xs[4] + xs[8]) / 2.0, 19.6,
            "Narrow R11–R14S hit low-Re stall wall  ->  converge back to release-qualified FA-C (R15) line",
            ha="center", va="center", fontsize=7.6, color=DGR, style="italic",
            bbox=dict(boxstyle="square,pad=0.18", fc="#FFFFFF", ec="none"), zorder=5)

    fig.tight_layout(pad=0.15)
    fig.savefig(OUT / "timeline_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 2. V18_F5_CG_Rail_bw.png — R16-F5 Shared-Pin Balance & Rail Interface
# =========================================================================
def make_v18_f5():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.4, 6.2), gridspec_kw={"height_ratios": [1.0, 1.35]})

    # --- Top panel: Side Section with F5 forward shared-pin & 3-bulkhead shear box ---
    ax1.set_aspect("equal")
    fsx = [-326, -311, 210, 210, -311, -326]
    fsz = [-16, -6, -6, -26, -26, -21]
    ax1.add_patch(Polygon(np.c_[fsx, fsz], closed=True, fc=FILL, ec=BLK, lw=1.1, zorder=2))

    # Full F5 bulkhead stations: -311, -278, -194(DF), -175(F2), -166(DA), -37, 45.5, 124, 181
    for fx_pos in [-311, -278, -37, 45.5, 124, 181]:
        ax1.plot([fx_pos, fx_pos], [-26, -6], color=MGR, lw=0.8, zorder=3)
    # Highlight 3-bulkhead shear box (-194, -175, -166)
    for fx_pos in [-194, -175, -166]:
        ax1.plot([fx_pos, fx_pos], [-25, -7], color=BLK, lw=1.6, zorder=4)
    # BalanceBed (-259..-194, Z -25..-24)
    ax1.plot([-259, -194], [-24.5, -24.5], color=BLK, lw=1.4, zorder=4)
    # Ballast block (-238..-202, Z -24..-12)
    ax1.add_patch(patches.Rectangle((-238, -24), 36, 12, fc=FILL2, ec=BLK, lw=1.1, hatch="///", zorder=4))
    # Forward-shifted F5_HookBase & HookREF (-199..-165, Z -35..-26), shared-pin at (-182, -32)
    ax1.add_patch(patches.Rectangle((-200, -28), 36, 2, fc="#CCCCCC", ec=BLK, lw=0.9, zorder=4))
    ax1.add_patch(Polygon(np.c_[[-198, -166, -174, -190], [-28, -28, -35, -35]],
                          closed=True, fc="#FFFFFF", ec=BLK, lw=1.1, zorder=4))
    ax1.scatter([-182], [-32], color=BLK, s=24, zorder=6)
    # Ghost dashed outline of old F4 hook at X=+12
    ax1.add_patch(Polygon(np.c_[[-4, 28, 20, 4], [-26, -26, -35, -35]],
                          closed=True, fc="none", ec=MGR, lw=0.8, ls="--", zorder=3))
    ax1.annotate("", xy=(-163, -32), xytext=(-6, -32),
                 arrowprops=dict(arrowstyle="->", color=DGR, lw=0.9, ls="--"))
    ax1.text(-84, -36, "Hook shifted -194 mm (F4 -> F5)", ha="center", va="top", fontsize=7.8, color=DGR, style="italic")

    # Wing & CG
    wx, wz = ag03_profile(0, 0, chord=155, inc_deg=2.0)
    ax1.add_patch(Polygon(np.c_[wx, wz], closed=True, fc=FILL2, ec=BLK, lw=1.1, zorder=4))
    draw_cg_symbol(ax1, 38.0, 0.287, r=5.2, zorder=10)

    ax1.annotate("Ballast: 3.204 g\n(X = -220 mm)", xy=(-220, -12), xytext=(-262, 18),
                 fontsize=8.2, fontweight="bold", color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax1.annotate("3-Bulkhead Shear Box\nDF(-194) / F2(-175) / DA(-166)", xy=(-175, -6), xytext=(-142, 22),
                 fontsize=8.0, fontweight="bold", color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax1.annotate("Target CG: X = 38.0 mm\n(Unballasted incl. hook: 59.58 mm;\nTakeoff 41.51 g, -0.90 g vs F4)", xy=(38, 6), xytext=(95, 25),
                 fontsize=7.8, fontweight="bold", color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax1.annotate("Shared-Pin Hook\n(-182, 0, -32 mm)", xy=(-182, -35), xytext=(-250, -48),
                 fontsize=8.2, fontweight="bold", color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))

    ax1.set_title("(a) R16-F5 Longitudinal Balance & Forward 3-Bulkhead Shear Box (Datum: Wing Root LE, X = 0)",
                  loc="left", fontsize=9.8, fontweight="bold", pad=6)
    ax1.set_xlabel("X, aft from root LE (mm)", fontsize=9.0)
    ax1.set_ylabel("Z (mm)", fontsize=9.0)
    ax1.set_xlim(-340, 220)
    ax1.set_ylim(-58, 46)
    ax1.grid(True, color=LGR, lw=0.5, ls=":")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # --- Bottom panel: Shared-Pin Launch Rail Interface (delta = 8.1 deg) ---
    ax2.set_aspect("equal")
    delta = np.radians(8.1)
    cg_x, cg_z = 38.0, 0.287
    h_cg = 116.0

    def to_rail(xb, zb):
        dx = np.asarray(xb) - cg_x
        dz = np.asarray(zb) - cg_z
        s = dx * np.cos(delta) - dz * np.sin(delta)
        h = h_cg + dx * np.sin(delta) + dz * np.cos(delta)
        return s, h

    ax2.axhline(0, color=BLK, lw=1.8, zorder=2)
    ax2.fill_between([-420, 420], -18, 0, color=FILL, hatch="///", edgecolor=LGR, lw=0.3, zorder=1)
    ax2.text(390, 5, "Launch rail plane (h = 0)", ha="right", va="bottom", fontsize=8.2, color=DGR)

    fsx_full = [-326, -311, 200, 354.75, 354.75, 200, -311, -326]
    fsz_full = [-16, -6, -6, -3, -9, -26, -26, -21]
    sx, sh = to_rail(fsx_full, fsz_full)
    ax2.add_patch(Polygon(np.c_[sx, sh], closed=True, fc=FILL, ec=BLK, lw=1.0, zorder=3))
    bx_p, bh_p = to_rail([-238, -202, -202, -238], [-24, -24, -12, -12])
    ax2.add_patch(Polygon(np.c_[bx_p, bh_p], closed=True, fc=FILL2, ec=BLK, lw=0.8, zorder=4))
    wx_r, wh_r = to_rail(wx, wz)
    ax2.add_patch(Polygon(np.c_[wx_r, wh_r], closed=True, fc=FILL2, ec=BLK, lw=1.0, zorder=4))
    fx_r, fh_r = to_rail([295.75, 303.75, 351.75, 351.75], [2, 114, 114, 2])
    ax2.add_patch(Polygon(np.c_[fx_r, fh_r], closed=True, fc="#FFFFFF", ec=BLK, lw=1.0, zorder=3))
    draw_cg_symbol(ax2, 0, h_cg, r=6.5, zorder=10)

    # TWO shared-pin contact stations only
    sf, hf = to_rail(-182.0, -32.0)
    sr, hr = to_rail(126.0, -5.6653)
    for lbl, ps, ph, xoff in [
        ("Shared-Pin Support & Driver\n(-182, 0, -32 mm; s = -213.3)", sf, hf, -25),
        ("Lowered 4-Ply B4 Rear Shoes\n(+126, +/-160, -5.67 mm; s = +88.0)", sr, hr, 50),
    ]:
        ax2.plot([ps, ps], [0, ph], color=BLK, lw=1.5, zorder=5)
        ax2.scatter([ps], [ph], s=48, fc="#FFFFFF", ec=BLK, lw=1.6, zorder=7)
        ax2.annotate(lbl, xy=(ps, ph * 0.45), xytext=(ps + xoff, -34),
                     fontsize=8.1, color=BLK, ha="center", va="top",
                     arrowprops=dict(arrowstyle="->", color=DGR, lw=0.75))

    # Dimension callout for ds_contact = 301.22 mm and dh_norm = 69.47 / dh_vert = 72.80 mm
    ax2.annotate("", xy=(sf, 26), xytext=(sr, 26), arrowprops=dict(arrowstyle="<->", color=BLK, lw=0.9))
    ax2.text((sf + sr) / 2.0, 31, "ds_contact = 301.22 mm (>= 300)  |  dh_vert = 72.80 mm (<= 75)",
             ha="center", va="bottom", fontsize=8.0, fontweight="bold", color=BLK,
             bbox=dict(boxstyle="square,pad=0.15", fc="#FFFFFF", ec="none"))

    ax2.set_title("(b) R16-F5 Shared-Pin Launch Interface (PROVISIONAL — Independent Front Cradle Removed)",
                  loc="left", fontsize=9.8, fontweight="bold", pad=6)
    ax2.set_xlabel("Along-rail station, s (mm, aft from CG normal projection)", fontsize=9.0)
    ax2.set_ylabel("Normal height, h (mm)", fontsize=9.0)
    ax2.set_xlim(-410, 410)
    ax2.set_ylim(-70, 285)
    ax2.grid(True, color=LGR, lw=0.5, ls=":")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.9)
    fig.savefig(OUT / "V18_F5_CG_Rail_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 3. V23_F5_Rail_bw.png — 3,000 Paired MC (F vs F4 vs F5) + F5 Clearance Bar
# =========================================================================
def make_v23_f5():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 4.1), gridspec_kw={"width_ratios": [1.15, 1.0]})

    df_f = pd.read_csv(F4_ANA / "F_all.csv")
    df_f4 = pd.read_csv(F4_ANA / "F4_all.csv")
    df_f5 = pd.read_csv(F5_ANA / "F5_all.csv")

    xf = np.sort(df_f["scoreRail"].values)
    xf4 = np.sort(df_f4["scoreRail"].values)
    xf5 = np.sort(df_f5["scoreRail"].values)
    pct = 100.0 * np.arange(len(xf5), 0, -1) / len(xf5)

    ax1.plot(xf,  pct, color=MGR, lw=1.5, ls=":",  label="R16-F  (med 5.716, P10 4.869 m)")
    ax1.plot(xf4, pct, color=DGR, lw=1.7, ls="--", label="R16-F4 (med 5.518, P10 4.928 m)")
    ax1.plot(xf5, pct, color=BLK, lw=2.2, ls="-",  label="R16-F5 (med 5.539, P10 4.951 m)")
    ax1.axhline(90.0, color=MGR, lw=0.8, ls=":")
    ax1.text(3.05, 92.0, "P10 (90% exceedance)", fontsize=8.3, color=DGR)
    ax1.set_title("(a) Paired MC survival curve (3,000 samples, seed 16064)", loc="left", fontsize=9.8, fontweight="bold", pad=7)
    ax1.set_xlabel("Rail-referenced distance, scoreRail (m)", fontsize=9.2)
    ax1.set_ylabel("Conditional share reaching distance (%)", fontsize=9.2)
    ax1.set_xlim(2.95, 7.55)
    ax1.set_ylim(0, 104)
    ax1.grid(True, color=LGR, lw=0.6, ls=":")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", loc="lower left", fontsize=8.2)

    # Panel (b): F5 3,000-sample 180 ms multi-body unhook clearance risk (%)
    # Exact verified values from F5_clearance.csv & pin_datum_sensitivity_f5.csv
    cats = [
        ("Rear wheel / rail\n(rearDrop, finite)", 0.00, "#FFFFFF", " 0.00%"),
        ("Sled top deck\n(-12 mm below pin)",     2.20, "#E0E0E0", " 2.20% (66/3k)"),
        ("Pin flip + rebound\n(pinBellyFlipReb)",30.23, "#AAAAAA", " 30.23% (907/3k)"),
        ("Drop-only Datum A\n(Z=-32 top edge)",  31.07, "#777777", " 31.07% (HOLD)"),
        ("Drop-only Datum B\n(Z=-32 ctr, phi 8)",61.67, "#444444", " 61.67% (0 gap)"),
        ("Closed 12 mm U-slot\n(0.5 mm exit)",  100.00, "#111111", " 100% (JAM)"),
    ]
    labels = [c[0] for c in cats]
    vals = [c[1] for c in cats]
    cols = [c[2] for c in cats]
    tags = [c[3] for c in cats]
    ys = np.arange(len(cats))
    ax2.barh(ys, vals, height=0.58, color=cols, edgecolor=BLK, lw=0.9)
    ax2.set_yticks(ys)
    ax2.set_yticklabels(labels, fontsize=8.2)
    ax2.invert_yaxis()
    for y, v, tag in zip(ys, vals, tags):
        ax2.text(min(v + 1.5, 101.5), y, tag, va="center", ha="left",
                 fontsize=8.0, fontweight="bold" if v > 20 else "normal", color=BLK)
    ax2.set_xlim(0, 140)
    ax2.set_xlabel("Samples with clearance < 0 mm (%)", fontsize=9.2)
    ax2.set_title("(b) R16-F5 180 ms multi-body unhook screen (3,000 runs)", loc="left", fontsize=9.8, fontweight="bold", pad=7)
    ax2.grid(True, axis="x", color=LGR, lw=0.6, ls=":")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=1.1)
    fig.savefig(OUT / "V23_F5_Rail_bw.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_timeline()
    make_v18_f5()
    make_v23_f5()
    print("Generated all 3 R16-F5 monochrome figures in:", OUT)
