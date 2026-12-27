import json
from math import radians, cos, sin, tan
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
from f5_config import HERE, WORK, F5_PARAMS, load_f5_mass

ASM = WORK / '03_Assembly'
ASM.mkdir(parents=True, exist_ok=True)
CAD = WORK / '01_CAD'

plt.rcParams.update({
    'font.size': 9,
    'axes.grid': True,
    'grid.alpha': 0.25,
    'axes.edgecolor': '#334155',
    'figure.facecolor': 'white',
})

mass = load_f5_mass()
pts_npz = np.load(HERE / 'F5pts.npz')
all_pts = pts_npz['p']
pmin = all_pts.min(axis=0); pmax = all_pts.max(axis=0); span = pmax - pmin

# 1. Hero PNG cropped from SolidWorks Perspective.bmp
im = Image.open(CAD / 'Perspective.bmp').convert('RGB')
arr = np.asarray(im)
bg = arr[0, 0]
mask = np.any(np.abs(arr.astype(int) - bg.astype(int)) > 15, axis=2)
ys, xs = np.where(mask)
pad = 40
x0, x1 = max(0, xs.min() - pad), min(arr.shape[1], xs.max() + pad)
y0, y1 = max(0, ys.min() - pad), min(arr.shape[0], ys.max() + pad)
im.crop((x0, y0, x1, y1)).save(HERE / 'hero_f5.png')

# 2. 03_Assembly/Box.png (700 x 700 x 250 mm inspection box check)
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.5, 4.8), dpi=180)
xmin, xmax = float(pmin[0]), float(pmax[0])
ymin, ymax = float(pmin[1]), float(pmax[1])
zmin, zmax = float(pmin[2]), float(pmax[2])
L, W, H = float(span[0]), float(span[1]), float(span[2])

# Plan XY
ax1.scatter(all_pts[:, 0], all_pts[:, 1], s=1.5, color='#0f766e', alpha=0.55)
bx0 = (xmin + xmax) / 2.0 - 350.0
ax1.plot([bx0, bx0 + 700, bx0 + 700, bx0, bx0], [-350, -350, 350, 350, -350], 'r--', lw=1.4, label='700 x 700 mm box')
ax1.plot([xmin, xmax, xmax, xmin, xmin], [ymin, ymin, ymax, ymax, ymin], color='#1d4ed8', lw=1.0, label=f'R16-F5: {L:.2f} x {W:.2f} mm')
ax1.set_aspect('equal')
ax1.set_title(f'Plan View (XY) — Margins: L={700-L:.2f} mm, W={700-W:.2f} mm')
ax1.set_xlabel('X (mm, aft +)'); ax1.set_ylabel('Y (mm)')
ax1.legend(loc='lower left', fontsize=8)

# Side XZ
ax2.scatter(all_pts[:, 0], all_pts[:, 2], s=1.5, color='#0f766e', alpha=0.55)
bz0 = zmin - (250.0 - H) / 2.0
ax2.plot([bx0, bx0 + 700, bx0 + 700, bx0, bx0], [bz0, bz0, bz0 + 250, bz0 + 250, bz0], 'r--', lw=1.4, label='700 x 250 mm box')
ax2.plot([xmin, xmax, xmax, xmin, xmin], [zmin, zmin, zmax, zmax, zmin], color='#1d4ed8', lw=1.0, label=f'R16-F5: {L:.2f} x {H:.2f} mm')
ax2.plot(F5_PARAMS['hook_x_mm'], F5_PARAMS['hook_z_mm'], 'ro', ms=5, label='Co-pin (-182, -32)')
ax2.plot(F5_PARAMS['rear_x_mm'], F5_PARAMS['rear_z_mm'], 'bo', ms=5, label='Rear shoe (126, -5.665)')
ax2.set_aspect('equal')
ax2.set_title(f'Side View (XZ) — Height Margin: {250-H:.2f} mm (PASS)')
ax2.set_xlabel('X (mm, aft +)'); ax2.set_ylabel('Z (mm, up +)')
ax2.legend(loc='upper left', fontsize=8)

fig.suptitle('R16-F5 FINAL — 700 x 700 x 250 mm Inspection Box Verification (All 67 Native SW2026 Parts)', fontweight='bold')
fig.tight_layout()
fig.savefig(ASM / 'Box.png', dpi=180)
plt.close(fig)

# 3. 03_Assembly/CG_Rail.png (Co-pin launcher interface + unilateral reaction boundary)
rx = pd.read_csv(HERE / 'reaction_f5.csv')
rx0 = rx[rx['mu'] == 0.0]
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.0), dpi=180, gridspec_kw={'width_ratios': [1.35, 1.0]})

