# -*- coding: utf-8 -*-
"""Generate publication-grade monochrome (black & white / grayscale) engineering figures
for the Group 04 R16-F4 PDR deck.

All R16-F4 figures read directly from R16F4_FINAL/04_Analysis CSVs.
Historical figures (V02, V08, V09, V06) faithfully reproduce the original curves
in English monochrome ASME/AIAA technical paper style.
"""
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.interpolate import PchipInterpolator
from pathlib import Path

ROOT = Path(r"C:\Users\18008\Desktop\Aerospace\Group04_PDR\work")
SRC = ROOT / "sources" / "Sources" / "R16F4_FINAL" / "04_Analysis"
OUT = ROOT / "bw_figs"
OUT.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Arial", "DejaVu Sans"],
    "font.size": 10.5,
    "axes.titlesize": 11.5,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.edgecolor": "#111111",
    "axes.linewidth": 0.9,
    "xtick.color": "#111111",
    "ytick.color": "#111111",
    "text.color": "#111111",
    "axes.unicode_minus": False,
    "figure.facecolor": "#FFFFFF",
    "axes.facecolor": "#FFFFFF",
    "savefig.facecolor": "#FFFFFF",
    "savefig.dpi": 240,
})

BLK = "#111111"
DGR = "#555555"
MGR = "#888888"
LGR = "#D9D9D9"
SHD = "#EAEAEA"


