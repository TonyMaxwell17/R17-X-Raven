# -*- coding: utf-8 -*-
"""Generate 8 high-resolution monochrome engineering figures for
UNNC AERO1004 Group 04 — R17-1 -> R17-2 -> R17-3 -> R17-4 -> R17-X (Raven).

Key upgrades:
- Projector-legible large typography across all axes, ticks, legends & callouts.
- Explicit variable definitions and units on every axis.
- Exact 3D CAD point-cloud diagonal box packing (3,162 vertices strictly inside
  [24.4, 675.6] x [24.4, 675.6] x [24.4, 225.6] mm inside 700x700x250 mm box).
- Pure numeric intermediate naming (R17-1..R17-4) and R17-X (Raven) for final.
- Zero internal /100 heuristic scores.
"""
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.spatial.transform import Rotation as R
from scipy.spatial import ConvexHull
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Polygon, FancyBboxPatch

OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)

RECON = Path(r"C:\Users\18008\Desktop\Aerospace\Project\output\R17_Raven_Reconcile_20261226_221500")

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 11.0,
    "axes.titlesize": 12.5,
    "axes.labelsize": 11.5,
    "xtick.labelsize": 10.5,
    "ytick.labelsize": 10.5,
    "legend.fontsize": 10.0,
    "axes.edgecolor": "#111111",
    "axes.linewidth": 1.1,
    "xtick.color": "#111111",
    "ytick.color": "#111111",
    "text.color": "#111111",
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
})

INK = "#111111"
DARK = "#333333"
MID = "#666666"
LIGHT = "#BDBDBD"
PALE = "#EFEFEF"


def fig_timeline():
    fig, ax = plt.subplots(figsize=(12.4, 2.75), dpi=260)
    ax.set_xlim(0, 12.4)
    ax.set_ylim(0, 2.75)
    ax.axis("off")

    ax.add_patch(Rectangle((0.12, 0.20), 4.08, 2.38, fc="#F7F7F7", ec="#BBBBBB", lw=1.0, ls="--"))
    ax.text(2.16, 2.36, "PRE-RAVEN BASELINE (CONDENSED)", ha="center", va="center", fontsize=10.2, fontweight="bold", color=MID)
    ax.add_patch(Rectangle((4.35, 0.20), 7.93, 2.38, fc="#FFFFFF", ec=INK, lw=1.4))
    ax.text(8.32, 2.36, "R17 EVOLUTION: R17-1 -> R17-2 -> R17-3 -> R17-4 -> R17-X (RAVEN)", ha="center", va="center", fontsize=10.6, fontweight="bold", color=INK)

    nodes = [
        (0.82, "R4–R10FA", "Ballast & 2D\nairfoil screen", False),
        (2.16, "R11–R16F4", "High-AR stall\n-> 155 mm", False),
        (3.50, "R16-F5", "Shared-pin\n694 mm", False),
        (5.12, "R17-1", "840 mm box\nOCC film CG", True),
        (6.68, "R17-2", "Trim +1.0 deg\nHookShim", True),
        (8.24, "R17-3", "contact3\nShoe +4 mm", True),
        (9.80, "R17-4", "9/9 SU2 +2 deg\n3 bugs caught", True),
        (11.42, "R17-X", "FINAL RAVEN\n41.816 g", True),
    ]
    ax.plot([0.82, 11.42], [1.26, 1.26], color=INK, lw=1.6, zorder=1)

    for idx, (x, title, sub, is_r17) in enumerate(nodes):
        is_final = (idx == len(nodes) - 1)
        fc = INK if is_final else (PALE if is_r17 else "#FFFFFF")
        lw = 1.8 if is_final else (1.2 if is_r17 else 0.9)
        w = 1.32 if is_r17 else 1.18
        box = FancyBboxPatch((x - w/2, 0.48), w, 1.48, boxstyle="round,pad=0.04,rounding_size=0.07",
                             fc=fc, ec=INK, lw=lw, zorder=3)
        ax.add_patch(box)
        tc = "#FFFFFF" if is_final else INK
        sc = "#EAEAEA" if is_final else DARK
        ax.text(x, 1.56, title, ha="center", va="center", fontsize=10.5 if is_r17 else 9.6,
                fontweight="bold", color=tc, zorder=4)
        ax.text(x, 0.94, sub, ha="center", va="center", fontsize=8.8, color=sc, zorder=4, linespacing=1.18)

    fig.tight_layout(pad=0.08)
    fig.savefig(OUT / "raven_timeline_bw.png", dpi=260)
    plt.close(fig)


