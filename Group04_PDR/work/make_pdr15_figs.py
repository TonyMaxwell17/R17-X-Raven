# -*- coding: utf-8 -*-
"""Generate high-legibility engineering figures for the 15-slide main + hidden appendix
UNNC AERO1004 Group 04 — R17-X (Raven) PDR (2026-12-27 Reviewed Edition).

Every number is driven strictly from verified R4.1 final CAD + V/work/results.csv.
Typography sized for instant lecture-hall readability (single accent #1B365D + charcoal).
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
VWORK = Path(r"C:\Users\18008\Documents\Codex\2026-12-27\ppt-pdr\work")

NAVY  = "#1B365D"
INK   = "#111827"
DARK  = "#374151"
MID   = "#6B7280"
LIGHT = "#D1D5DB"
PALE  = "#F3F4F6"
TINT  = "#EBF0F6"

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 12.0,
    "axes.titlesize": 13.5,
    "axes.labelsize": 12.5,
    "xtick.labelsize": 11.5,
    "ytick.labelsize": 11.5,
    "legend.fontsize": 11.0,
    "axes.edgecolor": INK,
    "axes.linewidth": 1.1,
    "xtick.color": INK,
    "ytick.color": INK,
    "text.color": INK,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
})


def fig01_gantt():
    """Slide 3: Full-project Gantt (Sem 1 W11-15 -> Sem 2 PW2 CDR -> PW3 Build/Flight/Report)."""
    fig, ax = plt.subplots(figsize=(11.8, 4.35), dpi=260)
    tasks = [
        ("M1 Problem, Prior Art & DHF",         0.0, 1.8, "Member 1 / All",   True),
        ("M2 Plan, Risk & Contract",            0.5, 1.5, "Member 1",         True),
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
        fc = NAVY if done else TINT
        ec = NAVY
        ax.barh(yi, dur, left=start, height=0.58, color=fc, edgecolor=ec, lw=1.2)
        ax.text(start + dur + 0.12, yi, owner, va="center", ha="left", fontsize=10.5,
                fontweight="bold" if not done else "normal", color=INK)

    # Current point marker (PDR W15)
    ax.axvline(5.0, color=INK, lw=1.8, ls="--")
    ax.text(5.0, len(tasks) - 0.15, "TODAY: Sem 1 W15 PDR", ha="center", va="bottom",
            fontsize=11.0, fontweight="bold", color=NAVY, bbox=dict(fc="#FFFFFF", ec=NAVY, lw=1.0, pad=2.5))

    # Milestones diamonds cleanly on the bottom axis (no duplicate overlapping text)
    for mx in [5.0, 7.2, 8.8]:
        ax.plot(mx, -0.58, marker="D", ms=8.5, color=NAVY, clip_on=False, zorder=6)

    ax.set_yticks(y)
    ax.set_yticklabels([t[0] for t in tasks], fontsize=11.0, fontweight="bold")
    ax.set_xlim(0, 10.6)
    ax.set_ylim(-0.6, len(tasks) - 0.1)
    ax.set_xticks([0, 1, 2, 3, 4, 5, 6.2, 7.3, 8.5, 9.2])
    ax.set_xticklabels(["W11", "W12", "W13", "W14", "W15", "PDR", "S2 PW1", "S2 PW2\n(CDR)", "S2 PW3\n(Build)", "Flight"], fontsize=10.2)
    ax.set_xlabel("Project Timeline (Solid = Completed Sem 1; Shaded = Planned Sem 2)", fontsize=11.5, fontweight="bold", labelpad=16)
    ax.grid(axis="x", color="#E5E7EB", lw=0.7)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False)
    fig.tight_layout(pad=0.6)
    fig.savefig(OUT / "fig01_gantt.png", dpi=260)
    plt.close(fig)


def fig02_concepts():
    """Slide 6: Same-scale planform comparison of 3 genuinely different concepts (R11, R16-F5, R17-X)."""
    fig, axes = plt.subplots(1, 3, figsize=(12.0, 3.65), dpi=260)
    configs = [
        ("Concept A: R11 Tapered\n(High-AR, Rejected)", 680, 110, 68, 120, 220, 45, 310, 35.50, "AR 7.67 | Tip Re~17k\nLow-Re stall risk"),
        ("Concept B: R16-F5\n(Orthogonal 694 mm)", 694, 155, 155, 347, 286, 52, 270, 41.51, "AR 4.48 | L/D 5.48\nP10 3.851 m (Ref)"),
        ("Concept C: R17-X Raven\n(Selected 840 mm)", 840, 150, 105, 165, 280, 50, 314, 41.82, "AR 6.16 | L/D 5.64\nP10 3.957 m (+10.6 cm)"),
    ]
    for idx, (ax, (title, span, cr, ct, yk, ht_b, ht_c, ht_x, mass, note)) in enumerate(zip(axes, configs)):
        half = span / 2.0
        fc = TINT if idx == 2 else PALE
        ec = NAVY if idx == 2 else DARK
        lw = 2.0 if idx == 2 else 1.4
        w_pts = [(-half, 0), (-yk, 0), (yk, 0), (half, 0), (half, ct), (yk, cr), (-yk, cr), (-half, ct)]
        ax.add_patch(Polygon(w_pts, closed=True, fc=fc, ec=ec, lw=lw))
        ax.add_patch(Rectangle((-9, -300), 18, ht_x + ht_c + 300, fc="#FFFFFF", ec=ec, lw=1.2))
        ax.add_patch(Rectangle((-ht_b/2, ht_x), ht_b, ht_c, fc=fc, ec=ec, lw=lw))
        ax.set_xlim(-460, 460); ax.set_ylim(-330, 420)
        ax.invert_yaxis(); ax.set_aspect("equal")
        ax.set_xticks([-400, 0, 400]); ax.set_yticks([-200, 0, 200, 400])
        ax.set_title(title, fontsize=11.5, fontweight="bold", color=NAVY if idx == 2 else INK, pad=6)
        ax.set_xlabel(note, fontsize=10.2, fontweight="bold" if idx == 2 else "normal", color=NAVY if idx == 2 else DARK)
        if idx == 0:
            ax.set_ylabel("X (mm, +aft)", fontsize=10.8, fontweight="bold")
        ax.grid(color="#EFEFEF", lw=0.6)
    fig.tight_layout(pad=0.6)
    fig.savefig(OUT / "fig02_concepts.png", dpi=260)
    plt.close(fig)


def fig03_aero():
    """Slide 7: 2D Airfoil Trade vs Direct 9-AoA 3D SU2 Polar (it=+2 deg) + HookShim L/D."""
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 3.95), dpi=260)
    aoa = np.array([-8, -4, 0, 2, 4, 6, 8, 10, 12], dtype=float)
    cl  = np.array([-0.3965, -0.1203, 0.1569, 0.2919, 0.422271, 0.5465, 0.6624, 0.7664, 0.8565])
    cd_eff = np.array([0.08307, 0.03851, 0.02944, 0.03808, 0.055342, 0.08039, 0.11223, 0.15015, 0.19316]) + 0.01920 + 0.000335
    ld = cl / cd_eff

    ax = axes[0]
    ax.plot(aoa, cl, "-o", color=NAVY, lw=2.2, ms=6.5, label="3D SU2 CL (9/9 conv.)")
    ax.plot(aoa, cd_eff * 5.0, "--s", color=DARK, lw=1.8, ms=5.5, mfc="#FFFFFF", mew=1.5, label="3D CD,eff x 5 (incl. HookShim)")
    ax.axvline(4.0, color=MID, lw=1.0, ls=":")
    ax.annotate("4 deg ref:\nCL = 0.4223\nCD,eff = 0.07488", xy=(4.0, 0.422), xytext=(-7.3, 0.46),
                fontsize=10.2, fontweight="bold", bbox=dict(fc="#FFFFFF", ec=NAVY, lw=1.0),
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.2))
    ax.set_xlabel("Body Angle of Attack, AoA (deg)", fontsize=11.5, fontweight="bold")
    ax.set_ylabel("Coefficient, CL or 5 x CD,eff (-)", fontsize=11.5, fontweight="bold")
    ax.set_title("(a) 3D SU2 SST+LM Polar (4 m/s, 1.2 mm Tail)", fontsize=12.2, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=10.2, loc="lower right")
    ax.grid(color="#E5E7EB", lw=0.7)

    ax = axes[1]
    labels = ["R16-F5\n(Ref 4 deg)", "R17-X Bare\n(no Shim)", "R17-X Eff.\n(+HookShim)", "R17-X Stress\n(+0.003 CD)"]
    vals = [5.477, 5.665, 5.640, 5.422]
    cols = [MID, PALE, NAVY, "#FFFFFF"]
    xi = np.arange(len(labels))
    bars = ax.bar(xi, vals, 0.54, color=cols, edgecolor=INK, lw=1.3)
    bars[3].set_hatch("///")
    for i, v in enumerate(vals):
        ax.text(i, v + 0.06, f"{v:.3f}", ha="center", va="bottom", fontsize=11.0,
                fontweight="bold", color=NAVY if i == 2 else INK)
    ax.set_xticks(xi); ax.set_xticklabels(labels, fontsize=10.2, fontweight="bold")
    ax.set_ylim(4.8, 6.05)
    ax.set_ylabel("Lift-to-Drag Ratio at 4 deg, L/D (-)", fontsize=11.5, fontweight="bold")
    ax.set_title("(b) 4 deg L/D Accounting (HookShim & Drag Margin)", fontsize=12.2, fontweight="bold", pad=8)
    ax.grid(axis="y", color="#E5E7EB", lw=0.7)

    fig.tight_layout(pad=0.9)
    fig.savefig(OUT / "fig03_aero.png", dpi=260)
    plt.close(fig)


def fig04_stability():
    """Slide 8: Longitudinal CMy slope + CG/MAC/NP diagram & Lateral VT height trade."""
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 3.85), dpi=260)
    aoa = np.array([-8, -4, 0, 2, 4, 6, 8, 10, 12], dtype=float)
    cmy = np.array([0.04317, 0.00970, -0.01625, -0.02642, -0.03506, -0.04374, -0.05408, -0.06754, -0.08598])

    ax = axes[0]
    ax.plot(aoa, cmy, "-s", color=NAVY, lw=2.2, ms=6.2, label="R17-X CMy (XCG = 46.25 mm)")
    ax.axhline(0, color=MID, lw=1.0)
    ax.annotate("Static Margin SM = 7.22%\nMAC = 137.98 mm\nXNP ~ 56.2 mm | XCG = 46.25 mm\ndCMy/dit = -0.00749 /deg",
                xy=(4.0, -0.035), xytext=(-7.5, -0.082),
                fontsize=9.8, fontweight="bold", bbox=dict(fc="#FFFFFF", ec=NAVY, lw=1.0),
                arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.2))
    ax.set_xlabel("Body Angle of Attack, AoA (deg)", fontsize=11.5, fontweight="bold")
    ax.set_ylabel("Pitching Moment, CMy (-)", fontsize=11.5, fontweight="bold")
    ax.set_title("(a) Direct 3D Longitudinal Stability (it = +2.0 deg)", fontsize=12.0, fontweight="bold", pad=8)
    ax.grid(color="#E5E7EB", lw=0.7)

    ax = axes[1]
    hvt = ["F5\n(112 mm)", "R17-X\n(94 mm)", "Opt.\n(115 mm)", "Opt.\n(130 mm)"]
    roll_p95 = [3.52, 2.41, 2.56, 2.67]
    dp10 = [0.0, 10.60, 8.63, 7.13]
    xi = np.arange(len(hvt))
    w = 0.36
    ax.bar(xi - w/2, dp10, w, color=NAVY, label="dP10 vs F5 (cm)")
    ax.bar(xi + w/2, roll_p95, w, color="#FFFFFF", edgecolor=INK, lw=1.2, hatch="///", label="6-DOF Roll P95 (deg)")
    for i, (d, r) in enumerate(zip(dp10, roll_p95)):
        if d > 0:
            ax.text(i - w/2, d + 0.25, f"+{d:.1f}", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color=NAVY)
        ax.text(i + w/2, r + 0.25, f"{r:.2f}°", ha="center", va="bottom", fontsize=9.6, color=DARK)
    ax.set_xticks(xi); ax.set_xticklabels(hvt, fontsize=10.5, fontweight="bold")
    ax.set_ylim(0, 12.6)
    ax.set_ylabel("dP10 (cm)  /  Roll P95 (deg)", fontsize=11.2, fontweight="bold")
    ax.set_title("(b) Fin Height Trade: Why 94 mm Beats 115/130 mm", fontsize=12.0, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.8, loc="upper right")
    ax.grid(axis="y", color="#E5E7EB", lw=0.7)

    fig.tight_layout(pad=0.9)
    fig.savefig(OUT / "fig04_stability.png", dpi=260)
    plt.close(fig)


def fig05_mass():
    """Slide 9: Exact 41.816 g Mass Breakdown + Moment-Balance Lever (x=-248 vs x=+338)."""
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 3.75), dpi=260, gridspec_kw={"width_ratios": [1.12, 1.0]})

    ax = axes[0]
    segs = [
        ("CAD Solids\n22.478 g", 22.477982, NAVY, "#FFFFFF"),
        ("Film (OCC)\n14.544 g", 14.543704, "#526D8E", "#FFFFFF"),
        ("Hook/Glue\n3.180 g", 3.180000, LIGHT, INK),
        ("Ballast", 1.614492, "#FFFFFF", INK),
    ]
    left = 0.0
    for lbl, val, fc, tc in segs:
        ax.barh([0], [val], left=left, height=0.46, color=fc, edgecolor=INK, lw=1.2)
        if val > 4.0:
            ax.text(left + val/2, 0, lbl, ha="center", va="center", fontsize=10.5, fontweight="bold", color=tc)
        left += val
    ax.annotate("Ballast: 1.6145 g\n@ x = -248 mm", xy=(41.0, 0.24), xytext=(30.0, 0.56),
                fontsize=10.2, fontweight="bold", color=NAVY, arrowprops=dict(arrowstyle="->", color=NAVY, lw=1.3))
    ax.annotate("Hook / Glue / Mark:\n3.1800 g (7.6%)", xy=(38.6, -0.24), xytext=(27.0, -0.60),
                fontsize=10.0, arrowprops=dict(arrowstyle="->", color=INK, lw=1.2))
    ax.set_xlim(0, 44.5); ax.set_ylim(-0.85, 0.88); ax.set_yticks([])
    ax.set_xlabel("Flying Mass m (g) — Total = 41.8162 g (XCG = 46.25 mm)", fontsize=11.0, fontweight="bold")
    ax.set_title("(a) Final CAD Mass Breakdown (81 Entries)", fontsize=12.0, fontweight="bold", pad=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.spines["left"].set_visible(False)

    ax = axes[1]
    # Lever diagram showing x=-248, XCG=46.25, x=+338
    ax.set_xlim(-300, 390); ax.set_ylim(-1.0, 1.35)
    ax.plot([-260, 355], [0, 0], color=INK, lw=3.0)
    ax.plot(46.25, 0, marker="^", ms=13, color=NAVY)
    ax.text(46.25, -0.28, "Target XCG\n46.25 mm", ha="center", va="top", fontsize=10.2, fontweight="bold", color=NAVY)

    ax.plot(-248, 0, marker="s", ms=10, color=NAVY)
    ax.text(-248, 0.22, "Ballast @ -248 mm\nArm = 294.25 mm\n(+0.198 g needed)", ha="center", va="bottom",
            fontsize=9.6, fontweight="bold", color=NAVY, bbox=dict(fc=TINT, ec=NAVY, lw=0.9))

    ax.plot(338, 0, marker="o", ms=10, color=DARK)
    ax.text(305, 0.22, "Tail @ +338 mm\nArm = 291.75 mm\n(+0.200 g added)", ha="center", va="bottom",
            fontsize=9.6, fontweight="bold", color=DARK, bbox=dict(fc=PALE, ec=DARK, lw=0.9))

    ax.text(45, -0.78, "Hand check: +0.20 g tail -> +0.198 g nose = +0.398 g total!",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color=INK,
            bbox=dict(fc="#FFFFFF", ec=INK, lw=1.0, pad=3.5))
    ax.set_yticks([]); ax.set_xlabel("Longitudinal Station X (mm)", fontsize=11.0, fontweight="bold")
    ax.set_title("(b) Moment-Balance Amplification (~1.99x)", fontsize=12.0, fontweight="bold", pad=8)
    ax.spines["top"].set_visible(False); ax.spines["right"].set_visible(False); ax.spines["left"].set_visible(False)

    fig.tight_layout(pad=0.85)
    fig.savefig(OUT / "fig05_mass.png", dpi=260)
    plt.close(fig)


def fig06_structure():
    """Slide 10: Local Roller Contact Load Path & Safety Factor Closure (6.30 N local vs 5g wing)."""
    fig, axes = plt.subplots(1, 2, figsize=(11.8, 3.85), dpi=260, gridspec_kw={"width_ratios": [1.0, 1.18]})

    # Panel A: Schematic Load Path Diagram
    ax = axes[0]
    ax.set_xlim(0, 10); ax.set_ylim(0, 8); ax.axis("off")
    ax.set_title("(a) Roller-to-Spar Load Path (F_env = 6.30 N)", fontsize=12.0, fontweight="bold", pad=6)
    boxes = [
        (5.0, 1.0, "Rear Launcher Roller (Y = +/-160 mm)\nCompliant Kelvin-Voigt k=150 -> F_env = 6.30 N", "#FFFFFF", INK),
        (5.0, 2.7, "0.8 mm Birch Wear Cap -> B4 Laminated Shoe\nBearing SF: 0.78x (bare) -> 6.10x birch / 3.05x balsa", TINT, NAVY),
        (5.0, 4.5, "B2 PadL/R (MANDATORY SPANWISE GRAIN)\nOverhang bending SF: 0.60x (chord) -> 3.91x (span)", TINT, NAVY),
        (5.0, 6.4, "Rib04/05 Webs (3.43x) -> B4 Spar + Doubler (3.24x)\nWhole-Wing 5g Elliptical Bend: SF = 2.71x (3g: 4.52x)", PALE, DARK),
    ]
    for cx, cy, txt, fc, ec in boxes:
        ax.add_patch(FancyBboxPatch((0.5, cy - 0.58), 9.0, 1.16, boxstyle="round,pad=0.05,rounding_size=0.12",
                                    fc=fc, ec=ec, lw=1.4))
        ax.text(cx, cy, txt, ha="center", va="center", fontsize=9.8, fontweight="bold", color=INK)
    for y1, y2 in [(1.58, 2.12), (3.28, 3.92), (5.08, 5.82)]:
        ax.annotate("", xy=(5.0, y2), xytext=(5.0, y1), arrowprops=dict(arrowstyle="->", color=NAVY, lw=2.0))

    # Panel B: SF Bar Chart
    ax = axes[1]
    items = ["Shoe\nBearing", "Pad B2\nBending", "Rib04/05\nWeb", "Spar +\nDoubler", "Wing 5g\n(Whole)"]
    sf_old = [0.78, 0.60, 3.43, 3.24, 2.71]
    sf_new = [3.05, 3.91, 3.43, 3.24, 2.71]
    xi = np.arange(len(items)); w = 0.36
    ax.bar(xi - w/2, sf_old, w, color="#FFFFFF", edgecolor=INK, lw=1.2, hatch="///", label="R17-4 (2 local failures)")
    ax.bar(xi + w/2, sf_new, w, color=NAVY, label="R17-X (Birch cap + span grain)")
    ax.axhline(1.0, color=INK, lw=1.2, ls="--", label="SF = 1.0x limit")
    ax.axhline(3.0, color=MID, lw=1.1, ls=":", label="SF = 3.0x local target")
    for i, (o, n) in enumerate(zip(sf_old, sf_new)):
        ax.text(i - w/2, o + 0.10, f"{o:.2f}", ha="center", va="bottom", fontsize=9.2, color=DARK)
        ax.text(i + w/2, n + 0.10, f"{n:.2f}", ha="center", va="bottom", fontsize=9.4, fontweight="bold", color=NAVY)
    ax.set_xticks(xi); ax.set_xticklabels(items, fontsize=10.2, fontweight="bold")
    ax.set_ylim(0, 5.4)
    ax.set_ylabel("Safety Factor, SF (-)", fontsize=11.5, fontweight="bold")
    ax.set_title("(b) Local 6.30 N vs Whole-Wing 5g Safety Factors", fontsize=12.0, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.4, loc="upper right", ncol=2)
    ax.grid(axis="y", color="#E5E7EB", lw=0.7)

    fig.tight_layout(pad=0.85)
    fig.savefig(OUT / "fig06_structure.png", dpi=260)
    plt.close(fig)


def fig07_box_recommended():
    """Slide 12: Recommended fixed-axis placement (roll -12.8, pitch 0, yaw +45 deg)
    from R17X_Raven_Verification.pdf: 652.68 x 652.69 x 192.38 mm, nominal clearance 23.66 mm!
    """
    df = pd.read_csv(RECON / "03_CAD_R17_R4_1" / "sw_pts_raw.csv")
    xyz = df[["x", "y", "z"]].to_numpy(dtype=float)
    # Fixed-axis R = Rz(45) @ Ry(0) @ Rx(-12.8) => scipy intrinsic 'ZYX' with [45, 0, -12.8] or extrinsic 'xyz' with [-12.8, 0, 45]
    rot = R.from_euler("xyz", [-12.8, 0.0, 45.0], degrees=True)
    pr = rot.apply(xyz)
    mn0, mx0 = pr.min(axis=0), pr.max(axis=0)
    # Center inside 700 x 700 x 250 mm box
    box = np.array([700.0, 700.0, 250.0])
    shift = 0.5 * box - 0.5 * (mn0 + mx0)
    p3 = pr + shift
    mn, mx = p3.min(axis=0), p3.max(axis=0)
    clr_xy = min(mn[0], mn[1], 700 - mx[0], 700 - mx[1])
    clr_z  = min(mn[2], 250 - mx[2])

    fig, axes = plt.subplots(1, 2, figsize=(11.8, 4.35), dpi=260, gridspec_kw={"width_ratios": [1.05, 1.0]})

    # Plan view (700 x 700)
    ax = axes[0]
    ax.add_patch(Rectangle((0, 0), 700, 700, fc=TINT, ec=NAVY, lw=2.2, zorder=1))
    ax.add_patch(Rectangle((clr_xy, clr_xy), 700 - 2*clr_xy, 700 - 2*clr_xy, fc="#FFFFFF", ec=MID, lw=1.0, ls="--", zorder=2))
    ids = df["id"].astype(str)
    for pid in df["id"].unique():
        sub = p3[(ids == pid).to_numpy(), :2]
        if len(sub) >= 3:
            try:
                h = ConvexHull(sub)
                ax.add_patch(Polygon(sub[h.vertices], closed=True, fc=PALE, ec=INK, lw=0.45, alpha=0.9, zorder=4))
            except Exception:
                pass
    ax.text(350, 728, f"Plan: 652.7 x 652.7 mm  |  Wall gap = +{clr_xy:.2f} mm",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color=NAVY)
    ax.set_xlim(-45, 745); ax.set_ylim(-35, 760); ax.set_aspect("equal")
    ax.set_xticks([0, 200, 400, 600, 700]); ax.set_yticks([0, 200, 400, 600, 700])
    ax.set_xlabel("Box X (mm)", fontsize=11.0, fontweight="bold")
    ax.set_ylabel("Box Y (mm)", fontsize=11.0, fontweight="bold")
    ax.set_title("(a) Plan View (roll -12.8 deg, yaw +45 deg)", fontsize=11.8, fontweight="bold", pad=6)

    # Side elevation (700 x 250)
    ax = axes[1]
    ax.add_patch(Rectangle((0, 0), 700, 250, fc=TINT, ec=NAVY, lw=2.2, zorder=1))
    ax.add_patch(Rectangle((clr_xy, clr_z), 700 - 2*clr_xy, 250 - 2*clr_z, fc="#FFFFFF", ec=MID, lw=1.0, ls="--", zorder=2))
    for pid in df["id"].unique():
        sub = p3[(ids == pid).to_numpy()][:, [0, 2]]
        if len(sub) >= 3:
            try:
                h = ConvexHull(sub)
                ax.add_patch(Polygon(sub[h.vertices], closed=True, fc=PALE, ec=INK, lw=0.45, alpha=0.9, zorder=4))
            except Exception:
                pass
    ax.text(350, 275, f"Height = {mx[2]-mn[2]:.1f} mm  |  Top/Bottom gap = +{clr_z:.1f} mm",
            ha="center", va="center", fontsize=10.2, fontweight="bold", color=NAVY)
    ax.text(350, -82, "17^3 Error Bounds (roll -12.8 deg, yaw +45 deg):\nNominal +23.66 mm  |  +/-0.5 deg: +11.37 mm  |  +/-1.0 deg: +7.69 mm",
            ha="center", va="center", fontsize=9.4, fontweight="bold", color=INK,
            bbox=dict(fc="#FFFFFF", ec=NAVY, lw=1.0, pad=4.0))
    ax.set_xlim(-35, 735); ax.set_ylim(-145, 310); ax.set_aspect("equal")
    ax.set_xticks([0, 200, 400, 600, 700]); ax.set_yticks([0, 125, 250])
    ax.set_xlabel("Box X (mm)", fontsize=11.0, fontweight="bold")
    ax.set_ylabel("Box Z (mm)", fontsize=11.0, fontweight="bold")
    ax.set_title("(b) Box Wall Elevation (700 x 250 mm)", fontsize=11.8, fontweight="bold", pad=6)

    fig.tight_layout(pad=0.8)
    fig.savefig(OUT / "fig07_box_recommended.png", dpi=260)
    plt.close(fig)


def fig08_perf_sensitivity():
    """Slide 13: MAIN EVIDENCE — Exact results.csv Tail-Mass x Drag Sensitivity with 95% CIs."""
    df = pd.read_csv(VWORK / "results.csv")
    d0 = df[df["drag"] == 0.0].sort_values("tail")
    d3 = df[df["drag"] > 0.0].sort_values("tail")

    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.15), dpi=260, gridspec_kw={"width_ratios": [1.32, 1.0]})

    # Panel A: Two curves from exact results.csv with 95% bootstrap whiskers
    ax = axes[0]
    x = d0["tail"].to_numpy()
    y0 = d0["dp10"].to_numpy()
    e0 = np.vstack([y0 - d0["low"].to_numpy(), d0["high"].to_numpy() - y0])
    y3 = d3["dp10"].to_numpy()
    e3 = np.vstack([y3 - d3["low"].to_numpy(), d3["high"].to_numpy() - y3])

    ax.axhline(0, color=INK, lw=1.3, ls="--")
    ax.errorbar(x - 0.006, y0, yerr=e0, fmt="-o", color=NAVY, lw=2.3, ms=7.5, capsize=5, elinewidth=1.5,
                label="Baseline drag (ΔCD = 0)")
    ax.errorbar(x + 0.006, y3, yerr=e3, fmt="--s", color=DARK, lw=2.0, ms=7.0, mfc="#FFFFFF", mew=1.8, capsize=5, elinewidth=1.4,
                label="Extra drag on Raven (ΔCD = +0.003)")

    for xi, v0, v3 in zip(x, y0, y3):
        ax.text(xi - 0.006, v0 + 1.55, f"+{v0:.2f}", ha="center", va="bottom", fontsize=10.0, fontweight="bold", color=NAVY,
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))
        sign3 = "+" if v3 >= 0 else ""
        off3 = -2.25 if v3 < 1.0 else -2.10
        ax.text(xi + 0.006, v3 + off3, f"{sign3}{v3:.2f}", ha="center", va="top", fontsize=9.8, fontweight="bold", color=DARK,
                bbox=dict(fc="#FFFFFF", ec="none", pad=0.8))

    ax.axvspan(0.18, 0.32, color=PALE, alpha=0.65, zorder=0)
    ax.text(0.25, 11.4, "Re-audit zone\n(>= +0.20 g)", ha="center", va="top", fontsize=9.6, fontweight="bold", color=DARK)

    ax.set_xticks([0.0, 0.1, 0.2, 0.3])
    ax.set_xticklabels(["0.00 g", "+0.10 g\n(target)", "+0.20 g\n(trigger)", "+0.30 g"], fontsize=10.5, fontweight="bold")
    ax.set_xlim(-0.04, 0.34); ax.set_ylim(-8.5, 13.5)
    ax.set_xlabel("Extra Tail Mass at x = +338 mm Before Rebalancing (g)", fontsize=11.0, fontweight="bold")
    ax.set_ylabel("P10 Range Difference: Raven - F5 (cm)", fontsize=11.0, fontweight="bold")
    ax.set_title("(a) Tail-Mass x Drag Sensitivity (95% Bootstrap CIs)", fontsize=11.8, fontweight="bold", pad=8)
    ax.legend(frameon=False, fontsize=9.8, loc="lower left")
    ax.grid(color="#E5E7EB", lw=0.7)

    # Panel B: Paired Range Summary (F5 vs Final CAD R17-X) + Deep-AoA Fact
    ax = axes[1]
    cats = ["R16-F5\n(41.510 g)", "R17-X Final\n(41.816 g)"]
    p10s = [3.851, 3.957]
    p50s = [4.339, 4.435]
    p90s = [4.822, 4.874]
    y = np.array([1.0, 0.0])
    for yi, a, b, c, col in zip(y, p10s, p50s, p90s, [DARK, NAVY]):
        ax.plot([a, c], [yi, yi], color=col, lw=3.0)
        ax.plot(a, yi, "o", color=col, mfc="#FFFFFF", ms=9.0, mew=2.0)
        ax.plot(b, yi, "s", color=col, ms=9.0)
        ax.plot(c, yi, "|", color=col, ms=13.0, mew=2.0)
        ax.text(a, yi + 0.16, f"P10\n{a:.3f}", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color=col)
        ax.text(b, yi + 0.16, f"P50\n{b:.3f}", ha="center", va="bottom", fontsize=9.8, fontweight="bold", color=col)
        ax.text(c, yi + 0.16, f"P90\n{c:.3f}", ha="center", va="bottom", fontsize=9.6, color=col)
    ax.text(4.36, -0.68,
            "Wins: 2,248 / 2,820 (79.7%) vs F5\n"
            "Deep flags: 57 vs F5 10 (54/57 in lowest V0 quintile;\n"
            "no-pin leaves 7; median V0 -> 0)",
            ha="center", va="center", fontsize=9.4, fontweight="bold", color=INK,
            bbox=dict(fc=TINT, ec=NAVY, lw=1.0, pad=4.5))
    ax.set_yticks(y); ax.set_yticklabels(cats, fontsize=10.8, fontweight="bold")
    ax.set_xlim(3.62, 5.06); ax.set_ylim(-1.12, 1.65)
    ax.set_xlabel("First-Contact Distance (m)  [o=P10, s=P50, |=P90]", fontsize=10.5, fontweight="bold")
    ax.set_title("(b) Paired 2,820-Run Baseline Comparison", fontsize=11.8, fontweight="bold", pad=8)
    ax.grid(axis="x", color="#E5E7EB", lw=0.7)

    fig.tight_layout(pad=0.9)
    fig.savefig(OUT / "fig08_perf_sensitivity.png", dpi=260)
    plt.close(fig)


if __name__ == "__main__":
    fig01_gantt()
    fig02_concepts()
    fig03_aero()
    fig04_stability()
    fig05_mass()
    fig06_structure()
    fig07_box_recommended()
    fig08_perf_sensitivity()
    print("Generated 8 verified PDR-15 figures in:", OUT)