# -------------------------------------------------------------------------
# 1. V19_flight_bw.png — F vs F4 flight response (3x2) from F_trace & F4_trace
# -------------------------------------------------------------------------
def make_v19():
    fig, axes = plt.subplots(3, 2, figsize=(9.6, 7.6))
    styles = [
        ("F",  {"color": MGR, "ls": "--", "lw": 1.6, "label": "R16-F (baseline)"}),
        ("F4", {"color": BLK, "ls": "-",  "lw": 2.0, "label": "R16-F4 (frozen)"}),
    ]
    cols = ["H", "V", "alphaW", "pitch", "q", "margin"]
    titles = [
        "(a) CG height (m)",
        "(b) Airspeed (m/s)",
        "(c) Wing angle of attack (deg)",
        "(d) Pitch angle (deg)",
        "(e) Pitch rate (rad/s)",
        "(f) Local lift margin (-)",
    ]
    for key, st in styles:
        d = pd.read_csv(SRC / f"{key}_trace.csv")
        for ax, col, title in zip(axes.ravel(), cols, titles):
            x = d["X"] if col == "H" else d["time"]
            ax.plot(x, d[col], **st)
            ax.set_title(title, loc="left", pad=6)
            ax.set_xlabel("CG horizontal travel (m)" if col == "H" else "Time after release (s)")
            ax.grid(True, color=LGR, lw=0.6, ls=":")
            if key == "F4" and col != "H":
                ax.axvspan(0.456, 0.741, color=SHD, alpha=0.85, zorder=0)
    axes[0, 0].legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", loc="upper right")
    axes[2, 1].axhline(0.0, color=BLK, lw=0.9, ls="-.")
    fig.tight_layout(pad=1.1)
    fig.savefig(OUT / "V19_flight_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 2. V20_pitch_bw.png — Static Cm & spanwise Cl at 0.741 s
# -------------------------------------------------------------------------
def make_v20():
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.6))
    d = pd.read_csv(SRC / "pitch.csv")
    axes[0].plot(d["a"], d["CmCG"], "-o", color=BLK, lw=1.8, ms=4.5, mfc="#FFFFFF", mew=1.3)
    axes[0].axhline(0.0, color=DGR, lw=0.9, ls="--")
    axes[0].set_xlabel("Body angle of attack, alpha_b (deg)")
    axes[0].set_ylabel("C_m about CG (-)")
    axes[0].set_title("(a) Static pitching moment about CG (4 m/s)", loc="left", pad=7)
    axes[0].grid(True, color=LGR, lw=0.6, ls=":")

    cl = np.loadtxt(SRC / "critical_span.csv")
    idx = np.arange(1, len(cl) + 1)
    axes[1].plot(idx, cl, color=BLK, lw=1.9, label="Sectional Cl (t = 0.741 s)")
    axes[1].axhline(0.9279, color=DGR, lw=1.3, ls="--", label="2D screening cap (0.9279)")
    axes[1].fill_between(idx, cl, 0.9279, where=(cl <= 0.9279), color=SHD, alpha=0.55)
    axes[1].set_xlabel("Spanwise panel index (28 / 29 = wing root)")
    axes[1].set_ylabel("Sectional lift coefficient, c_l (-)")
    axes[1].set_title("(b) Spanwise c_l demand at t = 0.741 s", loc="left", pad=7)
    axes[1].set_ylim(0.2, 1.02)
    axes[1].grid(True, color=LGR, lw=0.6, ls=":")
    axes[1].legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", loc="lower center", fontsize=8.8)
    fig.tight_layout(pad=1.2)
    fig.savefig(OUT / "V20_pitch_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 3. V23_Rail_bw.png — 3,000 paired samples histogram & survival curve
# -------------------------------------------------------------------------
def make_v23():
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.0))
    df_f = pd.read_csv(SRC / "F_all.csv")
    df_f4 = pd.read_csv(SRC / "F4_all.csv")
    xf = np.sort(df_f["scoreRail"].values)
    xf4 = np.sort(df_f4["scoreRail"].values)
    bins = np.arange(2.9, 7.8, 0.12)

    axes[0].hist(xf, bins=bins, histtype="step", color=DGR, lw=1.6, ls="--", label="R16-F (median 5.716 m)")
    axes[0].hist(xf4, bins=bins, color="#CCCCCC", edgecolor=BLK, lw=0.8, alpha=0.85, label="R16-F4 (median 5.518 m)")
    axes[0].set_title("(a) First-contact distance distribution", loc="left", pad=7)
    axes[0].set_xlabel("Rail-referenced distance (m)")
    axes[0].set_ylabel("Cases per 0.12 m bin")
    axes[0].set_xlim(2.9, 7.6)
    axes[0].grid(True, color=LGR, lw=0.6, ls=":")
    axes[0].legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=8.8)

    pct = 100.0 * np.arange(len(xf), 0, -1) / len(xf)
    axes[1].plot(xf, pct, color=DGR, lw=1.7, ls="--", label="R16-F (P10 = 4.869 m)")
    axes[1].plot(xf4, pct, color=BLK, lw=2.1, ls="-", label="R16-F4 (P10 = 4.928 m)")
    axes[1].axhline(90.0, color=MGR, lw=0.8, ls=":")
    axes[1].text(3.05, 92.0, "P10 (90% exceedance)", fontsize=8.5, color=DGR)
    axes[1].set_title("(b) Conditional survival curve (3,000 paired)", loc="left", pad=7)
    axes[1].set_xlabel("Rail-referenced distance (m)")
    axes[1].set_ylabel("Share reaching distance (%)")
    axes[1].set_xlim(2.9, 7.6)
    axes[1].set_ylim(0, 104)
    axes[1].grid(True, color=LGR, lw=0.6, ls=":")
    axes[1].legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", loc="lower left", fontsize=8.8)
    fig.tight_layout(pad=1.2)
    fig.savefig(OUT / "V23_Rail_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 4. V24_Events_bw.png — F4 four-event release panel (2x2)
# -------------------------------------------------------------------------
def make_v24():
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 5.6))
    d = pd.read_csv(SRC / "F4_trace.csv")
    specs = [
        ("H",      "(a) CG height (m)",              "max", "Apex 0.456 s"),
        ("V",      "(b) Airspeed (m/s)",             "min", "Min V 0.721 s"),
        ("alphaW", "(c) Wing angle of attack (deg)", "max", "Peak AoA 0.741 s"),
        ("margin", "(d) Local lift margin (-)",      "min", "Min margin 0.741 s"),
    ]
    for ax, (col, title, ext, lbl) in zip(axes.ravel(), specs):
        ax.plot(d["time"], d[col], color=BLK, lw=2.0)
        for tx in (0.456, 0.721, 0.741):
            ax.axvline(tx, color=MGR, ls=":", lw=0.9)
        j = d[col].idxmax() if ext == "max" else d[col].idxmin()
        ax.scatter(d["time"].iloc[j], d[col].iloc[j], color="#FFFFFF", edgecolor=BLK, s=42, lw=1.6, zorder=5)
        ax.annotate(lbl, (d["time"].iloc[j], d[col].iloc[j]),
                    xytext=(10, -14 if ext == "max" else 12), textcoords="offset points",
                    fontsize=8.5, color=BLK,
                    arrowprops=dict(arrowstyle="-", color=DGR, lw=0.7))
        ax.set_title(title, loc="left", pad=6)
        ax.set_xlabel("Time after release (s)")
        ax.grid(True, color=LGR, lw=0.6, ls=":")
    axes[1, 1].axhline(0.0, color=DGR, lw=0.9, ls="--")
    fig.tight_layout(pad=1.1)
    fig.savefig(OUT / "V24_Events_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 5. V25_Speed_bw.png — Speed sensitivity at fixed HCG = 1.05 m
# -------------------------------------------------------------------------
def make_v25():
    fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.8))
    d = pd.read_csv(SRC / "cases.csv")
    d = d[(d["rail"] == 17.4) & (d["q0"] == 0) & np.isclose(d["H"], 1.05)]
    specs = [
        ("rangeCG", "(a) CG-referenced distance (m)"),
        ("margin",  "(b) Minimum local lift margin (-)"),
    ]
    for ax, (col, title) in zip(axes, specs):
        for key, ls, mk, colr in [("F", "--", "s", DGR), ("F4", "-", "o", BLK)]:
            e = d[d["key"] == key].sort_values("v0").drop_duplicates("v0")
            ax.plot(e["v0"], e[col], ls=ls, marker=mk, color=colr, lw=1.9, ms=5.5,
                    mfc="#FFFFFF" if key == "F" else BLK, label=f"R16-{key}")
            for xv, yv in zip(e["v0"], e[col]):
                dy = 9 if key == "F4" else -15
                ax.annotate(f"{yv:.3f}", (xv, yv), xytext=(0, dy),
                            textcoords="offset points", ha="center", fontsize=8.8, color=colr)
        ax.set_title(title, loc="left", pad=7)
        ax.set_xlabel("Release speed (m/s)")
        ax.set_xticks([3.5, 4.0, 4.5])
        ax.margins(0.18, 0.25)
        ax.grid(True, color=LGR, lw=0.6, ls=":")
        ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=9)
    axes[1].axhline(0.0, color=BLK, lw=0.9, ls="-.")
    fig.tight_layout(pad=1.2)
    fig.savefig(OUT / "V25_Speed_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 6. V02_paths_bw.png — Historical R4 (8.87 m) vs R10 4.60 g (10.82 m)
# -------------------------------------------------------------------------
def make_v02():
    fig, ax = plt.subplots(figsize=(8.2, 3.7))
    # Digitized anchor points from original V02_paths.png (4 m/s, 17.4 deg, H0=1.05 m)
    x_r4 = np.array([0.0, 0.5, 1.0, 1.32, 1.8, 2.5, 3.2, 4.0, 4.8, 5.6, 6.4, 6.85, 7.5, 8.2, 8.87])
    y_r4 = np.array([0.92, 1.08, 1.26, 1.36, 1.20, 0.90, 0.60, 0.39, 0.31, 0.295, 0.34, 0.38, 0.31, 0.18, 0.00])

    x_10 = np.array([0.0, 0.5, 1.0, 1.30, 1.8, 2.5, 3.2, 4.0, 4.7, 5.3, 5.68, 6.3, 7.0, 7.8, 8.6, 9.34, 9.9, 10.4, 10.82])
    y_10 = np.array([0.92, 1.09, 1.31, 1.48, 1.24, 0.86, 0.64, 0.56, 0.58, 0.66, 0.725, 0.60, 0.38, 0.20, 0.125, 0.086, 0.095, 0.06, 0.00])

    xx4 = np.linspace(0, 8.87, 300)
    xx10 = np.linspace(0, 10.82, 350)
    ax.plot(xx4, np.clip(PchipInterpolator(x_r4, y_r4)(xx4), 0, None),
            color=DGR, ls="--", lw=1.8, label="R4 baseline (6.49 g side bay): 8.87 m")
    ax.plot(xx10, np.clip(PchipInterpolator(x_10, y_10)(xx10), 0, None),
            color=BLK, ls="-", lw=2.2, label="R10 revised (4.60 g side bay): 10.82 m")
    ax.axvline(10.0, color=BLK, ls=":", lw=1.2)
    ax.text(10.08, 1.12, "10 m stretch\ntarget", fontsize=8.8, color=BLK, va="top")

    ax.annotate("Min trough\n86 mm @ 9.34 m", xy=(9.34, 0.086), xytext=(7.6, 0.62),
                fontsize=8.5, color=BLK,
                arrowprops=dict(arrowstyle="->", color=DGR, lw=0.8))

    ax.set_title("AG03 / R4 vs R10: Side-Ballast Effect on Minimum Ground Clearance (Historical 2-DOF)", loc="left", pad=8)
    ax.set_xlabel("CG horizontal displacement (m)")
    ax.set_ylabel("Lowest airframe point clearance (m)")
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 1.62)
    ax.grid(True, color=LGR, lw=0.6, ls=":")
    ax.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", loc="upper right", fontsize=9)
    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / "V02_paths_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 7. V08_nominal_bw.png — R10-FA nominal 4-panel (Cases A, B, C)