def fig_r1_r5_progression():
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.15), dpi=260)
    stages = ["F5\nBase", "R17-2", "R17-3", "R17-4\n(clean)", "R17-X\n(Final)"]
    x = np.arange(len(stages))

    # Panel A: Paired Range
    ax = axes[0]
    p10 = [3.851, 3.116, 3.781, 3.941, 3.957]
    p50 = [4.339, 4.410, 4.430, 4.424, 4.435]
    ax.plot(x, p50, marker="s", color=INK, lw=2.0, ms=7.5, label="Median P50")
    ax.plot(x, p10, marker="o", color=DARK, lw=1.8, ls="--", ms=7.5, mfc="#FFFFFF", mew=1.8, label="10th pct P10")
    ax.axhline(3.851, color=LIGHT, lw=1.0, ls=":")
    for xi, v10, v50 in zip(x, p10, p50):
        ax.text(xi, v50 + 0.065, f"{v50:.3f}", ha="center", va="bottom", fontsize=9.4, fontweight="bold",
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
        off = -0.15 if xi != 1 else -0.15
        ax.text(xi, v10 + off, f"{v10:.3f}", ha="center", va="top", fontsize=9.4, color=DARK,
                fontweight="bold" if xi == 4 else "normal",
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
    ax.set_xticks(x); ax.set_xticklabels(stages, fontsize=10.0, fontweight="bold")
    ax.set_ylim(2.75, 4.72)
    ax.set_ylabel("Touchdown Range R (m)", fontsize=11.0, fontweight="bold")
    ax.set_title("(a) 2,820-Sample Paired Range", fontsize=11.8, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.6, loc="lower right")
    ax.grid(axis="y", color="#E5E5E5", lw=0.7)

    # Panel B: Attitude Flags
    ax = axes[1]
    deep = [10, 364, 170, 71, 57]
    steep = [1312, 1522, 1088, 1507, 1298]
    w = 0.37
    ax.bar(x - w/2, deep, w, color=INK, label="Deep AoA (count)")
    ax.bar(x + w/2, [v/10.0 for v in steep], w, color="#FFFFFF", edgecolor=INK, lw=1.2, hatch="///", label="Steep touch (/10)")
    for xi, dv, sv in zip(x, deep, steep):
        ax.text(xi - w/2, dv + 10, f"{dv}", ha="center", va="bottom", fontsize=9.2, fontweight="bold")
        ax.text(xi + w/2, sv/10.0 + 10, f"{sv}", ha="center", va="bottom", fontsize=8.8, color=DARK)
    ax.set_xticks(x); ax.set_xticklabels(stages, fontsize=10.0, fontweight="bold")
    ax.set_ylim(0, 435)
    ax.set_ylabel("Flag Count (Deep; Steep / 10)", fontsize=11.0, fontweight="bold")
    ax.set_title("(b) Attitude & Touchdown Flags", fontsize=11.8, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="upper right")
    ax.grid(axis="y", color="#E5E5E5", lw=0.7)

    # Panel C: Release Clearance Flags
    ax = axes[2]
    h6 = [122, 213, 53, 13, 2]
    pin35 = [124, 54, 31, 8, 7]
    h9 = [23, 37, 2, 0, 0]
    w = 0.28
    ax.bar(x - w, h6, w, color=INK, label="Deck h6")
    ax.bar(x, pin35, w, color=MID, label="Pin 35 deg")
    ax.bar(x + w, h9, w, color="#FFFFFF", edgecolor=INK, lw=1.1, hatch="xxx", label="Deck h9")
    for xi, v6, vp, v9 in zip(x, h6, pin35, h9):
        dx6 = -0.05 if xi == 0 else 0.0
        dxp = 0.05 if xi == 0 else 0.0
        ax.text(xi - w + dx6, v6 + 5, str(v6), ha="center", va="bottom", fontsize=8.8, fontweight="bold")
        ax.text(xi + dxp, vp + 5, str(vp), ha="center", va="bottom", fontsize=8.8)
        ax.text(xi + w, v9 + 5, str(v9), ha="center", va="bottom", fontsize=8.8, color=DARK)
    ax.set_xticks(x); ax.set_xticklabels(stages, fontsize=10.0, fontweight="bold")
    ax.set_ylim(0, 255)
    ax.set_ylabel("Screening Flags (/ 2,820)", fontsize=11.0, fontweight="bold")
    ax.set_title("(c) Launcher Clearance Flags", fontsize=11.8, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="upper right")
    ax.grid(axis="y", color="#E5E5E5", lw=0.7)

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / "raven_r1_r5_progression_bw.png", dpi=260)
    plt.close(fig)


def fig_planform_compare():
    fig, ax = plt.subplots(figsize=(12.6, 4.45), dpi=260)
    ax.set_xlim(-620, 620)
    ax.set_ylim(-395, 415)
    ax.set_aspect("equal")

    w880 = [(-440, 0), (-165, 0), (165, 0), (440, 0), (440, 95), (165, 145), (-165, 145), (-440, 95)]
    ax.add_patch(Polygon(w880, closed=True, fc="none", ec=MID, lw=1.2, ls="--", label="880 mm exploratory (rejected: box & mass)"))

    wF5 = [(-347, 0), (347, 0), (347, 155), (-347, 155)]
    ax.add_patch(Polygon(wF5, closed=True, fc="none", ec=DARK, lw=1.4, ls=":", label="R16-F5 baseline (694 x 155 mm, AR = 4.48)"))

    wR17 = [(-420, 8), (-165, 8), (165, 8), (420, 8), (420, 113), (165, 158), (-165, 158), (-420, 113)]
    ax.add_patch(Polygon(wR17, closed=True, fc=PALE, ec=INK, lw=1.8, label="R17-X Raven (840 mm, 150->105, AR = 6.16)"))

    ax.add_patch(Rectangle((-9, -326), 18, 691.6, fc="#FFFFFF", ec=INK, lw=1.3))
    ax.add_patch(Rectangle((-140, 313.6), 280, 50, fc=PALE, ec=INK, lw=1.5))

    for sgn in (-1, 1):
        ax.add_patch(Rectangle((sgn*160 - 8, 116), 16, 18, fc=INK, ec=INK))
        ax.axvline(sgn*160, color=LIGHT, lw=0.8, ls="-.")

    # Rear roller callout cleanly in open lower-right area
    ax.text(245, 235, "Rear roller pads\nY = +/-160 mm\nR17-X Shoe X = 116..134",
            fontsize=9.6, fontweight="bold", color=INK, va="top", ha="left",
            bbox=dict(fc="#FFFFFF", ec="none", pad=1.5))
    ax.annotate("", xy=(166, 134), xytext=(240, 235), arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))

    # Nose hook & ballast callouts cleanly inside right margin
    ax.plot(0, -182, marker="^", ms=8.5, color=INK)
    ax.text(42, -182, "Shared-pin hook (-182 mm)\n+ 2 mm B2 HookShim", fontsize=9.4, va="center", fontweight="bold",
            bbox=dict(fc="#FFFFFF", ec="none", pad=1.0))
    ax.annotate("", xy=(10, -182), xytext=(38, -182), arrowprops=dict(arrowstyle="->", color=INK, lw=1.0))

    ax.plot(0, -248, marker="s", ms=7.5, color=INK, mfc="#FFFFFF", mew=1.6)
    ax.text(115, -268, "R17-X Ballast (-248 mm, 1.614 g)", fontsize=9.4, va="center",
            bbox=dict(fc="#FFFFFF", ec="none", pad=1.0))
    ax.annotate("", xy=(10, -248), xytext=(110, -265), arrowprops=dict(arrowstyle="->", color=INK, lw=1.0))

    # Dimension arrows with text strictly ABOVE the line (remember y is inverted: smaller X = higher up!)
    ax.annotate("", xy=(-420, -45), xytext=(420, -45), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.3))
    ax.text(0, -56, "R17-X Expanded Span b = 840 mm (Projected 838.86 mm)", ha="center", va="bottom",
            fontsize=10.0, fontweight="bold", bbox=dict(fc="#FFFFFF", ec="none", pad=1.5))

    ax.annotate("", xy=(-347, -112), xytext=(347, -112), arrowprops=dict(arrowstyle="<->", color=DARK, lw=1.1, ls=":"))
    ax.text(0, -123, "R16-F5 Span = 694 mm", ha="center", va="bottom",
            fontsize=9.5, color=DARK, bbox=dict(fc="#FFFFFF", ec="none", pad=1.5))

    ax.invert_yaxis()
    ax.set_xlabel("Spanwise Coordinate Y (mm, +starboard)", fontsize=11.2, fontweight="bold")
    ax.set_ylabel("Longitudinal X (mm, +aft)", fontsize=11.2, fontweight="bold")
    # Legend placed cleanly in open upper-left space (above left wing, zero overlap with tail!)
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor=LIGHT, fontsize=9.0, loc="upper left")
    ax.grid(color="#EFEFEF", lw=0.6)
    fig.tight_layout(pad=0.45)
    fig.savefig(OUT / "raven_planform_compare_bw.png", dpi=260)
    plt.close(fig)


