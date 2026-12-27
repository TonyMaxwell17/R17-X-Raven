import numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from pathlib import Path

src = Path(r"C:\Users\18008\Desktop\Aerospace\Group04_PDR\work\sources\Sources\R16F4_FINAL\04_Analysis")
out = Path(r"C:\Users\18008\Desktop\Aerospace\Group04_PDR\work\eng_figs")
out.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'axes.spines.right': False, 'axes.spines.top': False,
                      'axes.titleweight': 'bold', 'font.size': 11, 'axes.unicode_minus': False})
C = '#007c76'; K = '#be5223'; G = '#68839d'

# --- V19 replacement: flight response F vs F4, 3x2 ---
f, ax = plt.subplots(3, 2, figsize=(11, 8.6))
for key, c in [('F', G), ('F4', C)]:
    d = pd.read_csv(src / (key + '_trace.csv'))
    cols = ['H', 'V', 'alphaW', 'pitch', 'q', 'margin']
    titles = ['CG height (m)', 'Airspeed (m/s)', 'Wing angle of attack (deg)',
              'Pitch angle (deg)', 'Pitch rate (rad/s)', 'Local lift margin (-)']
    xlab = ['CG horizontal travel (m)', 'Time after release (s)']
    for a, col, title in zip(ax.ravel(), cols, titles):
        a.plot(d.X if col == 'H' else d.time, d[col], label=key, color=c, lw=2)
        a.set_title(title, loc='left'); a.grid(alpha=.13)
        a.set_xlabel('CG horizontal travel (m)' if col == 'H' else 'Time after release (s)')
    if key == 'F4':
        for a in ax.ravel():
            a.axvspan(.456, .741, color='#edb57f', alpha=.19)
ax[0, 0].legend(); ax[2, 1].axhline(0, color=K, lw=1)
f.tight_layout(pad=1.2)
f.savefig(out / 'V19_flight_en.png', dpi=165, bbox_inches='tight'); plt.close(f)

# --- V20 replacement: static Cm and section Cl ---
f, ax = plt.subplots(1, 2, figsize=(11, 3.5))
d = pd.read_csv(src / 'pitch.csv')
ax[0].plot(d.a, d.CmCG, 'o-', color=C)
ax[0].axhline(0, color=G)
ax[0].set_xlabel('Body angle of attack (deg)')
ax[0].set_title('Static pitching moment about CG, 4 m/s')
ax[0].grid(alpha=.15)
d = np.loadtxt(src / 'critical_span.csv')
ax[1].plot(np.arange(1, 57), d, color=C)
ax[1].axhline(.9279, color=K)
ax[1].set_title('Sectional Cl at 0.741 s vs screening limit')
ax[1].set_xlabel('Section index (28 / 29 = root)')
ax[1].grid(alpha=.15)
f.tight_layout(pad=1.2)
f.savefig(out / 'V20_pitch_en.png', dpi=165, bbox_inches='tight'); plt.close(f)

# --- V21 replacement: range CG distribution and survival ---
f, ax = plt.subplots(1, 2, figsize=(11, 3.5))
for key, c in [('F', G), ('F4', C)]:
    d = pd.read_csv(src / (key + '_MC.csv'))
    ax[0].hist(d.rangeCG, bins=np.arange(2.5, 8, .12), color=c, label=key, alpha=.55)
    a = np.sort(d.rangeCG)
    ax[1].plot(a, 100 * np.arange(3000, 0, -1) / 3000, color=c, label=key)
for a, t in zip(ax, ['First-contact distance, occurrences', 'Share reaching each distance (%)']):
    a.grid(alpha=.15); a.set_title(t, loc='left')
    a.set_xlabel('Distance from CG vertical at release (m)'); a.legend()
f.tight_layout(pad=1.2)
f.savefig(out / 'V21_range_en.png', dpi=165, bbox_inches='tight'); plt.close(f)

print('done')