# -------------------------------------------------------------------------
def make_v08():
    fig, axes = plt.subplots(2, 2, figsize=(10.2, 6.2))
    st = {
        "A": dict(color=DGR, ls="--", lw=1.7, label="A: AG03, original arm"),
        "B": dict(color=MGR, ls=":",  lw=1.9, label="B: NACA 5405"),
        "C": dict(color=BLK, ls="-",  lw=2.1, label="C: AG03, long arm / small tail"),
    }

    # (a) Ground clearance vs X
    xa = np.array([0, 0.8, 1.65, 2.5, 3.5, 4.6, 5.82])
    ya = np.array([0.99, 1.17, 1.24, 1.13, 0.82, 0.43, 0.0])
    xb = np.array([0, 0.8, 1.62, 2.4, 3.4, 4.4, 5.33])
    yb = np.array([0.99, 1.17, 1.24, 1.12, 0.76, 0.36, 0.0])
    xc = np.array([0, 0.9, 1.75, 2.7, 3.8, 5.0, 6.2, 7.15])
    yc = np.array([0.99, 1.10, 1.15, 1.07, 0.86, 0.56, 0.25, 0.0])

    for k, x, y in [("A", xa, ya), ("B", xb, yb), ("C", xc, yc)]:
        xx = np.linspace(0, x[-1], 200)
        axes[0, 0].plot(xx, np.clip(PchipInterpolator(x, y)(xx), 0, None), **st[k])
        axes[0, 0].scatter(x[-1], 0.0, color=st[k]["color"], s=24, zorder=5)
    axes[0, 0].axhline(0.15, color=DGR, ls="-.", lw=0.9)
    axes[0, 0].text(0.15, 0.19, "150 mm reference", fontsize=8.3, color=DGR)
    axes[0, 0].set_title("(a) Lowest airframe clearance (m)", loc="left", pad=6)
    axes[0, 0].set_xlabel("CG horizontal travel (m)")
    axes[0, 0].set_ylim(0, 1.35)

    # (b) Fuselage AoA vs time
    ta = np.array([0, 0.04, 0.12, 0.35, 0.74, 1.10, 1.45, 1.75])
    aa = np.array([-6.0, -1.0, 2.2, 4.8, 8.0, 4.5, 2.3, 1.2])
    tb = np.array([0, 0.04, 0.12, 0.35, 0.74, 1.10, 1.40, 1.66])
    ab = np.array([-6.5, -1.5, 1.6, 4.2, 7.6, 3.4, 1.0, -0.1])
    tc = np.array([0, 0.05, 0.15, 0.40, 0.80, 1.25, 1.70, 2.08])
    ac = np.array([-11.25, -2.5, 2.8, 4.9, 6.3, 4.8, 3.0, 1.7])

    for k, t, y in [("A", ta, aa), ("B", tb, ab), ("C", tc, ac)]:
        tt = np.linspace(0, t[-1], 220)
        axes[0, 1].plot(tt, PchipInterpolator(t, y)(tt), **st[k])
        axes[0, 1].scatter(t[-1], y[-1], color=st[k]["color"], s=22, zorder=5)
    axes[0, 1].axhline(0.0, color=MGR, lw=0.7, ls=":")
    axes[0, 1].set_title("(b) Fuselage angle of attack, alpha (deg)", loc="left", pad=6)
    axes[0, 1].set_xlabel("Time after release (s)")
    axes[0, 1].set_ylim(-12, 12)

    # (c) Airspeed vs time
    va = np.array([4.0, 3.45, 3.05, 2.80, 3.12, 3.82, 4.61])
    tva = np.array([0.0, 0.25, 0.50, 0.73, 1.05, 1.42, 1.75])
    vb = np.array([4.0, 3.40, 2.95, 2.71, 3.08, 3.88, 4.60])
    tvb = np.array([0.0, 0.25, 0.50, 0.73, 1.05, 1.40, 1.66])
    vc = np.array([4.0, 3.55, 3.20, 3.04, 3.24, 3.72, 4.38])
    tvc = np.array([0.0, 0.25, 0.50, 0.76, 1.15, 1.60, 2.08])

    for k, t, y in [("A", tva, va), ("B", tvb, vb), ("C", tvc, vc)]:
        tt = np.linspace(0, t[-1], 200)
        axes[1, 0].plot(tt, PchipInterpolator(t, y)(tt), **st[k])
        axes[1, 0].scatter(t[-1], y[-1], color=st[k]["color"], s=22, zorder=5)
    axes[1, 0].set_title("(c) Airspeed, V (m/s)", loc="left", pad=6)
    axes[1, 0].set_xlabel("Time after release (s)")
    axes[1, 0].set_ylim(2.4, 4.8)

    # (d) Positive lift margin vs time
    ma = np.array([1.15, 0.42, 0.14, -0.08, -0.200, 0.05, 0.35, 0.51])
    tma = np.array([0.0, 0.10, 0.25, 0.50, 0.73, 1.05, 1.42, 1.75])
    mb = np.array([1.15, 0.36, 0.08, -0.15, -0.296, -0.02, 0.30, 0.45])
    tmb = np.array([0.0, 0.10, 0.25, 0.50, 0.74, 1.05, 1.40, 1.66])
    mc = np.array([1.15, 0.45, 0.22, 0.06, -0.010, 0.11, 0.32, 0.47])
    tmc = np.array([0.0, 0.10, 0.25, 0.50, 0.78, 1.15, 1.60, 2.08])

    axes[1, 1].axhspan(-0.55, 0.0, color=SHD, alpha=0.9, zorder=0)
    axes[1, 1].axhline(0.0, color=BLK, lw=0.9, ls="--")
    for k, t, y in [("A", tma, ma), ("B", tmb, mb), ("C", tmc, mc)]:
        tt = np.linspace(0, t[-1], 200)
        axes[1, 1].plot(tt, PchipInterpolator(t, y)(tt), **st[k])
        axes[1, 1].scatter(t[4], y[4], color=st[k]["color"], s=24, zorder=5)
    axes[1, 1].text(1.12, 1.05, "Min: A -0.200 | B -0.296 | C -0.010", fontsize=8.3, color=BLK)
    axes[1, 1].text(1.38, -0.44, "Shaded: local exceedance", fontsize=8.2, color=DGR)
    axes[1, 1].set_title("(d) Positive lift margin, c_l,lim - c_l,max (-)", loc="left", pad=6)
    axes[1, 1].set_xlabel("Time after release (s)")
    axes[1, 1].set_ylim(-0.55, 1.25)

    for ax in axes.ravel():
        ax.grid(True, color=LGR, lw=0.6, ls=":")
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.01), fontsize=9.5)
    fig.tight_layout(rect=[0, 0, 1, 0.95], pad=1.1)
    fig.savefig(OUT / "V08_nominal_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 8. V09_risk_bw.png — R10-FA 3,000 paired survival & P10 vs release angle
# -------------------------------------------------------------------------
def make_v09():
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 4.1))
    st = {
        "A": dict(color=DGR, ls="--", lw=1.8, label="A: AG03, original arm"),
        "B": dict(color=MGR, ls=":",  lw=2.0, label="B: NACA 5405"),
        "C": dict(color=BLK, ls="-",  lw=2.1, label="C: AG03, long arm / small tail"),
    }

    # Left: Survival curve (3,000 paired samples, adverse case from statistics.csv)
    # Using exact P10, P50, P75, P90, min, max, ge7 from R10FA_Final/statistics.csv!
    # A adverse: min 3.71, P10 4.73, P50 5.47, P75 5.80, P90 6.08, max 7.02
    # B adverse: min 3.62, P10 4.38, P50 5.04, P75 5.34, P90 5.64, max 6.56
    # C adverse: min 4.97, P10 6.20, P50 6.81, P75 7.13, P90 7.39, max 8.56, ge7=1019/3000=34.0%
    xa = np.array([3.0, 3.71, 4.73, 5.47, 5.80, 6.08, 6.60, 7.02, 10.0])
    pa = np.array([100, 100,  90.0, 50.0, 25.0, 10.0, 1.0,  0.0,  0.0])
    xb = np.array([3.0, 3.62, 4.38, 5.04, 5.34, 5.64, 6.10, 6.56, 10.0])
    pb = np.array([100, 100,  90.0, 50.0, 25.0, 10.0, 1.0,  0.0,  0.0])
    xc = np.array([3.0, 4.97, 5.80, 6.20, 6.81, 7.00, 7.13, 7.39, 8.00, 8.56, 10.0])
    pc = np.array([100, 100,  97.5, 90.0, 50.0, 34.0, 25.0, 10.0, 0.37, 0.0,  0.0])

    for k, x, y in [("A", xa, pa), ("B", xb, pb), ("C", xc, pc)]:
        xx = np.linspace(3.0, 10.0, 350)
        axes[0].plot(xx, np.clip(PchipInterpolator(x, y)(xx), 0, 100), **st[k])
    axes[0].axvline(7.0, color=BLK, ls="-.", lw=1.1)
    axes[0].scatter([7.0], [34.0], color=BLK, s=36, zorder=5)
    axes[0].annotate("C: 34.0% >= 7 m", xy=(7.0, 34.0), xytext=(7.25, 42.0),
                     fontsize=9, color=BLK, fontweight="bold")
    axes[0].set_title("(a) Share reaching distance (3,000 paired)", loc="left", pad=7)
    axes[0].set_xlabel("First-contact distance (m)")
    axes[0].set_ylabel("Samples reaching distance (%)")
    axes[0].set_xlim(3.0, 10.0)
    axes[0].set_ylim(0, 104)

    # Right: P10 vs fuselage-to-rail angle (-11.25 to 0 deg)
    ang = np.array([-11.25, -10.0, -9.0, -8.0, -6.5, -6.0, -3.0, 0.0])
    p10_a = np.array([5.63, 5.61, 5.53, 5.38, 4.94, 4.73, 3.99, 3.68])
    p10_b = np.array([5.40, 5.26, 5.10, 4.83, 4.38, 4.26, 3.85, 3.61])
    p10_c = np.array([6.20, 5.82, 5.16, 4.66, 4.32, 4.22, 3.86, 3.62])

    for k, y, sel_i in [("A", p10_a, 5), ("B", p10_b, 4), ("C", p10_c, 0)]:
        axes[1].plot(ang, y, marker="o", ms=4.2, **st[k])
        axes[1].scatter([ang[sel_i]], [y[sel_i]], s=68, facecolor="#FFFFFF",
                        edgecolor=st[k]["color"], lw=1.8, zorder=6)
    axes[1].axhline(7.0, color=BLK, ls="-.", lw=1.1)
    axes[1].text(-1.8, 7.08, "7 m target", fontsize=8.8, color=BLK)
    axes[1].set_title("(b) P10 distance vs fuselage-to-rail angle", loc="left", pad=7)
    axes[1].set_xlabel("Fuselage angle relative to rail (deg)")
    axes[1].set_ylabel("P10 distance (m)")
    axes[1].set_xlim(-11.8, 0.5)
    axes[1].set_ylim(3.4, 7.35)
    axes[1].set_xticks([-11.25, -10, -8, -6, -3, 0])

    for ax in axes:
        ax.grid(True, color=LGR, lw=0.6, ls=":")
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=3, frameon=False, bbox_to_anchor=(0.5, 1.02), fontsize=9.3)
    fig.tight_layout(rect=[0, 0, 1, 0.94], pad=1.1)
    fig.savefig(OUT / "V09_risk_bw.png", bbox_inches="tight")
    plt.close(fig)


