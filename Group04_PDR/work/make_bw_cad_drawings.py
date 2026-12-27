# -*- coding: utf-8 -*-
"""Generate 5 exact-coordinate, publication-grade monochrome (black & white)
engineering drawings for the Group 04 R16-F4 PDR deck:
  1. V01_views_bw.png  - AG03/R4 Twin-Bay 3-View & Nose Detail
  2. V17_Box_bw.png    - R16-F4 700x700x250 mm Bounding-Box Clearance Drawing
  3. V18_CG_Rail_bw.png- R16-F4 Longitudinal Balance & Launch Rail Interface
  4. dhf_bw.png        - Design History File (DHF) & Change Traceability Diagram
  5. loadpath_bw.png   - R16-F4 Wing Structural Load Path & Joiner Schematic
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches
from matplotlib.patches import FancyBboxPatch, Polygon, Circle, Wedge
from pathlib import Path

OUT = Path(r"C:\Users\18008\Desktop\Aerospace\Group04_PDR\work\bw_figs")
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
    """Standard aerospace black-and-white quadrant CG target."""
    ax.add_patch(Circle((x, y), r, fc="#FFFFFF", ec=BLK, lw=1.0, zorder=zorder))
    ax.add_patch(Wedge((x, y), r, 0, 90, fc=BLK, ec="none", zorder=zorder + 1))
    ax.add_patch(Wedge((x, y), r, 180, 270, fc=BLK, ec="none", zorder=zorder + 1))


def ag03_profile(x0, z0, chord=155.0, inc_deg=2.0):
    """Approximate cambered AG03-like thin section coordinates rotated by incidence."""
    u = np.linspace(0, 1, 60)
    # Thickness ~6.2% max near 28%c, camber ~2.2% near 45%c
    yt = 0.062 * 5.0 * (0.2969 * np.sqrt(u) - 0.1260 * u - 0.3516 * u**2 + 0.2843 * u**3 - 0.1015 * u**4)
    yc = 0.024 * 4.0 * u * (1.0 - u) * (1.0 + 0.2 * (u - 0.5))
    xu = u * chord
    zu = (yc + yt) * chord
    xl = u[::-1] * chord
    zl = (yc - yt)[::-1] * chord
    xs = np.concatenate([xu, xl])
    zs = np.concatenate([zu, zl])
    # Rotate by +inc_deg nose-up (leading edge up, trailing edge down in X-aft, Z-up)
    th = np.radians(inc_deg)
    xr = x0 + xs * np.cos(th) + zs * np.sin(th)
    zr = z0 - xs * np.sin(th) + zs * np.cos(th)
    return xr, zr


# =========================================================================
# 1. V01_views_bw.png — AG03 / R4 Twin-Bay 3-View & Nose Ballast Detail
# =========================================================================
def make_v01():
    fig = plt.figure(figsize=(10.5, 7.6))
    fig.text(0.03, 0.96, "AG03 / R4 TWIN-BAY BASELINE — ORTHOGRAPHIC VIEWS (mm)",
             fontsize=13, fontweight="bold", color=BLK)
    fig.text(0.03, 0.928, "Span 680 mm  |  Length 550 mm  |  Main Wing +2.0 deg  |  Tailplane -1.4 deg  |  Datum: Wing Root LE (X = 0, X aft, Z up)",
             fontsize=9.2, color=DGR)

    # Panel 1 (left): Planform View
    ax1 = fig.add_axes([0.03, 0.06, 0.44, 0.82])
    ax1.set_aspect("equal")
    ax1.axis("off")
    ax1.set_title("01  PLANFORM VIEW (TOP)", loc="left", fontsize=10, fontweight="bold", color=BLK, pad=4)

    # Fuselage outline (X from -165 to +385, half-width 9 tapering to 3)
    fx = [-165, -145, -120, 120, 260, 385, 385, 260, 120, -120, -145, -165]
    fy = [0, 7.5, 9.5, 9.5, 5.5, 3.0, -3.0, -5.5, -9.5, -9.5, -7.5, 0]
    ax1.add_patch(Polygon(np.c_[fx, fy], closed=True, fc=FILL, ec=BLK, lw=1.1))
    ax1.plot([-180, 405], [0, 0], color=MGR, ls="-.", lw=0.7)  # centerline

    # Main wing (X 0..110, Y -340..+340)
    ax1.add_patch(patches.Rectangle((0, -340), 110, 680, fc="#FFFFFF", ec=BLK, lw=1.2, zorder=2))
    # Main spar
    ax1.add_patch(patches.Rectangle((32, -340), 5, 680, fc=FILL2, ec=BLK, lw=0.7, zorder=3))
    # Ribs
    for ry in np.linspace(-340, 340, 15):
        ax1.plot([0, 110], [ry, ry], color=DGR, lw=0.6, zorder=3)

    # Horizontal tailplane (X 315..375, Y -125..+125)
    ax1.add_patch(patches.Rectangle((315, -125), 60, 250, fc="#FFFFFF", ec=BLK, lw=1.1, zorder=2))
    ax1.plot([332, 332], [-125, 125], color=DGR, lw=0.6, zorder=3)

    # CG marker at X=23.74
    draw_cg_symbol(ax1, 23.74, 0, r=8.0, zorder=10)
    ax1.annotate("CG (X = +23.74)", xy=(23.74, 8), xytext=(125, 85),
                 fontsize=8.5, color=BLK, arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))

    # Span & length dimension lines
    ax1.annotate("", xy=(-32, -340), xytext=(-32, 340), arrowprops=dict(arrowstyle="<->", color=DGR, lw=0.8))
    ax1.text(-44, 0, "Span 680 mm", rotation=90, va="center", ha="right", fontsize=8.5, color=DGR)
    ax1.annotate("", xy=(0, -365), xytext=(110, -365), arrowprops=dict(arrowstyle="<->", color=DGR, lw=0.8))
    ax1.text(55, -380, "c = 110", ha="center", va="top", fontsize=8.3, color=DGR)
    ax1.set_xlim(-190, 420)
    ax1.set_ylim(-405, 375)

    # Panel 2 (top right): Side Elevation
    ax2 = fig.add_axes([0.51, 0.66, 0.46, 0.22])
    ax2.set_aspect("equal")
    ax2.axis("off")
    ax2.set_title("02  SIDE ELEVATION", loc="left", fontsize=10, fontweight="bold", color=BLK, pad=4)
    # Fuselage side
    fsx = [-165, -140, 125, 385, 385, 125, -140, -165]
    fsz = [-8, -2, -2, -4, -10, -22, -22, -14]
    ax2.add_patch(Polygon(np.c_[fsx, fsz], closed=True, fc=FILL, ec=BLK, lw=1.1))
    # Wing airfoil
    wx, wz = ag03_profile(0, 1, chord=110, inc_deg=2.0)
    ax2.add_patch(Polygon(np.c_[wx, wz], closed=True, fc=FILL2, ec=BLK, lw=1.0))
    # Vertical fin
    finx = [322, 336, 382, 385]
    finz = [-4, 76, 76, -4]
    ax2.add_patch(Polygon(np.c_[finx, finz], closed=True, fc="#FFFFFF", ec=BLK, lw=1.0))
    # Horizontal tail
    ax2.plot([315, 375], [-3.2, -1.7], color=BLK, lw=2.0)
    ax2.plot([-175, 400], [-11, -11], color=MGR, ls="-.", lw=0.6)
    ax2.annotate("", xy=(-165, -36), xytext=(385, -36), arrowprops=dict(arrowstyle="<->", color=DGR, lw=0.8))
    ax2.text(110, -42, "Overall Length 550 mm", ha="center", va="top", fontsize=8.5, color=DGR)
    ax2.set_xlim(-185, 410)
    ax2.set_ylim(-55, 92)

    # Panel 3 (mid right): Front Elevation
    ax3 = fig.add_axes([0.51, 0.44, 0.46, 0.19])
    ax3.set_aspect("equal")
    ax3.axis("off")
    ax3.set_title("03  FRONT ELEVATION", loc="left", fontsize=10, fontweight="bold", color=BLK, pad=4)
    ax3.add_patch(patches.Rectangle((-340, 0), 680, 6.5, fc=FILL2, ec=BLK, lw=1.1))
    ax3.add_patch(patches.Rectangle((-9.5, -22), 19, 22, fc=FILL, ec=BLK, lw=1.1))
    ax3.plot([0, 0], [6.5, 76], color=BLK, lw=1.6)
    ax3.plot([-355, 355], [3, 3], color=MGR, ls="-.", lw=0.6)
    ax3.set_xlim(-370, 370)
    ax3.set_ylim(-38, 92)

    # Panel 4 (bottom right): Enlarged Nose Ballast Detail
    ax4 = fig.add_axes([0.51, 0.08, 0.46, 0.33])
    ax4.set_aspect("equal")
    ax4.axis("off")
    ax4.set_title("04  NOSE BALLAST BAY DETAIL (TOP CUTAWAY)", loc="left", fontsize=10, fontweight="bold", color=BLK, pad=4)
    nx = [-165, -145, -120, 35, 35, -120, -145, -165]
    ny = [0, 8.0, 10.5, 10.5, -10.5, -10.5, -8.0, 0]
    ax4.add_patch(Polygon(np.c_[nx, ny], closed=True, fc=FILL, ec=BLK, lw=1.2))
    # Front bay (X -132 to -108)
    ax4.add_patch(patches.Rectangle((-132, -5.5), 24, 11, fc="#FFFFFF", ec=BLK, lw=1.2, ls="--", hatch="///"))
    # Side bay (X -92 to -66, 26x14)
    ax4.add_patch(patches.Rectangle((-92, -7.0), 26, 14, fc=FILL2, ec=BLK, lw=1.2))
    # Hook placeholder at X=-57.2
    ax4.plot([-57.2, -57.2], [-10.5, 10.5], color=BLK, ls=":", lw=1.1)
    # CG at X=+23.74
    draw_cg_symbol(ax4, 23.74, 0, r=4.2, zorder=10)

    ax4.annotate("Front Bay\nX = -120 mm, 2.50 g\n(top-loaded gauge bay)",
                 xy=(-120, 5.5), xytext=(-155, 22), fontsize=8.0, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax4.annotate("Side Bay (26 x 14 x 11 mm)\nX = -79 mm, 6.49 -> 4.60 g",
                 xy=(-79, -7.0), xytext=(-120, -32), fontsize=8.0, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax4.annotate("Hook Datum\nX = -57.2 mm",
                 xy=(-57.2, 10.5), xytext=(-48, 22), fontsize=8.0, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax4.annotate("CG\nX = +23.74 mm\nZ = -6.20 mm",
                 xy=(23.74, -4.2), xytext=(-5, -32), fontsize=8.0, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax4.set_xlim(-175, 48)
    ax4.set_ylim(-44, 42)

    fig.savefig(OUT / "V01_views_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 2. V17_Box_bw.png — R16-F4 700x700x250 mm Bounding-Box Clearance Drawing
# =========================================================================
def make_v17():
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.0, 5.1), gridspec_kw={"width_ratios": [1.12, 1.0]})

    # --- Left: Plan View (680.75 x 693.05 mm inside 700 x 700 mm box) ---
    ax1.set_aspect("equal")
    # 700 x 700 competition box centered on glider envelope
    bx0 = -335.6
    ax1.add_patch(patches.Rectangle((bx0, -350), 700, 700, fc="none", ec=BLK, lw=1.2, ls="--"))
    # Fuselage (X -326 to +354.75; straight box -326..200 width 18, taper 200..354.75 width 18->6)
    fx = [-326, -311, 200, 354.75, 354.75, 200, -311, -326]
    fy = [5, 9, 9, 3, -3, -9, -9, -5]
    ax1.add_patch(Polygon(np.c_[fx, fy], closed=True, fc=FILL, ec=BLK, lw=1.0, zorder=2))
    # Ballast block inside nose (-238..-202, Y +/-6)
    ax1.add_patch(patches.Rectangle((-238, -6), 36, 12, fc=FILL2, ec=BLK, lw=0.8, hatch="///", zorder=3))
    # Main wing (X 0..155, Y -346.52..+346.52)
    ax1.add_patch(patches.Rectangle((0, -346.52), 155, 693.05, fc="#FFFFFF", ec=BLK, lw=1.2, zorder=3))
    # Main spar (X 44..48)
    ax1.add_patch(patches.Rectangle((44, -346.52), 4, 693.05, fc=FILL2, ec=BLK, lw=0.7, zorder=4))
    # 18 integral ribs
    rib_y = [7, 49, 91, 132, 160, 206, 253, 300, 346]
    for ry in rib_y:
        ax1.plot([0, 155], [ry, ry], color=DGR, lw=0.55, zorder=4)
        ax1.plot([0, 155], [-ry, -ry], color=DGR, lw=0.55, zorder=4)
    # Rear cradle pads at Y=+/-160, X=36..130
    for sgn in (1, -1):
        ax1.add_patch(patches.Rectangle((36, sgn * 160 - 8), 94, 16, fc=FILL2, ec=BLK, lw=0.7, zorder=5))
    # Tailplane (X 295.75..347.75, Y -143..+143)
    ax1.add_patch(patches.Rectangle((295.75, -143), 52, 286, fc="#FFFFFF", ec=BLK, lw=1.1, zorder=3))
    ax1.plot([311.35, 311.35], [-143, 143], color=DGR, lw=0.7, zorder=4)
    # CG symbol at X=38
    draw_cg_symbol(ax1, 38, 0, r=9.5, zorder=10)

    # Callout annotations
    ax1.annotate("3.48 mm tip\nclearance (each)", xy=(155, 348), xytext=(178, 245),
                 fontsize=8.0, color=BLK, arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax1.annotate("700 x 700 mm box", xy=(bx0 + 700, -350), xytext=(160, -325),
                 fontsize=8.2, color=DGR)
    ax1.set_title("(a) Plan View: 680.75 x 693.05 mm (vs 700 x 700 mm)", loc="left", fontsize=10, fontweight="bold", pad=8)
    ax1.set_xlabel("X, aft from wing root LE (mm)", fontsize=9.5)
    ax1.set_ylabel("Y, spanwise (mm)", fontsize=9.5)
    ax1.set_xlim(-375, 405)
    ax1.set_ylim(-385, 385)
    ax1.grid(True, color=LGR, lw=0.5, ls=":")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # --- Right: Side Elevation (Height 149 mm vs 250 mm box) ---
    ax2.set_aspect("equal")
    ax2.add_patch(patches.Rectangle((bx0, -82), 700, 250, fc="none", ec=BLK, lw=1.2, ls="--"))
    # Fuselage side (-326..354.75)
    fsx = [-326, -311, 200, 354.75, 354.75, 200, -311, -326]
    fsz = [-16, -6, -6, -3, -9, -26, -26, -21]
    ax2.add_patch(Polygon(np.c_[fsx, fsz], closed=True, fc=FILL, ec=BLK, lw=1.0, zorder=2))
    # Ballast block (-238..-202, Z -24..-12)
    ax2.add_patch(patches.Rectangle((-238, -24), 36, 12, fc=FILL2, ec=BLK, lw=0.8, hatch="///", zorder=3))
    # Hook below fuselage (X -6..30, down to Z -35)
    hx = [-4, 28, 20, 4]
    hz = [-26, -26, -35, -35]
    ax2.add_patch(Polygon(np.c_[hx, hz], closed=True, fc="#FFFFFF", ec=BLK, lw=1.0, zorder=3))
    # Wing airfoil on top (with 3 deg dihedral projected height up to Z~+24)
    wx, wz = ag03_profile(0, 0, chord=155, inc_deg=2.0)
    ax2.add_patch(Polygon(np.c_[wx, wz], closed=True, fc=FILL2, ec=BLK, lw=1.0, zorder=4))
    # Projected wingtip outline due to 3 deg dihedral (+18.16 mm)
    ax2.add_patch(Polygon(np.c_[wx, wz + 18.16], closed=True, fc="none", ec=DGR, lw=0.8, ls=":", zorder=3))
    # Tailplane at X 295.75..347.75, Z ~ -2
    ax2.add_patch(patches.Rectangle((295.75, -4), 52, 3.8, fc=FILL2, ec=BLK, lw=0.9, zorder=4))
    # Vertical fin (root 56 -> tip 48, height 112 mm, Z 2..114)
    finx = [295.75, 303.75, 351.75, 351.75]
    finz = [2, 114, 114, 2]
    ax2.add_patch(Polygon(np.c_[finx, finz], closed=True, fc="#FFFFFF", ec=BLK, lw=1.0, zorder=3))
    draw_cg_symbol(ax2, 38, -0.25, r=7.5, zorder=10)

    # Height dimension arrows
    ax2.annotate("", xy=(382, -35), xytext=(382, 114), arrowprops=dict(arrowstyle="<->", color=BLK, lw=0.9))
    ax2.text(390, 40, "149 mm\noverall", fontsize=8.3, color=BLK, va="center")
    ax2.annotate("250 mm box limit\n(101 mm margin)", xy=(100, 168), xytext=(-180, 115),
                 fontsize=8.3, color=DGR, arrowprops=dict(arrowstyle="->", color=DGR, lw=0.8))

    ax2.set_title("(b) Side Elevation: Height 149 mm incl. Hook (vs 250 mm)", loc="left", fontsize=10, fontweight="bold", pad=8)
    ax2.set_xlabel("X, aft from wing root LE (mm)", fontsize=9.5)
    ax2.set_ylabel("Z, vertical (mm)", fontsize=9.5)
    ax2.set_xlim(-365, 455)
    ax2.set_ylim(-105, 195)
    ax2.grid(True, color=LGR, lw=0.5, ls=":")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=1.2)
    fig.savefig(OUT / "V17_Box_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 3. V18_CG_Rail_bw.png — Longitudinal Balance & Launch Rail Interface
# =========================================================================
def make_v18():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(10.2, 6.2), gridspec_kw={"height_ratios": [1.0, 1.35]})

    # --- Top panel: Longitudinal Balance Side Section ---
    ax1.set_aspect("equal")
    # Fuselage forward/center box X -326 to +210
    fsx = [-326, -311, 210, 210, -311, -326]
    fsz = [-16, -6, -6, -26, -26, -21]
    ax1.add_patch(Polygon(np.c_[fsx, fsz], closed=True, fc=FILL, ec=BLK, lw=1.1, zorder=2))
    # Internal frames at -311, -278, -175, -37, 45.5, 124, 181
    for fx_pos in [-311, -278, -175, -37, 45.5, 124, 181]:
        ax1.plot([fx_pos, fx_pos], [-26, -6], color=MGR, lw=0.8, zorder=3)
    # Ballast block (-238..-202, Z -24..-12)
    ax1.add_patch(patches.Rectangle((-238, -24), 36, 12, fc=FILL2, ec=BLK, lw=1.1, hatch="///", zorder=4))
    # Hook under fuselage (X -6..30, driver point at 12, -32)
    ax1.add_patch(Polygon(np.c_[[-4, 28, 20, 4], [-26, -26, -35, -35]], closed=True, fc="#FFFFFF", ec=BLK, lw=1.1, zorder=4))
    ax1.scatter([12], [-32], color=BLK, s=22, zorder=6)
    # Wing root section & dihedral projection
    wx, wz = ag03_profile(0, 0, chord=155, inc_deg=2.0)
    ax1.add_patch(Polygon(np.c_[wx, wz], closed=True, fc=FILL2, ec=BLK, lw=1.1, zorder=4))
    ax1.add_patch(Polygon(np.c_[wx, wz + 14], closed=True, fc="none", ec=DGR, lw=0.8, ls=":", zorder=3))
    draw_cg_symbol(ax1, 38, -0.25, r=5.2, zorder=10)

    # Callouts
    ax1.annotate("Ballast: 4.452 g\n(X = -220 mm)", xy=(-220, -12), xytext=(-250, 17),
                 fontsize=8.5, fontweight="bold", color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.9))
    ax1.annotate("Root LE\n(X = 0)", xy=(0, 3), xytext=(-45, 22),
                 fontsize=8.3, color=DGR, ha="center",
                 arrowprops=dict(arrowstyle="->", color=DGR, lw=0.8))
    ax1.annotate("Target CG: X = 38 mm\n(Unballasted: 68.3 mm)", xy=(38, 6), xytext=(88, 24),
                 fontsize=8.5, fontweight="bold", color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.9))
    ax1.annotate("Hook Driver Point\n(X = 12, Z = -32 mm)", xy=(12, -33), xytext=(95, -46),
                 fontsize=8.3, color=BLK, ha="center",
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.8))
    ax1.annotate("Frame F6\n(X = 181)", xy=(181, -6), xytext=(185, 22),
                 fontsize=8.0, color=DGR, ha="center",
                 arrowprops=dict(arrowstyle="->", color=DGR, lw=0.8))

    ax1.set_title("(a) Longitudinal Balance — Side Section (Datum: Wing Root LE, X = 0)", loc="left", fontsize=10, fontweight="bold", pad=6)
    ax1.set_xlabel("X, aft from root LE (mm)", fontsize=9.2)
    ax1.set_ylabel("Z (mm)", fontsize=9.2)
    ax1.set_xlim(-340, 220)
    ax1.set_ylim(-54, 46)
    ax1.grid(True, color=LGR, lw=0.5, ls=":")
    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)

    # --- Bottom panel: Launch Rail Coordinate Interface (delta = 8.1 deg) ---
    ax2.set_aspect("equal")
    delta = np.radians(8.1)
    cg_x, cg_z = 38.0, -0.247
    h_cg = 116.0  # normal height of CG above rail plane (mm)

    def to_rail(xb, zb):
        dx = np.asarray(xb) - cg_x
        dz = np.asarray(zb) - cg_z
        # Along-rail aft s, normal height h above rail plane
        s = dx * np.cos(delta) - dz * np.sin(delta)
        h = h_cg + dx * np.sin(delta) + dz * np.cos(delta)
        return s, h

    # Draw rail plane
    ax2.axhline(0, color=BLK, lw=1.8, zorder=2)
    ax2.fill_between([-420, 420], -18, 0, color=FILL, hatch="///", edgecolor=LGR, lw=0.3, zorder=1)
    ax2.text(390, 5, "Launch rail plane (h = 0)", ha="right", va="bottom", fontsize=8.3, color=DGR)

    # Full fuselage in rail frame
    fsx_full = [-326, -311, 200, 354.75, 354.75, 200, -311, -326]
    fsz_full = [-16, -6, -6, -3, -9, -26, -26, -21]
    sx, sh = to_rail(fsx_full, fsz_full)
    ax2.add_patch(Polygon(np.c_[sx, sh], closed=True, fc=FILL, ec=BLK, lw=1.0, zorder=3))
    # Ballast in rail frame
    bx_p, bh_p = to_rail([-238, -202, -202, -238], [-24, -24, -12, -12])
    ax2.add_patch(Polygon(np.c_[bx_p, bh_p], closed=True, fc=FILL2, ec=BLK, lw=0.8, zorder=4))
    # Wing in rail frame
    wx_r, wh_r = to_rail(wx, wz)
    ax2.add_patch(Polygon(np.c_[wx_r, wh_r], closed=True, fc=FILL2, ec=BLK, lw=1.0, zorder=4))
    # Fin in rail frame
    fx_r, fh_r = to_rail([295.75, 303.75, 351.75, 351.75], [2, 114, 114, 2])
    ax2.add_patch(Polygon(np.c_[fx_r, fh_r], closed=True, fc="#FFFFFF", ec=BLK, lw=1.0, zorder=3))
    # CG in rail frame (s=0, h=116)
    draw_cg_symbol(ax2, 0, h_cg, r=6.5, zorder=10)

    # 3 Contact points & vertical support struts
    pts = [
        ("Front Cradle\n(-182, 0, -26)", -182.0, -26.0, -45),
        ("Hook Driver\n(12, 0, -32)", 12.0, -32.0, 0),
        ("Rear Cradle\n(126, +/-160, -0.7)", 126.0, -0.665, 55),
    ]
    for lbl, px, pz, xoff in pts:
        ps, ph = to_rail(px, pz)
        ax2.plot([ps, ps], [0, ph], color=BLK, lw=1.3, zorder=5)
        ax2.scatter([ps], [ph], s=42, fc="#FFFFFF", ec=BLK, lw=1.5, zorder=7)
        ax2.annotate(lbl, xy=(ps, ph * 0.45), xytext=(ps + xoff, -34),
                     fontsize=8.2, color=BLK, ha="center", va="top",
                     arrowprops=dict(arrowstyle="->", color=DGR, lw=0.75))

    ax2.set_title("(b) Launch Rail Interface Schematic (delta = gamma_rail - theta_0 = 8.1 deg; Origin: CG Normal Projection)",
                  loc="left", fontsize=10, fontweight="bold", pad=6)
    ax2.set_xlabel("Along-rail station, s (mm, aft from CG projection)", fontsize=9.2)
    ax2.set_ylabel("Normal height, h (mm)", fontsize=9.2)
    ax2.set_xlim(-410, 410)
    ax2.set_ylim(-68, 285)
    ax2.grid(True, color=LGR, lw=0.5, ls=":")
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)

    fig.tight_layout(pad=1.0)
    fig.savefig(OUT / "V18_CG_Rail_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 4. dhf_bw.png — Design History File Architecture & Traceability Workflow
# =========================================================================
def make_dhf():
    fig, ax = plt.subplots(figsize=(10.5, 5.4))
    ax.axis("off")
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 56)

    # Left container: DHF Folder Tree
    ax.add_patch(FancyBboxPatch((1.5, 3.0), 43.5, 50.0, boxstyle="round,pad=0.6",
                                fc="#FFFFFF", ec=BLK, lw=1.3))
    ax.add_patch(patches.Rectangle((1.5, 47.5), 43.5, 5.5, fc=FILL2, ec=BLK, lw=1.1))
    ax.text(23.25, 50.25, "DESIGN HISTORY FILE (DHF) — GROUP 04",
            ha="center", va="center", fontsize=9.5, fontweight="bold", color=BLK)

    folders = [
        ("01_SOLIDWORKS/", "Native assemblies & parts"),
        ("02_STEP/", "Neutral CAD & contact check"),
        ("03_Airfoils/", "AG03 & candidate .dat files"),
        ("04_Manufacturing_DXF/", "Laser-cut nesting & 1:1 PDF"),
        ("05_Mass_and_CG/", "BOM.csv & balance calculator"),
        ("06_Aerodynamic_Validation/", "XFOIL & VSPAERO polars"),
        ("07_Source_Code/", "Python 6-DOF & analysis scripts"),
        ("08_Preview/", "Orthographic views & renders"),
        ("09_Pack_and_Go/", "Frozen release archive + SHA256"),
        ("10_Simulation/", "3,000 paired MC & release logs"),
    ]
    y = 43.8
    for fname, desc in folders:
        ax.plot([4.0, 4.0], [y - 1.5, y + 1.5], color=MGR, lw=0.8)
        ax.plot([4.0, 6.2], [y, y], color=MGR, lw=0.8)
        ax.text(7.0, y, fname, fontsize=8.6, fontweight="bold", family="monospace", color=BLK, va="center")
        ax.text(27.2, y, desc, fontsize=8.0, color=DGR, va="center")
        y -= 4.2

    # Right container: Change Traceability Workflow
    ax.add_patch(FancyBboxPatch((49.5, 3.0), 49.0, 50.0, boxstyle="round,pad=0.6",
                                fc="#FFFFFF", ec=BLK, lw=1.3))
    ax.add_patch(patches.Rectangle((49.5, 47.5), 49.0, 5.5, fc=FILL2, ec=BLK, lw=1.1))
    ax.text(74.0, 50.25, "END-TO-END CHANGE TRACEABILITY LOOP",
            ha="center", va="center", fontsize=9.5, fontweight="bold", color=BLK)

    steps = [
        ("1. CAD Revision", "SolidWorks 2026 & STEP interference/contact check"),
        ("2. BOM & Mass/CG", "Update BOM.csv, ballast & inertia tensor J"),
        ("3. Aero Re-run", "XFOIL 6.99 (2D) -> VSPAERO 3.57.1 (3D thin-surface)"),
        ("4. 6-DOF & Release", "Nominal trajectory, 3,000 paired MC & cradle clearance"),
        ("5. Cross-Review & Freeze", "Peer sign-off -> Freeze.csv + SHA256 manifest"),
    ]
    sy = 41.2
    for i, (title, sub) in enumerate(steps):
        ax.add_patch(FancyBboxPatch((53.0, sy - 2.6), 37.5, 5.4, boxstyle="round,pad=0.35",
                                    fc=FILL if i == 4 else "#FFFFFF", ec=BLK, lw=1.1))
        ax.text(54.5, sy + 0.9, title, fontsize=8.8, fontweight="bold", color=BLK, va="center")
        ax.text(54.5, sy - 1.2, sub, fontsize=7.6, color=DGR, va="center")
        if i < len(steps) - 1:
            ax.annotate("", xy=(71.75, sy - 4.7), xytext=(71.75, sy - 2.7),
                        arrowprops=dict(arrowstyle="->", color=BLK, lw=1.2))
        sy -= 8.0

    # Feedback arrow on far right
    ax.annotate("", xy=(91.2, 41.2), xytext=(91.2, 9.2),
                arrowprops=dict(arrowstyle="->", color=DGR, lw=1.1, ls="--",
                                connectionstyle="arc3,rad=0.22"))
    ax.text(95.6, 25.2, "Daily Log\n09:00 Task\n16:30 Check\n17:00 Sign-off",
            rotation=90, ha="center", va="center", fontsize=7.8, color=DGR)

    # Connecting arrow between DHF and Workflow
    ax.annotate("", xy=(49.2, 28.0), xytext=(45.3, 28.0),
                arrowprops=dict(arrowstyle="<->", color=BLK, lw=1.4))

    fig.tight_layout(pad=0.4)
    fig.savefig(OUT / "dhf_bw.png", bbox_inches="tight")
    plt.close(fig)


# =========================================================================
# 5. loadpath_bw.png — Wing Structural Load Path & Joiner Technical Diagram
# =========================================================================
def make_loadpath():
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(8.8, 5.6), gridspec_kw={"height_ratios": [1.25, 1.0]})

    # --- Top: Front/Spanwise Root-Joint Section (3 deg dihedral, twin P2 joiners, 4x7.5 spar) ---
    ax1.set_aspect("equal")
    ax1.axis("off")
    ax1.set_title("(a) Wing Root Joint & Dihedral Load Path (Front Section View)", loc="left", fontsize=10, fontweight="bold", pad=4)

    # Fuselage box center (Y -9..+9, Z -26..-6)
    ax1.add_patch(patches.Rectangle((-9, -26), 18, 20, fc=FILL, ec=BLK, lw=1.2, zorder=2))
    ax1.add_patch(patches.Rectangle((-7, -24), 14, 16, fc="#FFFFFF", ec=DGR, lw=0.8, zorder=3))
    ax1.text(0, -16, "Fuselage\nBox", ha="center", va="center", fontsize=7.5, color=DGR, zorder=4)

    # Left & right continuous spars with 3 deg dihedral (exaggerated to 6 deg visually for clarity, labelled 3 deg)
    ang = np.radians(6.0)
    span_vis = 150.0
    for sgn in (-1, 1):
        ys = np.array([0, sgn * span_vis, sgn * span_vis, 0])
        zs = np.array([-4, -4 + span_vis * np.tan(ang), 3.5 + span_vis * np.tan(ang), 3.5])
        ax1.add_patch(Polygon(np.c_[ys, zs], closed=True, fc=FILL2, ec=BLK, lw=1.1, zorder=4))
        # Twin P2 joiner plates spanning Y = +/-36 mm, height 7.2 mm
        yj = np.array([0, sgn * 42, sgn * 42, 0])
        zj = np.array([-4.5, -4.5 + 42 * np.tan(ang), 4.0 + 42 * np.tan(ang), 4.0])
        ax1.add_patch(Polygon(np.c_[yj, zj], closed=True, fc="#CCCCCC", ec=BLK, lw=1.3, hatch="///", zorder=5))
        # Rib tick markers along span
        for ry in [36, 68, 102, 136]:
            rz0 = -5.5 + ry * np.tan(ang)
            ax1.plot([sgn * ry, sgn * ry], [rz0, rz0 + 11], color=DGR, lw=0.8, zorder=3)
            # Distributed 3g lift arrows
            ax1.annotate("", xy=(sgn * ry, rz0 + 23), xytext=(sgn * ry, rz0 + 11.5),
                         arrowprops=dict(arrowstyle="->", color=BLK, lw=1.0))

    # Root bending moment reaction arrows
    ax1.annotate("Distributed 3 g Lift\n(Uniform Half-Wing Screen)", xy=(-95, 29), xytext=(-148, 39),
                 fontsize=8.2, fontweight="bold", color=BLK)
    ax1.annotate("4 x 7.5 mm Continuous Balsa Spar\n(I = 140.6 mm^4, sigma = 2.83 MPa)",
                 xy=(92, 10), xytext=(52, -25), fontsize=8.0, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax1.annotate("Twin P2 Birch Ply Joiners\n(Front & Rear, 3 deg Dihedral,\nsigma = 3.07 MPa, tau = 0.043 MPa)",
                 xy=(-24, -1), xytext=(-148, -28), fontsize=8.0, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax1.text(0, 24, "Root M = 105.94 N mm", ha="center", fontsize=8.5, fontweight="bold", color=BLK)

    ax1.set_xlim(-160, 160)
    ax1.set_ylim(-38, 52)

    # --- Bottom: Chordwise Rib-Spar Slot Cross-Section ---
    ax2.set_aspect("equal")
    ax2.axis("off")
    ax2.set_title("(b) Integral Rib-Spar Slot Cross-Section (AG03, c = 155 mm)", loc="left", fontsize=10, fontweight="bold", pad=4)

    wx, wz = ag03_profile(0, 0, chord=155.0, inc_deg=0.0)
    ax2.add_patch(Polygon(np.c_[wx, wz], closed=True, fc=FILL, ec=BLK, lw=1.2, zorder=2))
    # Continuous vertical spar 4 x 7.5 mm at X = 44..48
    ax2.add_patch(patches.Rectangle((44, 0.30), 4.0, 7.5, fc="#BBBBBB", ec=BLK, lw=1.2, hatch="///", zorder=4))
    # P2 joiner side outline
    ax2.add_patch(patches.Rectangle((42.5, 0.45), 7.0, 7.2, fc="none", ec=DGR, lw=0.9, ls="--", zorder=5))

    ax2.annotate("Top-slotted integral rib\n(4 x 7.5 mm spar; 0.11 mm top clearance)",
                 xy=(46, 7.8), xytext=(62, 16.5), fontsize=8.2, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax2.annotate("Unbroken bottom bridge\n>= 1.91 mm (do not cut through)",
                 xy=(46, 0.0), xytext=(58, -14.5), fontsize=8.2, color=BLK,
                 arrowprops=dict(arrowstyle="->", color=BLK, lw=0.85))
    ax2.annotate("B4 LE (4 mm)", xy=(2, 2), xytext=(-14, 14), fontsize=8.0, color=DGR,
                 arrowprops=dict(arrowstyle="->", color=DGR, lw=0.75))
    ax2.annotate("TE", xy=(155, 0), xytext=(152, 12), fontsize=8.0, color=DGR,
                 arrowprops=dict(arrowstyle="->", color=DGR, lw=0.75))

    ax2.set_xlim(-22, 168)
    ax2.set_ylim(-20, 26)

    fig.tight_layout(pad=0.8)
    fig.savefig(OUT / "loadpath_bw.png", bbox_inches="tight")
    plt.close(fig)


if __name__ == "__main__":
    make_v01()
    make_v17()
    make_v18()
    make_dhf()
    make_loadpath()
    print("All 5 monochrome engineering CAD drawings generated in:", OUT)
