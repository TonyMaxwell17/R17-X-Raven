# -*- coding: utf-8 -*-
"""Generate 7 publication-grade monochrome engineering figures for R17-X (Raven) PDR:
  1. raven_timeline_bw.png          - Single timeline R4 -> R16-F4 -> R16-F5 -> R17-X (Raven)
  2. raven_planform_compare_bw.png  - Same-scale planform: F5 vs 880 Study vs R17-X (Raven)
  3. raven_arch_bw.png              - Modular architecture: retained nose + 840 wing + upswept boom + M3 tail
  4. raven_aero_bw.png              - 4 m/s SU2 2/4/6 deg points + F5 vs Raven lift/drag/LD delta
  5. raven_mass_bar_bw.png          - 4-segment mass bar (41.44 g) + proxy vs STEP CG ballast delta
  6. raven_box_diagonal_bw.png      - 700x700x250 mm diagonal packing schematic (24.4 / 10.1 / 4.4 mm)
  7. raven_ranges_bw.png            - Editable 3,000 paired equal-net-work range interval & tail-model sensitivity
"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Wedge
from pathlib import Path

OUT = Path(sys.argv[1])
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
FILL2 = "#E0E0E0"


# =========================================================================
# 1. raven_timeline_bw.png — R4 -> R16-F4 -> R16-F5 -> R17-X (Raven)
# =========================================================================
def make_timeline():
    fig, ax = plt.subplots(figsize=(12.4, 2.65))
    ax.axis("off")
    ax.set_xlim(0, 152)
    ax.set_ylim(0, 29)

    xs = [5.2, 16.0, 27.6, 38.8, 50.0, 61.6, 72.4, 83.6, 95.2, 106.2, 117.2, 128.4, 142.2]
    nodes = [
        (xs[0],  "R4",       "Twin-bay\n680x110",    "norm"),
        (xs[1],  "R10",      "Ballast opt.\n4.60 g", "norm"),
        (xs[2],  "R10R/D/E", "Release\ntransient",   "norm"),
        (xs[3],  "R10-S",    "6-airfoil\nXFOIL",     "norm"),
        (xs[4],  "R10-FA",   "3-DOF C\n(= R15)",     "norm"),
        (xs[5],  "R11",      "Tapered\nAR 7.67",     "norm"),
        (xs[6],  "R12",      "15 m try\nbent plate", "norm"),
        (xs[7],  "R13–14S",  "Stall wall\ncl > peak","norm"),
        (xs[8],  "R15->A/B", "Launcher\nre-base",    "norm"),
        (xs[9],  "R16-C–F",  "155 mm c\nstd hook",   "norm"),
        (xs[10], "R16-F4",   "Aero freeze\n(42.41 g)","mid"),
        (xs[11], "R16-F5",   "Shared-pin\n(41.51 g)","mid"),
        (xs[12], "R17-X\n(Raven)", "840 mm wing\n(41.44 g)", "final"),
    ]

    stages = [
        (1.0,  20.2, "STAGE 1: BASELINE"),
        (23.0, 54.6, "STAGE 2: RELEASE & AIRFOIL"),
        (57.2, 88.2, "STAGE 3: HIGH-AR & MASS"),
        (90.8, 132.8,"STAGE 4: R16 CONVERGENCE"),
        (135.5,149.2,"STAGE 5: RAVEN"),
    ]
    for x0, x1, lbl in stages:
        ax.plot([x0, x1], [24.2, 24.2], color=BLK, lw=1.0)
        ax.plot([x0, x0], [23.2, 24.2], color=BLK, lw=1.0)
        ax.plot([x1, x1], [23.2, 24.2], color=BLK, lw=1.0)
        ax.text((x0 + x1) / 2.0, 25.3, lbl, ha="center", va="bottom",
                fontsize=7.5, fontweight="bold", color=BLK)

    for idx, (nx, code, sub, kind) in enumerate(nodes):
        bw = 11.2 if kind == "final" else 8.2
        fc = BLK if kind == "final" else (FILL if kind == "mid" else "#FFFFFF")
        tc = "#FFFFFF" if kind == "final" else BLK
        ax.add_patch(FancyBboxPatch((nx - bw / 2, 9.2), bw, 5.2,
                                    boxstyle="round,pad=0.22", fc=fc, ec=BLK,
                                    lw=1.4 if kind == "final" else 1.0, zorder=3))
        ax.text(nx, 11.8, code, ha="center", va="center",
                fontsize=7.7 if kind == "final" else 7.9, fontweight="bold", color=tc, zorder=4)
        ax.text(nx, 7.6, sub, ha="center", va="top", fontsize=6.9, color=DGR, linespacing=1.15)
        if idx < len(nodes) - 1:
            bw_next = 11.2 if nodes[idx + 1][3] == "final" else 8.2
            ax.annotate("", xy=(nodes[idx + 1][0] - bw_next / 2 - 0.35, 11.8),
                        xytext=(nx + bw / 2 + 0.35, 11.8),
                        arrowprops=dict(arrowstyle="->", color=BLK, lw=1.1), zorder=2)

    ax.annotate("", xy=(xs[8], 14.9), xytext=(xs[4], 14.9),
                arrowprops=dict(arrowstyle="->", color=DGR, lw=1.0, ls="--",
                                connectionstyle="arc3,rad=-0.16"), zorder=2)
    ax.text((xs[4] + xs[8]) / 2.0, 20.0,
            "Narrow R11–R14S hit low-Re stall wall  ->  return to FA-C (R15) line  ->  R16-F4/F5  ->  R17-X (Raven)",
            ha="center", va="center", fontsize=7.4, color=DGR, style="italic",
            bbox=dict(boxstyle="square,pad=0.18", fc="#FFFFFF", ec="none"), zorder=5)

    # Note A840 as parallel study cleanly at bottom right
    ax.text(142.2, 1.8, "Note: A840 ran as parallel\nindependent study (not parent)",
            ha="center", va="center", fontsize=6.8, color=MGR, style="italic")

    fig.tight_layout(pad=0.15)
    fig.savefig(OUT / "raven_timeline_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 2. raven_planform_compare_bw.png — Same-Scale Planform Overlay/Side-by-Side
# =========================================================================
def make_planform_compare():
    fig, axes = plt.subplots(1, 3, figsize=(11.6, 4.6), sharey=True)

    configs = [
        ("R16-F5 (Baseline)\nSpan 694 mm | c = 155 const.", 694.0, 155.0, 155.0, 347.0, 0.0, 286.0, 52.0, 295.75, False),
        ("880 mm Exploratory Study\nSpan 880 mm | Box-sensitive", 880.0, 150.0, 100.0, 165.0, 8.0, 280.0, 50.0, 313.6, True),
        ("R17-X (Raven — Selected)\nSpan 840 mm | 150->105 @ Y165", 840.0, 150.0, 105.0, 165.0, 8.0, 280.0, 50.0, 313.6, False),
    ]

    for ax, (title, span, cr, ct, yk, xw, bht, cht, xht, is_dashed) in zip(axes, configs):
        ax.set_aspect("equal")
        hs = span / 2.0
        ls = "--" if is_dashed else "-"
        fc = "#FFFFFF" if is_dashed else FILL

        # Wing polygon (X aft, Y spanwise -> plot Y horizontal, -X vertical so nose points UP!)
        # Actually standard planform with nose LEFT (X horizontal, Y vertical) is super easy to read!
        # Let's plot Y horizontal (-460..+460) and X vertical (nose UP: -340 at top, +380 at bottom)!
        wy = [-hs, -yk, 0, yk, hs, hs, yk, 0, -yk, -hs]
        # Leading edge straight at xw; trailing edge tapers linearly from yk to hs
        wx = [xw, xw, xw, xw, xw, xw + ct, xw + cr, xw + cr, xw + cr, xw + ct]
        ax.add_patch(Polygon(np.c_[wy, wx], closed=True, fc=fc, ec=BLK, lw=1.3, ls=ls, zorder=3))

        # Spar line
        ax.plot([-hs, hs], [xw + 45, xw + 45], color=DGR, lw=0.9, ls=ls, zorder=4)
        # Fuselage
        fx = [-9, 9, 9, 3, -3, -9]
        fy = [-326, -326, 200, xht + cht, xht + cht, 200]
        ax.add_patch(Polygon(np.c_[fx, fy], closed=True, fc=FILL2, ec=BLK, lw=1.0, zorder=2))
        # Tailplane
        ax.add_patch(patches.Rectangle((-bht / 2, xht), bht, cht, fc=fc, ec=BLK, lw=1.1, ls=ls, zorder=3))

        # Reference lines: wing LE (xw) and Y = +/-160 mm rear roller pads
        ax.axhline(xw, color=MGR, lw=0.7, ls=":")
        for sy in (-160, 160):
            ax.axvline(sy, color=DGR, lw=0.8, ls="-.")
            ax.scatter([sy], [126.0], s=32, fc="#FFFFFF", ec=BLK, lw=1.4, zorder=6)

        ax.text(165, -260, "Y = +160\nroller", fontsize=7.3, color=DGR, ha="left")
        ax.text(-hs + 8, xw - 28, f"b = {int(span)} mm", fontsize=8.0, fontweight="bold", color=BLK, ha="left")

        ax.set_title(title, fontsize=9.2, fontweight="bold", color=BLK, pad=7)
        ax.set_xlim(-465, 465)
        ax.set_ylim(395, -350)  # nose up!
        ax.set_xlabel("Spanwise Y (mm)", fontsize=8.5)
        ax.grid(True, color=LGR, lw=0.4, ls=":")
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)

    axes[0].set_ylabel("Body X, aft from datum (mm)  [Nose Up]", fontsize=8.8)
    fig.tight_layout(pad=0.8)
    fig.savefig(OUT / "raven_planform_compare_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 3. raven_arch_bw.png — R17-X Modular Architecture (Retained vs New)
# =========================================================================
def make_arch():
    fig, ax = plt.subplots(figsize=(11.2, 4.1))
    ax.set_aspect("equal")
    ax.axis("off")

    # Side-view modular exploded schematic (X from -340 to +380)
    # 1. Retained F5 Forward Fuselage (-326 to +200, Z -26 to -6) — hatched light gray
    fsx = [-326, -311, 200, 200, -311, -326]
    fsz = [-16, -6, -6, -26, -26, -21]
    ax.add_patch(Polygon(np.c_[fsx, fsz], closed=True, fc=FILL2, ec=BLK, lw=1.2, hatch="///", zorder=2))
    # Shared-pin hook (-182, -32)
    ax.add_patch(Polygon(np.c_[[-198, -166, -174, -190], [-26, -26, -35, -35]],
                         closed=True, fc="#FFFFFF", ec=BLK, lw=1.1, zorder=4))
    ax.scatter([-182], [-32], color=BLK, s=26, zorder=6)

    # 2. NEW Upswept Continuous Rear Boom (X 200 -> 313.6 -> 365.6, Z -26 -> +4 -> +6)
    bx = [200, 313.6, 365.6, 365.6, 313.6, 200]
    bz = [-6, 12, 12, 6, 4, -26]
    ax.add_patch(Polygon(np.c_[bx, bz], closed=True, fc="#FFFFFF", ec=BLK, lw=1.5, zorder=3))

    # 3. NEW 840 mm Wing (lifted slightly +22 mm for clean exploded clarity)
    u = np.linspace(0, 1, 50)
    yt = 0.062 * 5.0 * (0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u**2 + 0.2843 * u**3 - 0.1015 * u**4)
    yc = 0.020 * 4.0 * u * (1.0 - u)
    wx = 8.0 + np.concatenate([u * 150.0, u[::-1] * 150.0])
    wz = 24.0 + np.concatenate([(yc + yt) * 150.0, (yc - yt)[::-1] * 150.0])
    ax.add_patch(Polygon(np.c_[wx, wz], closed=True, fc="#FFFFFF", ec=BLK, lw=1.5, zorder=4))
    # Tapered spar callout bar inside wing
    ax.add_patch(patches.Rectangle((53.0, 24.5), 4.0, 7.0, fc=BLK, ec=BLK, zorder=5))
    # Exploded drop lines from wing to fuselage
    ax.plot([8, 8], [-6, 22], color=MGR, ls=":", lw=0.9)
    ax.plot([158, 158], [-6, 22], color=MGR, ls=":", lw=0.9)

    # 4. NEW Light M3 NACA 0005 Tail (HT @ X313.6, Z14; VT height 94 mm)
    ax.add_patch(patches.Rectangle((313.6, 13.0), 50.0, 2.8, fc="#FFFFFF", ec=BLK, lw=1.4, zorder=4))
    vtx = [313.6, 323.6, 365.6, 365.6]
    vtz = [15.8, 109.8, 109.8, 15.8]
    ax.add_patch(Polygon(np.c_[vtx, vtz], closed=True, fc="#FFFFFF", ec=BLK, lw=1.4, zorder=3))

    # Callout annotations
    ax.annotate("RETAINED F5 Forward Box (22 parts)\nShared-pin hook (-182, 0, -32)\n3-frame shear box intact",
                xy=(-182, -32), xytext=(-225, -88), fontsize=8.3, color=DGR, ha="center",
                arrowprops=dict(arrowstyle="->", color=DGR, lw=0.9))
    ax.annotate("NEW 840 mm Tapered Wing (AG03_C085)\n24 ribs | B4 spar 7.07->4.34 mm | Rib05 6 mm slot\nP2 joiner -> Y36, B2 doubler -> Y195 | -2 deg outer washout",
                xy=(80, 37), xytext=(55, 92), fontsize=8.4, fontweight="bold", color=BLK, ha="center",
                arrowprops=dict(arrowstyle="->", color=BLK, lw=1.0))
    ax.annotate("NEW Upswept Boom\nX200 (-26) -> X313.6 (+4)\n280 mm tail arm | raised clearance",
                xy=(255, -8), xytext=(220, -82), fontsize=8.3, fontweight="bold", color=BLK, ha="center",
                arrowprops=dict(arrowstyle="->", color=BLK, lw=0.95))
    ax.annotate("NEW Light M3 Tail (NACA 0005)\nHT 280x50 (+0.50 deg, Z+14)\nVT 94 mm | flush B2 2x268 spar",
                xy=(366, 62), xytext=(465, 78), fontsize=8.3, fontweight="bold", color=BLK, ha="center",
                arrowprops=dict(arrowstyle="->", color=BLK, lw=0.95))

    # Legend box
    ax.add_patch(patches.Rectangle((-330, 82), 18, 10, fc=FILL2, ec=BLK, lw=1.0, hatch="///"))
    ax.text(-306, 87, "Retained from F5 (22 parts)", va="center", fontsize=8.2, color=DGR)
    ax.add_patch(patches.Rectangle((-330, 64), 18, 10, fc="#FFFFFF", ec=BLK, lw=1.4))
    ax.text(-306, 69, "New / updated in R17-X (56 parts)", va="center", fontsize=8.2, fontweight="bold", color=BLK)

    ax.set_xlim(-350, 565)
    ax.set_ylim(-115, 130)
    fig.tight_layout(pad=0.2)
    fig.savefig(OUT / "raven_arch_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 4. raven_aero_bw.png — 4 m/s SU2 2/4/6 deg Anchors + Lift/Drag Delta
# =========================================================================
def make_aero():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.6, 3.8), gridspec_kw={"width_ratios": [1.1, 1.0]})

    # Left: 3 newly computed SU2 SST+LM points (2, 4, 6 deg) with shifted wing root & HT +0.5 deg
    aoa = np.array([2.0, 4.0, 6.0])
    cl  = np.array([0.27647, 0.40629, 0.53021])
    cm  = np.array([-0.00923, -0.01980, -0.03003])

    ax1.plot(aoa, cl, "-o", color=BLK, lw=2.0, ms=6, mfc=BLK, label="CL (SU2 4 m/s, HT +0.5 deg)")
    ax1.set_xlabel("Body angle of attack (deg)", fontsize=9.2)
    ax1.set_ylabel("Lift coefficient, CL (-)", fontsize=9.2, color=BLK)
    ax1.set_xticks([2, 4, 6])
    ax1.set_ylim(0.18, 0.62)
    ax1.grid(True, color=LGR, lw=0.6, ls=":")
    ax1.spines["top"].set_visible(False)

    ax1r = ax1.twinx()
    ax1r.plot(aoa, cm, "--s", color=DGR, lw=1.6, ms=5.5, mfc="#FFFFFF", mew=1.3, label="Cm (ref X46.8, Z3.12)")
    ax1r.set_ylabel("Pitching moment, Cm (-)", fontsize=9.2, color=DGR)
    ax1r.set_ylim(-0.042, 0.005)
    ax1r.spines["top"].set_visible(False)

    ax1.annotate("Secant SM (2–6 deg)\n~ 8.43% (model-dep.)", xy=(4.0, 0.406), xytext=(2.2, 0.52),
                 fontsize=8.2, color=BLK, arrowprops=dict(arrowstyle="->", color=DGR, lw=0.8))
    ax1.set_title("(a) 3 new SU2 anchor points (4 m/s, shifted root)", loc="left", fontsize=9.6, fontweight="bold", pad=7)
    lines1, lab1 = ax1.get_legend_handles_labels()
    lines2, lab2 = ax1r.get_legend_handles_labels()
    ax1.legend(lines1 + lines2, lab1 + lab2, loc="lower right", frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=7.8)

    # Right: F5 -> Raven percentage change at 4 m/s, AoA 4 deg (single untrimmed point)
    metrics = ["CL\n(-0.29%)", "Wing Area S\n(+6.47%)", "Total Lift L\n(+6.16%)", "Total Drag D\n(+3.24%)", "L/D\n(+2.83%)"]
    vals    = [-0.29, 6.47, 6.16, 3.24, 2.83]
    cols    = ["#FFFFFF", "#CCCCCC", BLK, "#888888", "#444444"]
    xs = np.arange(len(metrics))
    ax2.bar(xs, vals, width=0.56, color=cols, edgecolor=BLK, lw=1.0)
    ax2.axhline(0, color=BLK, lw=0.9)
    for x, v in zip(xs, vals):
        ax2.text(x, v + (0.28 if v >= 0 else -0.58), f"{v:+.2f}%", ha="center", va="bottom" if v >= 0 else "top",
                 fontsize=8.3, fontweight="bold" if abs(v) > 5 else "normal", color=BLK)
    ax2.set_xticks(xs)
    ax2.set_xticklabels(["CL", "Area S", "Lift L", "Drag D", "L/D"], fontsize=8.8)
    ax2.set_ylabel("Change vs R16-F5 (%)", fontsize=9.2)
    ax2.set_ylim(-1.6, 8.2)
    ax2.set_title("(b) Single point (4 m/s, 4 deg): why lower CL gives more lift", loc="left", fontsize=9.6, fontweight="bold", pad=7)
    ax2.grid(True, axis="y", color=LGR, lw=0.6, ls=":")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / "raven_aero_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 5. raven_mass_bar_bw.png — 4-Segment Mass Bar & Proxy vs STEP CG Delta
# =========================================================================
def make_mass_bar():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.2, 3.85), gridspec_kw={"height_ratios": [1.0, 1.15]})

    # Top: 4-segment horizontal stacked mass bar (22.140 + 14.544 + 3.050 + 1.705 = 41.439 g)
    segs = [
        ("CAD Solids\n22.140 g", 22.140, "#E6E6E6", BLK),
        ("Film (60 gsm +5%)\n14.544 g", 14.544, "#BBBBBB", BLK),
        ("Hook+Glue+Mark\n3.050 g", 3.050, "#777777", "#FFFFFF"),
        ("Ballast\n1.705 g", 1.705, BLK, "#FFFFFF"),
    ]
    left = 0.0
    for lbl, w, fc, tc in segs:
        ax1.barh([0], [w], left=left, height=0.52, color=fc, edgecolor=BLK, lw=1.0)
        if w > 8:
            ax1.text(left + w / 2, 0, lbl, ha="center", va="center", fontsize=8.3, fontweight="bold", color=tc)
        left += w
    ax1.annotate("Hook 1.00 + Glue 2.01\n+ Mark 0.04 = 3.050 g", xy=(38.2, 0.26), xytext=(33.0, 0.62),
                 fontsize=7.8, color=BLK, ha="center", arrowprops=dict(arrowstyle="->", color=DGR, lw=0.8))
    ax1.annotate("Nose ballast\n1.705 g @ -240", xy=(40.6, -0.26), xytext=(38.8, -0.68),
                 fontsize=7.8, fontweight="bold", color=BLK, ha="center", arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax1.text(42.1, 0, "Total ~ 41.44 g\n(XCG = 46.5 mm)", va="center", ha="left", fontsize=8.8, fontweight="bold", color=BLK)
    ax1.set_xlim(0, 50.5)
    ax1.set_ylim(-0.95, 0.95)
    ax1.set_yticks([])
    ax1.set_xlabel("Estimated flying mass (g) — design estimates, not physical weighing", fontsize=8.8)
    ax1.set_title("(a) R17-X (Raven) four-segment mass breakdown (revised STEP film centroid)", loc="left", fontsize=9.6, fontweight="bold", pad=6)
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.spines["left"].set_visible(False)

    # Bottom: Proxy (rib mean) vs STEP area centroid ballast & CG sensitivity
    labels = ["Old rib-mean proxy\n(Film X = 68.83 mm)", "Revised STEP area centroid\n(Film X = 80.55 mm)", "If ballast sits @ -220 mm\n(BlockSPACE center)"]
    bals = [1.110, 1.705, 1.830]
    cols = ["#E6E6E6", BLK, "#888888"]
    ys = np.arange(len(labels))
    ax2.barh(ys, bals, height=0.52, color=cols, edgecolor=BLK, lw=1.0)
    for y, b in zip(ys, bals):
        note = "  (historical proxy — NOT final)" if y == 0 else ("  (+0.595 g delta -> XCG 46.5)" if y == 1 else "  (coordination required)")
        ax2.text(b + 0.04, y, f"{b:.3f} g{note}", va="center", ha="left", fontsize=8.2,
                 fontweight="bold" if y == 1 else "normal", color=BLK)
    ax2.set_yticks(ys)
    ax2.set_yticklabels(labels, fontsize=8.2)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 3.25)
    ax2.set_xlabel("Required nose ballast mass (g)", fontsize=8.8)
    ax2.set_title("(b) Hardware-model audit: film centroid & ballast-station sensitivity", loc="left", fontsize=9.6, fontweight="bold", pad=6)
    ax2.grid(True, axis="x", color=LGR, lw=0.6, ls=":")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.9)
    fig.savefig(OUT / "raven_mass_bar_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 6. raven_box_diagonal_bw.png — 700x700x250 mm Diagonal Packing Schematic
# =========================================================================
def make_box_diagonal():
    fig, ax = plt.subplots(figsize=(5.6, 5.2))
    ax.set_aspect("equal")

    # 700 x 700 mm box
    ax.add_patch(patches.Rectangle((-350, -350), 700, 700, fc="#FFFFFF", ec=BLK, lw=1.5, ls="--"))
    ax.plot([-350, 350], [-350, 350], color=LGR, lw=0.8, ls=":")

    # Draw R17-X rotated 45 deg so 838.86 mm span lies along the 989.95 mm diagonal!
    th = np.radians(45.0)
    def rot(x, y):
        return x * np.cos(th) - y * np.sin(th), x * np.sin(th) + y * np.cos(th)

    # Local coords: X = fuselage (-326..+365.6), Y = span (-419.43..+419.43)
    # Shift local X by -55 so the 838.86 mm wing fits strictly inside the 700x700 box with ~24.4 mm margin!
    sx, sy = -58.0, 0.0
    # Wing
    wy = np.array([-419.4, -165, 0, 165, 419.4, 419.4, 165, 0, -165, -419.4]) + sy
    wx = np.array([8, 8, 8, 8, 8, 113, 158, 158, 158, 113]) + sx
    rx, ry = rot(wx, wy)
    ax.add_patch(Polygon(np.c_[rx, ry], closed=True, fc=FILL2, ec=BLK, lw=1.2, zorder=3))
    # Fuselage
    fx = np.array([-326, 200, 365.6, 365.6, 200, -326]) + sx
    fy = np.array([9, 9, 3, -3, -9, -9]) + sy
    rfx, rfy = rot(fx, fy)
    ax.add_patch(Polygon(np.c_[rfx, rfy], closed=True, fc=BLK, ec=BLK, lw=0.9, zorder=4))
    # Tailplane
    tx = np.array([313.6, 363.6, 363.6, 313.6]) + sx
    ty = np.array([-140, -140, 140, 140]) + sy
    rtx, rty = rot(tx, ty)
    ax.add_patch(Polygon(np.c_[rtx, rty], closed=True, fc=FILL2, ec=BLK, lw=1.1, zorder=3))

    ax.text(0, 365, "700 x 700 x 250 mm Compliance Box (Diagonal = 989.95 mm)", ha="center", va="bottom",
            fontsize=8.5, fontweight="bold", color=BLK)
    ax.text(-335, -335, "Overall H = 144.50 mm\n(<= 250 mm; +105.5 mm)", ha="left", va="bottom",
            fontsize=8.0, color=DGR, bbox=dict(boxstyle="square,pad=0.2", fc="#FFFFFF", ec=LGR))
    ax.text(335, -335, "Diagonal clearance:\nNominal: 24.40 mm\n+/-0.5 deg: 10.10 mm\n+/-1.0 deg: 4.40 mm (<5 target)",
            ha="right", va="bottom", fontsize=7.8, color=BLK,
            bbox=dict(boxstyle="square,pad=0.25", fc="#FFFFFF", ec=BLK, lw=0.8))

    ax.set_xlim(-385, 385)
    ax.set_ylim(-385, 400)
    ax.set_xlabel("Box X (mm)", fontsize=8.8)
    ax.set_ylabel("Box Y (mm)", fontsize=8.8)
    ax.grid(True, color=LGR, lw=0.5, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.5)
    fig.savefig(OUT / "raven_box_diagonal_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 7. raven_ranges_bw.png — Editable 3,000 Paired Range Interval Sensitivity
# =========================================================================
def make_ranges():
    fig, ax = plt.subplots(figsize=(10.4, 3.9))

    rows = [
        ("R16-F5 (baseline)",                     3.854, 4.326, DGR, "--"),
        ("Raven (revised mass + report tail est.)",4.046, 4.583, BLK, "-"),
        ("Raven (3 new anchors + report tail est.)",3.640, 4.706, BLK, "-"),
        ("Raven (3 new anchors + SU2 tail slope)",2.982, 4.424, DGR, "-."),
        ("Raven (report tail est. + 1 g @ X350)", 3.549, 4.323, MGR, ":"),
    ]
    ys = np.arange(len(rows))
    for y, (lbl, p10, p50, col, ls) in zip(ys, rows):
        ax.plot([p10, p50], [y, y], color=col, lw=2.0, ls=ls, zorder=2)
        ax.scatter([p10], [y], s=58, fc="#FFFFFF", ec=BLK, lw=1.5, zorder=4)
        ax.scatter([p50], [y], s=58, marker="s", fc=BLK, ec=BLK, lw=1.2, zorder=4)
        ax.text(p10 - 0.055, y, f"{p10:.3f}", ha="right", va="center", fontsize=8.6, color=BLK)
        ax.text(p50 + 0.055, y, f"{p50:.3f}", ha="left", va="center", fontsize=8.6, fontweight="bold", color=BLK)

    # Legend
    ax.scatter([], [], s=52, fc="#FFFFFF", ec=BLK, lw=1.5, label="P10 (10th percentile)")
    ax.scatter([], [], s=52, marker="s", fc=BLK, ec=BLK, label="Median (P50)")
    ax.legend(loc="upper right", frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", ncol=2, fontsize=8.6)

    ax.set_yticks(ys)
    ax.set_yticklabels([r[0] for r in rows], fontsize=8.8, color=BLK)
    ax.invert_yaxis()
    ax.set_xlim(2.65, 5.10)
    ax.set_ylim(len(rows) - 0.4, -0.75)
    ax.set_xlabel("Horizontal distance from rail end to first touchdown (m)", fontsize=9.2)
    ax.set_title("Model Scenario Sensitivity — 3,000 Paired Runs (Equal Net Work, 0.50 m Stroke, Zero Cart-Mass Limit)",
                 loc="left", fontsize=9.6, fontweight="bold", pad=8)
    ax.grid(True, axis="x", color=LGR, lw=0.6, ls=":")
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    fig.tight_layout(pad=0.6)
    fig.savefig(OUT / "raven_ranges_bw.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_timeline()
    make_planform_compare()
    make_arch()
    make_aero()
    make_mass_bar()
    make_box_diagonal()
    make_ranges()
    print("Generated all 7 R17-X (Raven) monochrome figures in:", OUT)