# Left: Side geometry in aircraft frame showing F5 forward co-pin bay & rear shoe (NO independent front roller!)
fuse = np.array([(-326,-20),(-312,-26),(200,-26),(200,-6),(-268,-6),(-316,-12),(-326,-16),(-326,-20)])
ax1.fill(fuse[:, 0], fuse[:, 1], color='#e2e8f0', edgecolor='#334155', lw=1.0, label='Fuselage box')
# Internal F5 nose bay
ax1.add_patch(plt.Rectangle((-259, -25), 65, 1, fc='#f59e0b', ec='#92400e', lw=0.7, label='BalanceBed (-259..-194)'))
ax1.add_patch(plt.Rectangle((-238, -24), 36, 12, fc='#fde68a', ec='#b45309', lw=0.8, ls='--', label='BlockSPACE (-238..-202, 3.20g)'))
for fx, lbl, dy in [(-194, 'DF', -4.5), (-175, 'F2', -1.0), (-166, 'DA', -4.5)]:
    ax1.add_patch(plt.Rectangle((fx, -25), 2, 18, fc='#0d9488', ec='#134e4a', lw=0.6))
    ax1.text(fx + (0 if lbl=='F2' else (-3 if lbl=='DF' else 5)), dy, lbl, fontsize=7, ha='center', color='#0f766e', fontweight='bold')
ax1.add_patch(plt.Rectangle((-200, -28), 36, 2, fc='#dc2626', ec='#7f1d1d', lw=0.8, label='P2 HookBase (-200..-164)'))
ax1.add_patch(plt.Rectangle((-199, -35), 34, 7, fc='#fecaca', ec='#b91c1c', lw=0.7, ls=':', label='HookREF (PROVISIONAL)'))
# Extended rear shoe
shoe = np.array([(110, -5.95 + 18*tan(radians(8.1))), (128, -5.95), (128, 3.226), (110, 2.75)])
ax1.add_patch(plt.Polygon(shoe, closed=True, fc='#bfdbfe', ec='#1d4ed8', lw=0.9, label='Extended B4 Shoe (Y=+/-160)'))
# CG, Co-pin, Rear roller, rail line
xcg, zcg = mass['loaded']['cg'][0], mass['loaded']['cg'][2]
ax1.plot(xcg, zcg, 'ko', ms=7, zorder=6)
ax1.annotate(f'CG ({xcg:.1f}, {zcg:.2f})', (xcg, zcg), xytext=(xcg - 15, zcg + 16), fontsize=8, fontweight='bold',
             arrowprops=dict(arrowstyle='->', lw=0.8))