def fig_su2_polar():
    fig, axes = plt.subplots(1, 3, figsize=(13.2, 4.05), dpi=260)
    aoa = np.array([-8, -4, 0, 2, 4, 6, 8, 10, 12], dtype=float)
    cl = np.array([-0.3965, -0.1203, 0.1569, 0.2919, 0.4223, 0.5465, 0.6624, 0.7664, 0.8565])
    cd_pres = np.array([0.08307, 0.03851, 0.02944, 0.03808, 0.05534, 0.08039, 0.11223, 0.15015, 0.19316])
    cd_tot = cd_pres + 0.01920
    cmy = np.array([0.04317, 0.00970, -0.01625, -0.02642, -0.03506, -0.04374, -0.05408, -0.06754, -0.08598])

    ax = axes[0]
    ax.plot(aoa, cl, "-o", color=INK, lw=2.0, ms=6.0, label="Lift CL (9/9 conv.)")
    ax.plot(aoa, cd_tot, "--s", color=DARK, lw=1.6, ms=5.5, mfc="#FFFFFF", mew=1.4, label="Drag CD (pres+BL)")
    ax.axhline(0, color=LIGHT, lw=0.9)
    ax.set_xlabel("Body Angle of Attack, AoA (deg)", fontsize=10.8, fontweight="bold")
    ax.set_ylabel("Force Coefficient, CL / CD (-)", fontsize=10.8, fontweight="bold")
    ax.set_title("(a) Direct 9-AoA SU2 Polar (it=+2 deg)", fontsize=11.5, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="upper left")
    ax.grid(color="#EAEAEA", lw=0.7)

    ax = axes[1]
    ax.plot(aoa, cmy, "-s", color=INK, lw=2.0, ms=6.0)
    ax.axhline(0, color=LIGHT, lw=1.0)
    ax.axvline(4.0, color=LIGHT, lw=0.9, ls=":")
    ax.annotate("Static margin SM = 7.22%\ndCMy / dit = -0.00749 /deg",
                xy=(4.0, -0.035), xytext=(-7.5, -0.080),
                fontsize=9.4, fontweight="bold", bbox=dict(fc="#FFFFFF", ec=INK, lw=0.9),
                arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))
    ax.set_xlabel("Body Angle of Attack, AoA (deg)", fontsize=10.8, fontweight="bold")
    ax.set_ylabel("Pitching Moment, CMy (-)", fontsize=10.8, fontweight="bold")
    ax.set_title("(b) Pitching Moment (1.2 mm Tail)", fontsize=11.5, fontweight="bold", pad=8)
    ax.grid(color="#EAEAEA", lw=0.7)

    ax = axes[2]
    cases = ["Nominal\n(L/D 5.640)", "+0.0015 CD\nPenalty", "+0.0030 CD\n(L/D 5.422)"]
    dp10 = [10.60, 7.83, 5.06]
    dp50 = [9.64, 7.31, 4.98]
    xi = np.arange(len(cases))
    w = 0.35
    ax.bar(xi - w/2, dp10, w, color=INK, label="dP10 vs F5 (cm)")
    ax.bar(xi + w/2, dp50, w, color="#FFFFFF", edgecolor=INK, lw=1.2, hatch="///", label="dP50 vs F5 (cm)")
    for i, (a, b) in enumerate(zip(dp10, dp50)):
        ax.text(i - w/2, a + 0.35, f"+{a:.2f}", ha="center", va="bottom", fontsize=9.4, fontweight="bold")
        ax.text(i + w/2, b + 0.35, f"+{b:.2f}", ha="center", va="bottom", fontsize=9.2)
    ax.axhline(0, color=INK, lw=1.0)
    ax.set_xticks(xi); ax.set_xticklabels(cases, fontsize=9.6, fontweight="bold")
    ax.set_ylim(0, 13.5)
    ax.set_ylabel("Range Gain vs R16-F5 (cm)", fontsize=10.8, fontweight="bold")
    ax.set_title("(c) SU2 Drag-Uncertainty Margin", fontsize=11.5, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.3, loc="upper right")
    ax.grid(axis="y", color="#EAEAEA", lw=0.7)

    fig.tight_layout(pad=0.95)
    fig.savefig(OUT / "raven_su2_polar_bw.png", dpi=260)
    plt.close(fig)