# -------------------------------------------------------------------------
# 9. V06_comparison_bw.png — R13S / R14 / R14S trajectory & Cl demand screen
# -------------------------------------------------------------------------
def make_v06():
    fig = plt.figure(figsize=(10.6, 5.2))
    gs = fig.add_gridspec(2, 2, width_ratios=[1.55, 1.0], wspace=0.28, hspace=0.36)
    ax1 = fig.add_subplot(gs[0, 0])
    ax2 = fig.add_subplot(gs[1, 0])
    ax3 = fig.add_subplot(gs[:, 1])

    # Exact endpoints & troughs from R14/README.md + original V06_comparison.png
    x1 = np.array([0, 1.35, 2.7, 4.3, 6.45, 8.6, 10.2, 11.4, 12.86])
    h_13s = np.array([0.90, 1.48, 0.85, 0.52, 0.77, 0.30, 0.12, 0.16, 0.0])
    v_13s = np.array([4.00, 2.34, 3.65, 4.15, 2.86, 3.80, 3.45, 3.10, 3.30])

    x2 = np.array([0, 1.35, 2.7, 4.3, 6.45, 8.6, 10.1, 11.3, 12.63])
    h_14 = np.array([0.90, 1.46, 0.84, 0.54, 0.76, 0.32, 0.14, 0.16, 0.0])
    v_14 = np.array([4.00, 2.31, 3.62, 4.12, 2.84, 3.78, 3.42, 3.12, 3.28])

    x3 = np.array([0, 1.35, 2.7, 4.4, 6.65, 8.8, 10.2, 11.5, 12.78])
    h_14s = np.array([0.90, 1.44, 0.82, 0.50, 0.73, 0.28, 0.08, 0.11, 0.0])
    v_14s = np.array([4.00, 2.38, 3.68, 4.18, 2.91, 3.84, 3.48, 3.18, 3.32])

    x4 = np.array([0, 1.30, 2.8, 4.8, 7.1, 8.6, 10.00])
    h_14f = np.array([0.90, 1.34, 0.76, 0.35, 0.52, 0.24, 0.0])
    v_14f = np.array([4.00, 2.74, 3.92, 4.45, 3.32, 3.62, 4.02])

    curves = [
        ("R13S (36.06 g)", x1, h_13s, v_13s, dict(color=DGR, ls="--", lw=1.6)),
        ("R14 range (41.07 g)", x2, h_14, v_14, dict(color=BLK, ls="-", lw=2.0)),
        ("R14S (49.48 g)", x3, h_14s, v_14s, dict(color=MGR, ls="-.", lw=1.6)),
        ("R14 first flight (42.67 g)", x4, h_14f, v_14f, dict(color=DGR, ls=":", lw=1.9)),
    ]
    for lbl, x, h, v, st in curves:
        xx = np.linspace(0, x[-1], 250)
        ax1.plot(xx, np.clip(PchipInterpolator(x, h)(xx), 0, None), label=lbl, **st)
        ax2.plot(xx, PchipInterpolator(x, v)(xx), label=lbl, **st)

    ax1.set_title("(a) Lowest airframe clearance (m)", loc="left", pad=6)
    ax1.set_xlim(0, 14.5)
    ax1.set_ylim(0, 1.6)
    ax1.grid(True, color=LGR, lw=0.6, ls=":")
    ax1.legend(ncol=2, frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", fontsize=8.2, loc="upper right")

    ax2.set_title("(b) Airspeed along trajectory (m/s)", loc="left", pad=6)
    ax2.set_xlabel("CG horizontal displacement (m)")
    ax2.set_xlim(0, 14.5)
    ax2.set_ylim(2.0, 4.7)
    ax2.grid(True, color=LGR, lw=0.6, ls=":")

    # Right panel: High-load wing section Cl demand vs XFOIL N9-N5 sample peak range
    cases = [
        ("R13S\n36.06 g", 0.98, 0.76, 1.00),
        ("R14 range\n41.07 g", 1.06, 0.88, 1.08),
        ("R14S\n49.48 g", 1.22, 0.90, 1.09),
        ("R14 first\n42.67 g", 0.91, 0.99, 1.10),
    ]
    ys = np.arange(len(cases))[::-1]
    for y, (name, dem, lo, hi) in zip(ys, cases):
        ax3.plot([lo, hi], [y, y], color="#BBBBBB", lw=6.5, solid_capstyle="butt", zorder=2)
        ax3.plot([lo, lo], [y - 0.12, y + 0.12], color=BLK, lw=1.3, zorder=3)
        ax3.plot([hi, hi], [y - 0.12, y + 0.12], color=BLK, lw=1.3, zorder=3)
        exceed = dem > hi
        ax3.scatter([dem], [y], marker="D", s=54,
                    facecolor=BLK if exceed else "#FFFFFF", edgecolor=BLK, lw=1.6, zorder=5)
        ax3.text(0.71, y + 0.24, name.replace("\n", " — "), fontsize=8.8, fontweight="bold", color=BLK)
        ax3.text(0.71, y - 0.30, f"Demand {dem:.2f} | XFOIL peak {lo:.2f}–{hi:.2f}", fontsize=8.0, color=DGR)

    ax3.set_title("(c) High-load wing section c_l screen", loc="left", pad=6)
    ax3.set_xlabel("Sectional lift coefficient, c_l (-)")
    ax3.set_xlim(0.68, 1.28)
    ax3.set_ylim(-1.25, 3.65)
    ax3.set_yticks([])
    ax3.grid(True, axis="x", color=LGR, lw=0.6, ls=":")
    # Mini legend cleanly below bottom row
    ax3.scatter([], [], marker="D", facecolor="#FFFFFF", edgecolor=BLK, lw=1.5, label="Demand <= peak")
    ax3.scatter([], [], marker="D", facecolor=BLK, edgecolor=BLK, lw=1.5, label="Demand > peak")
    ax3.plot([], [], color="#BBBBBB", lw=5, label="XFOIL N9–N5 peak range")
    ax3.legend(frameon=True, facecolor="#FFFFFF", edgecolor="#CCCCCC", loc="lower center", ncol=1, fontsize=8.0)

    fig.savefig(OUT / "V06_comparison_bw.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_v19()
    make_v20()
    make_v23()
    make_v24()
    make_v25()
    make_v02()
    make_v08()
    make_v09()
    make_v06()
    print("All 9 monochrome engineering plots generated in:", OUT)