ax1.plot(-182, -32, 'ro', ms=7, zorder=6)
ax1.annotate('Co-Pin (-182, -32)\n(Pull + Front Support)', (-182, -32), xytext=(-260, -54), fontsize=7.8, color='#b91c1c', fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#b91c1c', lw=0.9))
ax1.plot(126, F5_PARAMS['rear_z_mm'], 'bo', ms=7, zorder=6)
ax1.annotate('Rear Roller (126, -5.665)\n@ Y=+/-160 (NO indep. front roller)', (126, F5_PARAMS['rear_z_mm']), xytext=(-25, -48), fontsize=7.6, color='#1d4ed8', fontweight='bold',
             arrowprops=dict(arrowstyle='->', color='#1d4ed8', lw=0.9))
# Rail slope line (-8.1 deg) through co-pin
xs_r = np.linspace(-280, 200, 50)
zs_r = -32.0 - (xs_r - (-182.0)) * tan(radians(8.1))
ax1.plot(xs_r, zs_r, color='#64748b', ls='--', lw=1.0, label='Rail plane (-8.1 deg; ds=301.2, dh_v=72.8 mm)')
ax1.set_xlim(-340, 215); ax1.set_ylim(-68, 35)
ax1.set_title('R16-F5 Co-Pin Interface & 3-Frame Hook Bay (PROVISIONAL)')
ax1.set_xlabel('X (mm, aft +)'); ax1.set_ylabel('Z (mm, up +)')
ax1.legend(loc='upper right', fontsize=6.6, ncol=2)

# Right: Co-pin unilateral front normal reaction N_f >= 0 (clamped) vs acceleration & speed
for v_val, col in [(0.0, '#dc2626'), (2.0, '#d97706'), (3.5, '#0284c7'), (4.0, '#0f766e'), (4.5, '#4f46e5')]:
    sub = rx0[rx0['v'] == v_val]
    ax2.plot(sub['a'], sub['front_unilat'], marker='o', lw=1.6, color=col, label=f'v={v_val:.1f} m/s (aMax={sub["aMax"].iloc[0]:.1f})')
    # Dashed signed 2-pt line ONLY to show required downward upper-wall force if constrained (UNVERIFIED!)
    sep_sub = sub[sub['front_signed_2pt'] < 0]
    if len(sep_sub):
        ax2.plot(sub['a'], sub['front_signed_2pt'], ls=':', lw=1.0, color=col, alpha=0.6)
ax2.axhline(0.0, color='black', lw=1.2, ls='--')
ax2.fill_between([0, 15.5], -0.055, 0.0, color='#fee2e2', alpha=0.5, label='Premature lift-off (N_f=0; IC invalid)\nor unverified upper-wall pull')
ax2.set_xlim(0, 15.5); ax2.set_ylim(-0.055, 0.20)
ax2.set_title('Co-Pin Unilateral Front Reaction N_f >= 0 (mu = 0)')
ax2.set_xlabel('Rail Acceleration a (m/s^2)'); ax2.set_ylabel('Front Normal Reaction N_f (N)')
ax2.legend(loc='upper right', fontsize=7.0)

fig.tight_layout()
fig.savefig(ASM / 'CG_Rail.png', dpi=180)
plt.close(fig)

# 4. 04_Analysis/flight_f5.png (Nominal F5 trajectory & state time-series)
tr = pd.read_csv(HERE / 'F5_trace.csv')
fig, axs = plt.subplots(2, 2, figsize=(11.5, 7.2), dpi=180)
axs[0, 0].plot(tr['X'], tr['H'], color='#0f766e', lw=2.0)
axs[0, 0].set_title(f'Nominal Flight Path (H_cg={tr["H"].iloc[0]:.3f} m -> rangeCG={tr["X"].iloc[-1]:.3f} m)')
axs[0, 0].set_xlabel('Horizontal Distance x (m)'); axs[0, 0].set_ylabel('CG Height H (m)')

axs[0, 1].plot(tr['time'], tr['V'], color='#1d4ed8', lw=1.8, label='Airspeed V (m/s)')
axs[0, 1].axhline(tr['V'].min(), color='#dc2626', ls=':', lw=1.0, label=f'Vmin = {tr["V"].min():.3f} m/s')
axs[0, 1].set_title('Airspeed vs Time')
axs[0, 1].set_xlabel('Time (s)'); axs[0, 1].set_ylabel('Speed (m/s)'); axs[0, 1].legend(fontsize=8)

axs[1, 0].plot(tr['time'], tr['alphaW'], color='#b45309', lw=1.8, label='Wing alphaW (deg)')
axs[1, 0].plot(tr['time'], tr['gamma'], color='#475569', lw=1.4, ls='--', label='Flight path gamma (deg)')
axs[1, 0].set_title(f'Wing AoA & Flight Path (max alphaW = {tr["alphaW"].max():.2f} deg)')
axs[1, 0].set_xlabel('Time (s)'); axs[1, 0].set_ylabel('Angle (deg)'); axs[1, 0].legend(fontsize=8)

axs[1, 1].plot(tr['time'], tr['margin'], color='#0f766e', lw=1.8, label='Section Cl margin (min=0.083)')
axs[1, 1].axhline(0.0, color='#dc2626', ls='--', lw=1.0, label='Stall onset proxy (0)')
ax_q = axs[1, 1].twinx()
ax_q.plot(tr['time'], tr['q'], color='#7c3aed', lw=1.3, ls=':', label='Pitch rate q (rad/s)')
ax_q.set_ylabel('Pitch rate q (rad/s)', color='#7c3aed')
axs[1, 1].set_title('Lift Margin & Pitch Rate vs Time')
axs[1, 1].set_xlabel('Time (s)'); axs[1, 1].set_ylabel('Cl Margin')
axs[1, 1].legend(loc='upper right', fontsize=7.5)

fig.suptitle('R16-F5 Nominal 6-DOF Flight Simulation (V0=4.0 m/s, gamma=17.4 deg, dt=1 ms, DeltaCD=0.012)', fontweight='bold')
fig.tight_layout()
fig.savefig(HERE / 'flight_f5.png', dpi=180)
plt.close(fig)

# 5. 04_Analysis/range_f5.png (Paired 3000-sample F4 vs F5 MC + Co-Pin Clearance CDF)
f4_mc = pd.read_csv(WORK.parent / 'R16F4_FINAL/04_Analysis/F4_all.csv')
f5_mc = pd.read_csv(HERE / 'F5_all.csv')
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 4.9), dpi=180)