def fig_contact_struct():
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.15), dpi=260)

    ax = axes[0]
    dts = np.array([0.50, 0.25, 0.125, 0.0625])
    rigid = np.array([1.93, 3.69, 7.46, 15.41])
    k150 = np.array([2.40, 2.358, 2.279, 2.280])
    k50 = np.array([1.45, 1.426, 1.399, 1.410])
    k20 = np.array([0.96, 0.966, 0.986, 0.997])

    ax.plot(dts, rigid, "-^", color=INK, lw=2.0, ms=7.5, label="Rigid j/dt (diverges O(1/dt))")
    ax.plot(dts, k150, "--s", color=DARK, lw=1.7, ms=6.5, mfc="#FFFFFF", mew=1.5, label="Compliant k=150 N/mm (2.28 N)")
    ax.plot(dts, k50, "-o", color=MID, lw=1.7, ms=6.0, label="Compliant k=50 N/mm (1.41 N)")
    ax.plot(dts, k20, ":d", color=MID, lw=1.5, ms=5.5, label="Compliant k=20 N/mm (0.99 N)")
    ax.invert_xaxis()
    ax.set_xscale("log", base=2)
    ax.set_xticks(dts)
    ax.set_xticklabels(["0.50", "0.25", "0.125", "0.0625"], fontsize=10.2, fontweight="bold")
    ax.set_ylim(0, 17.8)
    ax.set_xlabel("Integration Time Step, dt (ms, finer ->)", fontsize=11.0, fontweight="bold")
    ax.set_ylabel("Single-Roller P95 Peak Force, F1 (N)", fontsize=11.0, fontweight="bold")
    ax.set_title("(a) Rigid Divergence vs Compliant Convergence", fontsize=11.8, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="upper left")
    ax.grid(color="#EAEAEA", lw=0.7)

    ax = axes[1]
    items = ["Shoe\nBearing", "Pad B2\nBending", "Rib04/05\nWeb", "Spar +\nDoubler", "Shoe-Pad\nGlue"]
    sf_r4 = [0.78, 0.60, 3.43, 3.24, 6.53]
    sf_r5 = [3.05, 3.91, 3.43, 3.24, 6.53]
    xi = np.arange(len(items))
    w = 0.36
    ax.bar(xi - w/2, sf_r4, w, color="#FFFFFF", edgecolor=INK, lw=1.2, hatch="///", label="R17-4 (2 failures < 1.0x)")
    ax.bar(xi + w/2, sf_r5, w, color=INK, label="R17-X (Birch cap + span grain)")
    ax.axhline(1.0, color=INK, lw=1.2, ls="--", label="SF = 1.0x failure limit")
    ax.axhline(3.0, color=MID, lw=1.1, ls=":", label="SF = 3.0x design target")
    for i, (v4, v5) in enumerate(zip(sf_r4, sf_r5)):
        ax.text(i - w/2, v4 + 0.16, f"{v4:.2f}x", ha="center", va="bottom", fontsize=9.0, color=DARK)
        lbl5 = "3.05x\n(6.1x)" if i == 0 else f"{v5:.2f}x"
        ax.text(i + w/2, v5 + 0.16, lbl5, ha="center", va="bottom", fontsize=9.0, fontweight="bold")
    ax.set_xticks(xi); ax.set_xticklabels(items, fontsize=10.0, fontweight="bold")
    ax.set_ylim(0, 8.2)
    ax.set_ylabel("Safety Factor SF at F_env = 6.30 N", fontsize=11.0, fontweight="bold")
    ax.set_title("(b) Local Contact Structural Closure (All SF >= 3.0x)", fontsize=11.8, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="upper left")
    ax.grid(axis="y", color="#EAEAEA", lw=0.7)

    fig.tight_layout(pad=0.95)
    fig.savefig(OUT / "raven_contact_struct_bw.png", dpi=260)
    plt.close(fig)


