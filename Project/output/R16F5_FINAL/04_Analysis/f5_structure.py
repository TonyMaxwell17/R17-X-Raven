import numpy as np, pandas as pd
from f5_config import HERE, F5_PARAMS, load_f5_mass
from f5_flight import *

# Structural screening for R16-F5 (wing spar, P2 joiners, rear shoe & pad, forward co-pin HookBase + 3-frame box, tail boom)
P = config_f5()
M = P[0] * 0.001
W = M * g
L_wing = 347.0
I_spar = 4.0 * 7.5 ** 3 / 12.0

rows = []
for n in [1, 2, 3, 4]:
    for E in [2000, 4000]:
        load = W * n / 2.0
        mom = load * L_wing / 2.0
        rows.append([n, E, load, mom, mom * 3.75 / I_spar, load * L_wing ** 3 / (8.0 * E * I_spar),
                     mom / (2 * 36 * 7.2 * 4.8), mom / (2 * 2 * 7.2 ** 2 / 6.0),
                     1.5 * load / (4.0 * 7.5), load / (2 * 133.0)])
ldf = pd.DataFrame(rows, columns='n E_MPa N M_Nmm stress_MPa tip_mm bondAvg_MPa plyBend_MPa shear_MPa seatAvg_MPa'.split())
ldf.to_csv(HERE / 'loads_f5.csv', index=False)
print("=== F5 3g WING STRUCTURAL SCREENING (E=2000 MPa) ===")
print(ldf[ldf.n == 3].round(4).to_string(index=False))

# Forward co-pin HookBase (-200..-164, 36x16x2 P2) & 3-frame shear box (DriveFrameF -194, Frame2 -175, DriveFrameA -166)
# Worst launch pull @ 4 m/s, 10 m/s^2 + braking snag estimate (4.1 N)
rdf = pd.read_csv(HERE / 'reaction_f5.csv')
r_nom = rdf[(rdf.mu == 0.0) & (rdf.v == 4.0) & (rdf.a == 5.0)].iloc[0]
r_10 = rdf[(rdf.mu == 0.0) & (rdf.v == 4.0) & (rdf.a == 10.0)].iloc[0]
F_nom, Nf_nom, Nr_nom = r_nom['drive'], r_nom['front'], r_nom['rear']
F_10, Nf_10, Nr_10 = r_10['drive'], r_10['front'], r_10['rear']
A_hookbase = 36.0 * 16.0  # 576 mm^2
# Eccentricity of hook force point (Z=-32) below HookBase-Belly glue line (Z=-26): e_z = 6 mm
# Peel moment on HookBase = F * 6 mm, section modulus of 36x16 bond area W_bond = 16 * 36^2 / 6 = 3456 mm^3
W_bond = 16.0 * 36.0 ** 2 / 6.0
tau_nom = F_nom / A_hookbase
peel_nom = (F_nom * 6.0) / W_bond
tau_10 = F_10 / A_hookbase
peel_10 = (F_10 * 6.0) / W_bond
# Braking lock-up 100 m/s^2 worst-case equivalent load (4.15 N)
F_lock = M * 100.0
tau_lock = F_lock / A_hookbase
peel_lock = (F_lock * 6.0) / W_bond
# Transfer from Belly into 3 frames (DriveFrameF/Frame2/DriveFrameA) + 2 Side walls (2 * 36 * 1 = 72 mm^2 wall edge)
# Side-wall glue area across 3 frames: 3 frames * 2 sides * (18 mm * 2 mm) = 216 mm^2
tau_frames_10 = (F_10 + Nf_10) / 216.0

# Rear extended B4 Shoe (18x16 mm, total height 9.15 mm below wing, 8.15 mm below Pad):
# Load Nr_nom = 0.635 N (0.318 N per side), plus friction side-kick 0.2*Nr = 0.064 N per side
Nr_side = Nr_nom / 2.0
p_shoe = Nr_side / (18.0 * 16.0) # average compression MPa
M_shoe_drag = (0.2 * Nr_side) * 8.15 # N*mm friction moment on 18x16 bond to Pad
peel_shoe = M_shoe_drag / (16.0 * 18.0 ** 2 / 6.0)

print(f"\n=== F5 FORWARD CO-PIN & EXTENDED SHOE STRESS SCREENING ===")
print(f"HookBase (36x16=576 mm2) @4m/s,5m/s2  (F={F_nom:.3f}N, Nf={Nf_nom:.3f}N): avg shear={tau_nom:.5f} MPa, peel={peel_nom:.5f} MPa")
print(f"HookBase (36x16=576 mm2) @4m/s,10m/s2 (F={F_10:.3f}N, Nf={Nf_10:.3f}N): avg shear={tau_10:.5f} MPa, peel={peel_10:.5f} MPa, 3-frame bond={tau_frames_10:.5f} MPa")
print(f"HookBase lock-up check   (F={F_lock:.2f}N @ 100m/s2): avg shear={tau_lock:.4f} MPa, peel={peel_lock:.4f} MPa (verify on test coupon!)")
print(f"Extended Shoe (18x16, h=8.15mm below Pad) @Nr/2={Nr_side:.3f}N: avg bearing={p_shoe:.5f} MPa, mu=0.2 bond peel={peel_shoe:.5f} MPa")

# Critical flight trace summary + pitch & span Cl output
d = pd.read_csv(HERE / 'F5_trace.csv')
k = d['margin'].idxmin()
print("\n=== F5 NOMINAL FLIGHT KEY STATIONS ===")
print(d.loc[[0, d['H'].idxmax(), d['V'].idxmin(), k, min(1200, len(d)-2), len(d)-2],
            ['time', 'H', 'V', 'alphaW', 'gamma', 'q', 'margin', 'adot']].round(4).to_string())

r_ht = 0.286 * 0.052 / 0.10757
vh = r_ht * 270.0 / 155.0
q_df = pd.DataFrame({
    'a': grid, 'CL': base4[:, 0], 'CmLE': base4[:, 3], 'ct': base4[:, 5],
    'Cm25wing': base4[:, 3] + 0.25 * base4[:, 4] + vh * base4[:, 5],
    'CmCG': [aero_f5(P, 4.0, x, 0.0, True)[2] for x in grid]
})
q_df.to_csv(HERE / 'pitch_f5.csv', index=False)
a_crit = d.loc[k, 'alpha']
span_row = np.array([np.interp(a_crit, grid, b) for b in base4.T[7:]])
np.savetxt(HERE / 'critical_span_f5.csv', span_row)
print(f"Critical t={d.loc[k,'time']:.3f}s: alphaW={d.loc[k,'alphaW']:.3f} deg, peak span Cl={span_row.max():.4f}, margin={d.loc[k,'margin']:.4f}")