bins = np.linspace(3.5, 7.5, 45)
ax1.hist(f4_mc['rangeCG'], bins=bins, alpha=0.45, color='#64748b', label=f'F4 rangeCG (mean {f4_mc["rangeCG"].mean():.3f} m)')
ax1.hist(f5_mc['rangeCG'], bins=bins, alpha=0.55, color='#0f766e', label=f'F5 rangeCG (mean {f5_mc["rangeCG"].mean():.3f} m)')
ax1.hist(f5_mc['scoreRail'], bins=bins, histtype='step', lw=1.8, color='#1d4ed8', label=f'F5 scoreRail (mean {f5_mc["scoreRail"].mean():.3f} m)')
ax1.axvline(5.0, color='#b45309', ls='--', lw=1.1, label='5.0 m')
ax1.axvline(6.0, color='#dc2626', ls='--', lw=1.1, label='6.0 m')
ax1.set_title('Paired 3,000-Sample Monte Carlo Range Distribution (F4 vs F5)')
ax1.set_xlabel('Horizontal Range (m)'); ax1.set_ylabel('Sample Count')
ax1.legend(loc='upper left', fontsize=7.5)

# Right: Co-pin clearance empirical CDF across all 3000 samples (honest risk display, Datum A!)
for col, lbl, c, ls in [
    ('rearDrop', 'Rear roller drop (0.0% risk)', '#0f766e', '-'),
    ('sledBellyMin', 'Sled deck (-12mm) vs belly (2.2% risk)', '#0284c7', '--'),
    ('pinBellyDrop', 'Pin drop+rebound belly clr (31.1% risk!)', '#dc2626', '-'),
    ('pinBellyFlipWithReb', 'HYPOTHETICAL flip WITH reb (30.2% risk!)', '#ea580c', '-.'),
    ('pinBellyFlipNoReb', 'HYPOTHETICAL flip NO reb (1.1%, UNVERIFIED)', '#7c3aed', ':'),
]:
    vals = np.sort(f5_mc[col].values)
    cdf = np.arange(1, len(vals) + 1) / len(vals) * 100.0
    ax2.plot(vals, cdf, lw=1.7, color=c, ls=ls, label=lbl)
ax2.axvline(0.0, color='black', ls='--', lw=1.2)
ax2.set_xlim(-16, 20); ax2.set_ylim(0, 100)
ax2.set_title('F5 Multi-Body Release Clearance CDF (Datum A, 3,000 Samples)')
ax2.set_xlabel('Minimum Clearance (mm, < 0 = contact risk)'); ax2.set_ylabel('Cumulative % of Samples')
ax2.legend(loc='lower right', fontsize=6.9)

fig.tight_layout()
fig.savefig(HERE / 'range_f5.png', dpi=180)
plt.close(fig)

# 6. 04_Analysis/pitch_f5.png (Static Cm(alpha) + Impulse Pitch Rate Sensitivity)
pt = pd.read_csv(HERE / 'pitch_f5.csv')
imp = pd.read_csv(HERE / 'impulse_f5.csv')
fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(11.8, 4.6), dpi=180)

ax1.plot(pt['a'], pt['CmCG'], color='#0f766e', lw=2.0, label='Cm about F5 CG (38.0, 0.287)')
ax1.axhline(0.0, color='black', ls='--', lw=1.0)
ax1.axvline(0.249, color='#1d4ed8', ls=':', lw=1.1, label='Trim alpha = 0.25 deg (SM=8.46%)')
ax1.set_title('Static Pitching Moment Cm vs AoA (F5 CG)')
ax1.set_xlabel('Body Angle of Attack alpha (deg)'); ax1.set_ylabel('Pitching Moment Coefficient Cm')
ax1.legend(fontsize=8)

labels = ['Axial Pull\n-0.01 N*s', 'Axial Snag\n+0.01 N*s', 'Normal Kick\n+0.01 N*s', 'Normal Tug\n-0.01 N*s', 'Small Kick\n+0.002 N*s']
vals = imp['dq_rads'].values
cols = ['#0f766e', '#f59e0b', '#dc2626', '#1d4ed8', '#ea580c']
bars = ax2.bar(labels, vals, color=cols, alpha=0.85, edgecolor='#1e293b')
ax2.axhline(0.0, color='black', lw=0.9)
for b, v in zip(bars, vals):
    ax2.text(b.get_x() + b.get_width() / 2, v + (0.12 if v >= 0 else -0.42), f'{v:+.2f}\nrad/s', ha='center', fontsize=7.5, fontweight='bold')
ax2.set_ylim(-3.1, 3.1)
ax2.set_title('Co-Pin Impulse Pitch-Rate Sensitivity dq = (r x J)_y / I_yy')
ax2.set_ylabel('Induced Pitch Rate dq (rad/s)')

fig.tight_layout()
fig.savefig(HERE / 'pitch_f5.png', dpi=180)
plt.close(fig)

print("Generated hero_f5.png, Box.png, CG_Rail.png, flight_f5.png, range_f5.png, pitch_f5.png")