def fig_mass_bar():
    fig, axes = plt.subplots(1, 2, figsize=(13.2, 3.95), dpi=260, gridspec_kw={"width_ratios": [1.18, 1.0]})

    ax = axes[0]
    segs = [
        ("CAD Solids + Birch Caps", 22.478, INK, "#FFFFFF"),
        ("EasyCoat Film (OCC)", 14.544, MID, "#FFFFFF"),
        ("Hook / Glue / Mark", 3.180, LIGHT, INK),
        ("Ballast @ -248", 1.6145, "#FFFFFF", INK),
    ]
    left = 0.0
    for name, val, fc, tc in segs:
        ax.barh([0], [val], left=left, height=0.48, color=fc, edgecolor=INK, lw=1.2)
        if val > 3.0:
            ax.text(left + val/2, 0, f"{val:.2f} g\n({val/41.816*100:.1f}%)", ha="center", va="center",
                    fontsize=10.0, fontweight="bold", color=tc)
        left += val
    ax.annotate("Ballast: 1.6145 g\n@ X = -248 mm", xy=(41.0, 0.25), xytext=(32.0, 0.56),
                fontsize=9.8, fontweight="bold", arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))
    ax.annotate("Hook / Glue / Mark:\n3.180 g", xy=(38.6, -0.25), xytext=(28.0, -0.62),
                fontsize=9.8, arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))
    ax.set_xlim(0, 44.5)
    ax.set_ylim(-0.88, 0.90)
    ax.set_yticks([])
    ax.set_xlabel("Flying Mass m (g) — R17-X Total = 41.816 g (F5 = 41.510 g)", fontsize=10.8, fontweight="bold")
    ax.set_title("(a) Reconciled R17-X Flying Mass Breakdown", fontsize=11.6, fontweight="bold", pad=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.spines["left"].set_visible(False)

    ax = axes[1]
    cats = ["R17-4 Rib-Proxy\n(BUG)", "R17-4 OCC True\n(@ -220 mm)", "R17-X Final\n(@ -248 mm)"]
    bal = [1.131, 1.771, 1.614]
    tot = [41.149, 41.790, 41.812]
    xi = np.arange(len(cats))
    bars = ax.bar(xi, bal, 0.50, color=["#FFFFFF", MID, INK], edgecolor=INK, lw=1.2)
    bars[0].set_hatch("xxx")
    for i, (b, t) in enumerate(zip(bal, tot)):
        ax.text(i, b + 0.07, f"{b:.3f} g\n({t:.2f} g)", ha="center", va="bottom", fontsize=9.6, fontweight="bold")
    ax.annotate("+0.640 g missed\n(+4.14 mm CG drift!)", xy=(0.25, 1.13), xytext=(0.45, 2.28),
                fontsize=9.2, fontweight="bold", bbox=dict(fc="#FFFFFF", ec=INK, lw=0.9),
                arrowprops=dict(arrowstyle="->", color=INK, lw=1.1))
    ax.set_xticks(xi); ax.set_xticklabels(cats, fontsize=9.8, fontweight="bold")
    ax.set_ylim(0, 2.75)
    ax.set_ylabel("Required Nose Ballast, m_bal (g)", fontsize=10.8, fontweight="bold")
    ax.set_title("(b) Film-Centroid Audit & Forward Ballast Trade", fontsize=11.6, fontweight="bold", pad=8)
    ax.grid(axis="y", color="#EAEAEA", lw=0.7)

    fig.tight_layout(pad=0.95)
    fig.savefig(OUT / "raven_mass_bar_bw.png", dpi=260)
    plt.close(fig)


def fig_box_diagonal():
    """Plot the EXACT 3D CAD point cloud (3,162 vertices) in the recommended
    fixed-axis placement (roll -12.8 deg, pitch 0 deg, yaw +45 deg):
    652.68 x 652.69 x 192.38 mm, nominal wall clearance +23.66 mm,
    +/-0.5 deg: +11.37 mm, +/-1.0 deg: +7.69 mm (> 5 mm target) in pure B/W.
    """
    df = pd.read_csv(RECON / "03_CAD_R17_R4_1" / "sw_pts_raw.csv")
    xyz = df[["x", "y", "z"]].to_numpy(dtype=float)
    rot = R.from_euler("xyz", [-12.8, 0.0, 45.0], degrees=True)
    pr = rot.apply(xyz)
    mn0, mx0 = pr.min(axis=0), pr.max(axis=0)
    box = np.array([700.0, 700.0, 250.0])
    p3 = pr + (0.5 * box - 0.5 * (mn0 + mx0))
    mn, mx = p3.min(axis=0), p3.max(axis=0)
    clr = min(mn[0], mn[1], 700 - mx[0], 700 - mx[1])

    fig, ax = plt.subplots(figsize=(6.4, 6.0), dpi=260)

    ax.add_patch(Rectangle((0, 0), 700, 700, fc="#EFEFEF", ec=INK, lw=2.4, zorder=1))
    ax.add_patch(Rectangle((clr, clr), 700 - 2*clr, 700 - 2*clr, fc="#FFFFFF", ec=MID, lw=1.1, ls="--", zorder=2))
    ax.plot([0, 700], [0, 700], color="#DCDCDC", lw=0.9, ls=":", zorder=2)

    ids = df["id"].astype(str)
    groups = [
        ("Wing", ids.str.startswith(("Film", "WR_", "WL_", "Wing", "Joiner", "Doubler", "Pad", "Shoe")), PALE, INK, 1.3, 4),
        ("Tail", ids.str.startswith(("Stab", "Fin", "Tail", "Saddle")), "#E2E2E2", INK, 1.3, 5),
        ("Fuselage", ids.str.startswith(("Side", "Top", "Bottom", "Belly", "Frame", "Drive", "Balance", "Block", "Hook", "End", "Taper", "Nose", "Bow")), "#FFFFFF", INK, 1.2, 6),
    ]
    for gname, mask, fc, ec, lw, zo in groups:
        pts2d = p3[mask.to_numpy(), :2]
        if len(pts2d) >= 3:
            for pid in df.loc[mask, "id"].unique():
                sub = p3[(ids == pid).to_numpy(), :2]
                if len(sub) >= 3:
                    try:
                        hull = ConvexHull(sub)
                        poly = sub[hull.vertices]
                        ax.add_patch(Polygon(poly, closed=True, fc=fc, ec=ec, lw=0.55, alpha=0.92, zorder=zo))
                    except Exception:
                        pass

    ax.scatter(p3[:, 0], p3[:, 1], s=1.0, c=INK, alpha=0.30, zorder=7)

    ax.annotate("", xy=(0, 350), xytext=(clr, 350), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2), zorder=9)
    ax.annotate(f"+{clr:.1f} mm\ngap", xy=(clr/2, 350), xytext=(-72, 350), ha="center", va="center",
                fontsize=8.8, fontweight="bold", color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.9), zorder=10)

    ax.annotate("", xy=(700 - clr, 350), xytext=(700, 350), arrowprops=dict(arrowstyle="<->", color=INK, lw=1.2), zorder=9)
    ax.annotate(f"+{clr:.1f} mm\ngap", xy=(700 - clr/2, 350), xytext=(772, 350), ha="center", va="center",
                fontsize=8.8, fontweight="bold", color=INK,
                arrowprops=dict(arrowstyle="->", color=INK, lw=0.9), zorder=10)

    ax.text(350, 728, f"Shaded band = +{clr:.2f} mm min wall clearance (roll -12.8 deg, yaw +45 deg)",
            ha="center", va="center", fontsize=9.0, fontweight="bold", color=INK, zorder=10)

    ax.set_xlim(-118, 818); ax.set_ylim(-55, 765)
    ax.set_aspect("equal")
    ax.set_xticks([0, 100, 200, 300, 400, 500, 600, 700])
    ax.set_yticks([0, 100, 200, 300, 400, 500, 600, 700])
    ax.set_xlabel("Inspection Box X (mm)", fontsize=11.2, fontweight="bold")
    ax.set_ylabel("Inspection Box Y (mm)", fontsize=11.2, fontweight="bold")
    ax.set_title("R17-X Exact 3D Diagonal Fit (652.7 x 652.7 x 192.4 mm)", fontsize=11.5, fontweight="bold", pad=8)
    fig.tight_layout(pad=0.45)
    fig.savefig(OUT / "raven_box_diagonal_bw.png", dpi=260)
    plt.close(fig)


def fig_ranges_2820():
    """Pure B/W: (a) Exact V/work/results.csv Tail-Mass x Drag Sensitivity (95% CIs);
    (b) Final CAD 41.816 g vs F5 Paired 2,820-run Range & Deep-AoA Fact.
    """
    vwork = Path(r"C:\Users\18008\Documents\Codex\2026-12-27\ppt-pdr\work")
    df = pd.read_csv(vwork / "results.csv")
    d0 = df[df["drag"] == 0.0].sort_values("tail")
    d3 = df[df["drag"] > 0.0].sort_values("tail")

    fig, axes = plt.subplots(1, 2, figsize=(13.2, 4.05), dpi=260, gridspec_kw={"width_ratios": [1.30, 1.0]})

    ax = axes[0]
    x = d0["tail"].to_numpy()
    y0 = d0["dp10"].to_numpy()
    e0 = np.vstack([y0 - d0["low"].to_numpy(), d0["high"].to_numpy() - y0])
    y3 = d3["dp10"].to_numpy()
    e3 = np.vstack([y3 - d3["low"].to_numpy(), d3["high"].to_numpy() - y3])

    ax.axhline(0, color=INK, lw=1.2, ls="--")
    ax.errorbar(x - 0.006, y0, yerr=e0, fmt="-o", color=INK, lw=2.1, ms=7.2, capsize=4.5, elinewidth=1.4,
                label="Baseline drag (ΔCD = 0)")
    ax.errorbar(x + 0.006, y3, yerr=e3, fmt="--s", color=DARK, lw=1.8, ms=6.8, mfc="#FFFFFF", mew=1.7, capsize=4.5, elinewidth=1.3,
                label="Extra drag on Raven (ΔCD = +0.003)")
    for xi, v0, v3 in zip(x, y0, y3):
        ax.text(xi - 0.006, v0 + 1.55, f"+{v0:.2f}", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=INK,
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
        s3 = "+" if v3 >= 0 else ""
        ax.text(xi + 0.006, v3 - 2.15, f"{s3}{v3:.2f}", ha="center", va="top", fontsize=9.2, fontweight="bold", color=DARK,
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
    ax.axvspan(0.18, 0.32, color=PALE, alpha=0.75, zorder=0)
    ax.text(0.25, 11.6, "Re-audit zone\n(>= +0.20 g)", ha="center", va="top", fontsize=9.2, fontweight="bold", color=DARK)
    ax.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax.set_xticklabels(["0.00 g", "+0.10 g\n(target)", "+0.20 g\n(trigger)", "+0.30 g"], fontsize=9.8, fontweight="bold")
    ax.set_xlim(-0.04, 0.34); ax.set_ylim(-8.5, 13.5)
    ax.set_xlabel("Extra Tail Mass at x = +338 mm Before Rebalancing (g)", fontsize=10.5, fontweight="bold")
    ax.set_ylabel("P10 Difference: Raven - F5 (cm)", fontsize=10.5, fontweight="bold")
    ax.set_title("(a) Tail-Mass x Drag Sensitivity (95% Bootstrap CIs)", fontsize=11.4, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="lower left")
    ax.grid(color="#EAEAEA", lw=0.7)

    ax = axes[1]
    labels = ["R16-F5\n(41.510 g)", "R17-3\n(42.194 g)", "R17-4\n(41.790 g)", "R17-X Final\n(41.816 g)"]
    p10 = [3.851, 3.781, 3.941, 3.957]
    p50 = [4.339, 4.430, 4.424, 4.435]
    p90 = [4.822, 4.913, 4.860, 4.874]
    y = np.arange(len(labels))[::-1]
    ax.axvline(3.851, color=LIGHT, lw=1.1, ls="--")
    for yi, a, b, c, idx in zip(y, p10, p50, p90, range(len(labels))):
        lw = 2.6 if idx == 3 else 1.4
        ax.plot([a, c], [yi, yi], color=INK, lw=lw)
        ax.plot(a, yi, "o", color=INK, mfc="#FFFFFF", ms=7.5, mew=1.8)
        ax.plot(b, yi, "s", color=INK, ms=7.5)
        ax.plot(c, yi, "|", color=INK, ms=10.5, mew=1.8)
        ax.text(a - 0.03, yi, f"{a:.3f}", ha="right", va="center", fontsize=9.0, fontweight="bold" if idx == 3 else "normal",
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
        ax.text(b, yi + 0.24, f"{b:.3f}", ha="center", va="bottom", fontsize=9.0, fontweight="bold" if idx == 3 else "normal",
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
    ax.set_yticks(y); ax.set_yticklabels(labels, fontsize=9.6, fontweight="bold")
    ax.set_xlim(3.52, 5.04); ax.set_ylim(-0.6, len(labels) - 0.2)
    ax.set_xlabel("First-Contact Range R (m)  [o=P10, s=P50, |=P90]", fontsize=10.0, fontweight="bold")
    ax.set_title("(b) Paired 2,820-Run Progression (Clean Engine)", fontsize=11.4, fontweight="bold", pad=8)
    ax.grid(axis="x", color="#EFEFEF", lw=0.7)

    fig.tight_layout(pad=0.9)
    fig.savefig(OUT / "raven_ranges_2820_bw.png", dpi=260)
    plt.close(fig)


def fig_gantt_bw():
    """Pure B/W full-project Gantt fixing the old post-PDR R17 timing bug."""
    fig, ax = plt.subplots(figsize=(12.2, 4.25), dpi=260)
    tasks = [
        ("M1 Problem, Prior Art & DHF",         0.0, 1.8, "Member 1 / All",   True),
        ("M2 Plan, Risk & Belbin Contract",     0.5, 1.5, "Member 1",         True),
        ("Pre-Raven R4->R16-F5 Baseline",       1.2, 2.0, "All (Member 2)",   True),
        ("R17-1..4 -> R17-X Aero/6-DOF/CAD",    2.5, 2.3, "Member 2 / Member 5",    True),
        ("PDR Freeze & Submission (W15)",       4.6, 0.4, "All",          True),
        ("S2 PW1: 1:1 Gauge (G1-G8) & Coupons", 5.2, 1.0, "Member 2 / Member 5",    False),
        ("S2 PW2: Detail Design & CDR",         6.2, 1.1, "All",          False),
        ("S2 PW3: Laser Cut, Build & Balance",  7.3, 0.9, "Member 4 / Member 3", False),
        ("S2 PW3: Static Load & Flight Day",    8.2, 0.6, "All",          False),
        ("S2 PW3: Final Report & Reflections",  8.5, 0.7, "Member 1 / All",   False),
    ]
    y = np.arange(len(tasks))[::-1]
    for yi, (name, start, dur, owner, done) in zip(y, tasks):
        fc = INK if done else PALE
        ax.barh(yi, dur, left=start, height=0.58, color=fc, edgecolor=INK, lw=1.1)
        ax.text(start + dur + 0.12, yi, owner, va="center", ha="left", fontsize=9.8,
                fontweight="bold" if not done else "normal", color=INK)
    ax.axvline(5.0, color=INK, lw=1.6, ls="--")
    ax.text(5.0, len(tasks) - 0.12, "TODAY: Sem 1 W15 PDR", ha="center", va="bottom",
            fontsize=10.2, fontweight="bold", color=INK, bbox=dict(fc="#FFFFFF", ec=INK, lw=1.0, pad=2.5))
    for mx in [5.0, 7.2, 8.8]:
        ax.plot(mx, -0.58, marker="D", ms=8.0, color=INK, clip_on=False, zorder=6)
    ax.set_yticks(y); ax.set_yticklabels([t[0] for t in tasks], fontsize=10.2, fontweight="bold")
    ax.set_xlim(0, 10.6); ax.set_ylim(-0.6, len(tasks) - 0.1)
    ax.set_xticks([0, 1, 2, 3, 4, 5, 6.2, 7.3, 8.5, 9.2])
    ax.set_xticklabels(["W11", "W12", "W13", "W14", "W15", "PDR", "S2 PW1", "S2 PW2\n(CDR)", "S2 PW3\n(Build)", "Flight"], fontsize=9.6)
    ax.set_xlabel("Project Timeline (Black = Completed Sem 1; Shaded = Planned Sem 2)", fontsize=10.8, fontweight="bold")
    ax.grid(axis="x", color="#E5E5E5", lw=0.7)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.55)
    fig.savefig(OUT / "gantt_fixed_bw.png", dpi=260)
    plt.close(fig)


def fig_problem_r17x_bw():
    """Slide 5: Pure B/W functional problem decomposition populated with final locked R17-X (Raven) parameters."""
    fig, ax = plt.subplots(figsize=(12.4, 3.55), dpi=260)
    ax.set_xlim(0, 12.4); ax.set_ylim(0, 3.55); ax.axis("off")

    # Top objective box
    ax.add_patch(FancyBboxPatch((3.10, 2.68), 6.20, 0.72, boxstyle="round,pad=0.04,rounding_size=0.06",
                                fc=INK, ec=INK, lw=1.4))
    ax.text(6.20, 3.04, "OBJECTIVE: MAXIMISE INDOOR FIRST-TOUCHDOWN DISTANCE\n"
                        "(~4 m/s Rail Launch  |  700x700x250 mm Box  |  <= 100 RMB  |  Reusable)",
            ha="center", va="center", fontsize=9.8, fontweight="bold", color="#FFFFFF", linespacing=1.25)

    subs = [
        ("1. Launch Interface", "Shared-pin @ -182\n+ 2 mm HookShim\nShoe X116..134"),
        ("2. Low-Re Aero",      "Re 21k–45k (AG03_C085)\n150->105 mm chord\n-2 deg tip washout"),
        ("3. 6-DOF Dynamics",   "2,820 paired MC\nP10 3.957 / P50 4.435 m\nSM = 7.22%"),
        ("4. Mass & Balance",   "41.816 g (OCC exact)\nCG = 46.25 mm\n1.6145 g @ -248 mm"),
        ("5. Structure & Build","Local SF >= 3.05x\n5g wing SF = 2.71x\n82.5–91.5 RMB (M3)"),
    ]
    xs = [1.28, 3.74, 6.20, 8.66, 11.12]
    ax.plot([1.28, 11.12], [2.36, 2.36], color=INK, lw=1.2)
    ax.plot([6.20, 6.20], [2.68, 2.36], color=INK, lw=1.2)

    for cx, (title, body) in zip(xs, subs):
        ax.annotate("", xy=(cx, 1.98), xytext=(cx, 2.36), arrowprops=dict(arrowstyle="->", color=INK, lw=1.1))
        ax.add_patch(FancyBboxPatch((cx - 1.12, 0.68), 2.24, 1.28, boxstyle="round,pad=0.03,rounding_size=0.05",
                                    fc="#FFFFFF", ec=INK, lw=1.2))
        ax.add_patch(Rectangle((cx - 1.12, 1.62), 2.24, 0.34, fc=PALE, ec=INK, lw=0.9))
        ax.text(cx, 1.79, title, ha="center", va="center", fontsize=9.2, fontweight="bold", color=INK)
        ax.text(cx, 1.14, body, ha="center", va="center", fontsize=8.4, color=DARK, linespacing=1.28)

    ax.annotate("", xy=(1.28, 0.36), xytext=(11.12, 0.36),
                arrowprops=dict(arrowstyle="<->", color=MID, lw=1.0, ls="--"))
    ax.text(6.20, 0.14, "Coupled trade-offs: hook/shoe geometry <-> ballast mass <-> pitch inertia Iyy <-> low-Re margin <-> diagonal box clearance",
            ha="center", va="center", fontsize=8.8, style="italic", color=MID)

    fig.tight_layout(pad=0.08)
    fig.savefig(OUT / "problem_breakdown_r17x_bw.png", dpi=260)
    plt.close(fig)


if __name__ == "__main__":
    fig_timeline()
    fig_r1_r5_progression()
    fig_planform_compare()
    fig_su2_polar()
    fig_contact_struct()
    fig_mass_bar()
    fig_box_diagonal()
    fig_ranges_2820()
    fig_gantt_bw()
    fig_problem_r17x_bw()
    print("Generated 10 upgraded pure B/W monochrome figures in:", OUT)
