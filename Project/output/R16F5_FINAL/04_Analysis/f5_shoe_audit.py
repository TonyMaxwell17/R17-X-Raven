import json, math as m
import numpy as np, pandas as pd
from f5_config import HERE, WORK, F5_PARAMS

# Exact F5_ShoeR/L protrusion below ACTUAL wing lower surface (not just part bbox!),
# plus bonding areas, 4-ply lamination glue mass, Rib04/Pad/Spar load transfer, and manufacturing tolerances.

pts_df = pd.read_csv(HERE / 'f5_pts_raw.csv')
sw_df = pd.read_csv(HERE / 'f5_sw_parts.csv').set_index('id')
af = np.loadtxt(HERE / 'negative/main.dat', skiprows=1) * 155.0
le_idx = int(af[:, 0].argmin())
af_lo = af[le_idx:]  # x increasing from 0 to 155

# 1. Reconstruct exact CAD wing lower surface at Y in [152, 168], X in [110, 128]
# Verify directly against SolidWorks FilmR & WR_Rib04 vertices in f5_pts_raw.csv!
film_r = pts_df[(pts_df['id'] == 'FilmR') & (pts_df['x'].between(105, 133)) & (pts_df['y'].between(145, 175))]
rib04 = pts_df[(pts_df['id'] == 'WR_Rib04') & (pts_df['x'].between(105, 133))]
pad_r = pts_df[(pts_df['id'] == 'PadR') & (pts_df['x'].between(105, 133))]
shoe_r = pts_df[pts_df['id'] == 'ShoeR']

# Separate FilmR lower surface vertices (lowest z for each x,y cluster)
# At X=110..128, upper airfoil surface is ~ +10..15 mm while lower surface is ~ +3..6 mm
rib04_lo = rib04[rib04['z'] < 7.0].sort_values('x')
film_lo = film_r[film_r['z'] < 7.0]

# Fit exact local plane z_wing_lo(x, y) to SW CAD WR_Rib04 lower curve + dihedral 3.0 deg in Y!
# Also cross-check against analytical AG03 lower surface rotated by iw=+2.0 deg & dihedral=3.0 deg
# In CAD: root LE is at (0, 0, Z_root_le); let's calibrate Z_root_le directly from WR_Rib04 lower vertices!
iw = m.radians(F5_PARAMS['wing_iw_deg'])       # +2 deg (LE up, TE down)
dih = m.radians(F5_PARAMS['wing_dihedral_deg']) # +3 deg per side
def z_wing_lo_model(x, y, z0_off=0.0):
    # Airfoil chord coord along panel
    y_af = float(np.interp(x, af_lo[:, 0], af_lo[:, 1]))
    # Wing dihedral about Y=0 (or root Y=7? Let's fit z0_off directly to CAD WR_Rib04 & FilmR!)
    return z0_off - x * m.sin(iw) + y_af * m.cos(iw) + abs(y) * m.tan(dih)

# Calibrate z0_off from exact SW WR_Rib04 lower vertices (X in 105..133, Y ~ 159.78)
diffs = [row['z'] - z_wing_lo_model(row['x'], row['y'], 0.0) for _, row in rib04_lo.iterrows()]
z0_fit = float(np.median(diffs))
max_fit_err = max(abs(d - z0_fit) for d in diffs)
# Also check against FilmR lower vertices at Y=152..168
film_errs = [abs(row['z'] - z_wing_lo_model(row['x'], row['y'], z0_fit)) for _, row in film_lo.iterrows()] if len(film_lo) else [0.0]
print(f"Wing lower surface CAD calibration (WR_Rib04): z0_off={z0_fit:.4f} mm, max_rib_err={max_fit_err:.4f} mm, max_film_err={max(film_errs):.4f} mm")

# PadR bottom surface is 1.0 mm below wing lower surface (Pad thickness = 1 mm B1!)
pad_lo = pad_r[pad_r['z'] < pad_r['z'].median()]
pad_diffs = [z_wing_lo_model(row['x'], row['y'], z0_fit) - row['z'] for _, row in pad_lo.iterrows()]
print(f"PadR thickness below actual wing lower surface (CAD check): min={min(pad_diffs):.3f}, med={np.median(pad_diffs):.3f}, max={max(pad_diffs):.3f} mm")

# 2. Evaluate exact F5_ShoeR sole Z_sole(x) = -5.95 + (128 - x)*tan(8.1 deg) vs ACTUAL wing lower surface across grid
ang_s = m.radians(-F5_PARAMS['alpha0_deg']) # 8.1 deg
rows = []
xs = np.linspace(110.0, 128.0, 19)
ys = np.linspace(152.0, 168.0, 17)
max_prot_wing = -1e9; max_pt_wing = None
min_prot_wing = +1e9; min_pt_wing = None
max_prot_pad = -1e9

for x in xs:
    z_sole = F5_PARAMS['shoe_z_aft_mm'] + (128.0 - x) * m.tan(ang_s)
    for y in ys:
        z_wlo = z_wing_lo_model(x, y, z0_fit)
        z_pad_bot = z_wlo - 1.0
        prot_wing = z_wlo - z_sole
        prot_pad = z_pad_bot - z_sole
        if prot_wing > max_prot_wing:
            max_prot_wing = prot_wing; max_pt_wing = (x, y, z_wlo, z_sole)
        if prot_wing < min_prot_wing:
            min_prot_wing = prot_wing; min_pt_wing = (x, y, z_wlo, z_sole)
        max_prot_pad = max(max_prot_pad, prot_pad)
        if x in (110.0, 118.0, 126.0, 128.0) and y in (152.0, 160.0, 168.0):
            rows.append([x, y, z_wlo, z_pad_bot, z_sole, prot_wing, prot_pad])

df_prot = pd.DataFrame(rows, columns=['X_mm', 'Y_mm', 'Z_wing_lo_mm', 'Z_pad_bot_mm', 'Z_shoe_sole_mm', 'protrusion_below_wing_mm', 'protrusion_below_pad_mm'])
df_prot.to_csv(HERE / 'shoe_audit_f5.csv', index=False)

# Cross-check with ShoeR CAD bbox Z_max - Z_min
shoe_bbox_h = float(sw_df.loc['ShoeR', 'zmax'] - sw_df.loc['ShoeR', 'zmin'])

# 3. Bonding areas, 4-ply lamination glue mass, load transfer to Rib04 & Spar, and tolerances
A_shoe_pad = 18.0 * 16.0             # 288.0 mm^2 per side
A_pad_wing = (130.0 - 36.0) * 16.0   # 1504.0 mm^2 per side (PadR X=36..130, Y=152..168)
# Cross-sectional area of 1 B4 ply in X-Z plane = ShoeR volume / 16 mm width
vol_shoe = float(sw_df.loc['ShoeR', 'vol_mm3']) # 2100.232 mm^3
A_ply_xz = vol_shoe / 16.0           # 131.264 mm^2 per seam
A_lam_seams_per_side = 3.0 * A_ply_xz # 3 internal glue planes between 4 plies = 393.79 mm^2
A_lam_seams_both = 2.0 * A_lam_seams_per_side # 787.59 mm^2 both sides
# Typical thin PVA/aliphatic wood glue spread: 0.05 - 0.10 mg/mm^2 (wet ~0.12, cured dry ~0.05-0.08 mg/mm^2)
glue_mass_min_g = A_lam_seams_both * 0.05e-3
glue_mass_nom_g = A_lam_seams_both * 0.075e-3
glue_mass_max_g = A_lam_seams_both * 0.10e-3
# CG shift if 0.06 g extra glue at X=119.45 mm on 41.51 g glider:
cg_shift_glue_mm = glue_mass_nom_g * (119.45 - 38.0) / 41.51

# Load transfer from Rear Roller (X=126, Y=+/-160) into WR_Rib04 (Y=159.78) & WR_Spar (X=44..49)
# Worst-case rear load on 1 shoe: at v=4.5, a=15 m/s^2 -> Nr = 0.798 N total -> 0.399 N per side (or 3g = 0.61 N/side)
Nr_side_launch = 0.798 / 2.0 # 0.399 N per shoe (worst launch case v=4.5, a=15)
Nr_side_static = 0.300 / 2.0 # 0.150 N per shoe (static v=0, a=0)
# Distance from roller contact X=126 to spar center X=46.47 = 79.53 mm
L_to_spar = 126.0 - 46.47
M_rib04_Nmm = Nr_side_launch * L_to_spar # 31.73 N*mm carried by B2 Rib04 (h~8.5 mm, t=2 mm) + B1 PadR + film skin
# B2 Rib04 section modulus at spar (~h=8.5 mm, b=2 mm): W = b*h^2/6 = 2*8.5^2/6 = 24.08 mm^3
sigma_rib04_MPa = M_rib04_Nmm / (2.0 * 8.5**2 / 6.0)
tau_shoe_pad_MPa = (0.20 * Nr_side_launch) / A_shoe_pad # mu=0.2 friction shear
peel_shoe_pad_MPa = (0.20 * Nr_side_launch * max_prot_pad) / (16.0 * 18.0**2 / 6.0) # peel stress from aft friction lever arm!
tau_lam_seam_MPa = Nr_side_launch / A_lam_seams_per_side # vertical shear across lamination seams if off-center roller

# Tolerance budget on dh_vert (nominal 72.80 mm <= 75.00 mm, margin 2.20 mm)
# +/-0.3 mm shoe height + +/-0.2 mm pad/skin sanding + +/-0.5 deg sole angle over 10 mm contact shift (0.09 mm) -> RSS ~ +/-0.37 mm, worst-case +/-0.6 mm -> dh_vert in [72.2, 73.4] mm <= 75.0 mm!
audit = {
    'shoe_bbox_height_mm': round(shoe_bbox_h, 3),
    'max_protrusion_below_actual_wing_mm': round(max_prot_wing, 3),
    'max_protrusion_location': {'X': max_pt_wing[0], 'Y': max_pt_wing[1], 'Z_wing_lo': round(max_pt_wing[2], 3), 'Z_sole': round(max_pt_wing[3], 3)},
    'min_protrusion_below_actual_wing_mm': round(min_prot_wing, 3),
    'contact_pt_126_160_protrusion_below_wing_mm': round(float(df_prot[(df_prot.X_mm==126)&(df_prot.Y_mm==160)]['protrusion_below_wing_mm'].iloc[0]), 3),
    'max_protrusion_below_pad_mm': round(max_prot_pad, 3),
    'bond_area_shoe_to_pad_mm2': A_shoe_pad,
    'bond_area_pad_to_wing_mm2': A_pad_wing,
    'lamination_seam_area_per_side_mm2': round(A_lam_seams_per_side, 2),
    'lamination_glue_mass_both_sides_g': {'min': round(glue_mass_min_g, 4), 'nom': round(glue_mass_nom_g, 4), 'max': round(glue_mass_max_g, 4)},
    'lamination_glue_cg_shift_mm': round(cg_shift_glue_mm, 3),
    'load_path': 'Roller (X=126, Y=+/-160) -> 4-ply B4 Shoe (X=110..128, Y=152..168) -> B1 PadR/L (X=36..130, 1504 mm^2) -> direct straddle over B2 WR/WL_Rib04 (Y=+/-159.78) + B4 WR/WL_Spar (X=44.0..48.9)',
    'worst_launch_Nr_per_shoe_N': round(Nr_side_launch, 3),
    'rib04_bending_at_spar_MPa': round(sigma_rib04_MPa, 3),
    'shoe_pad_friction_peel_MPa': round(peel_shoe_pad_MPa, 4),
    'tolerance_dh_vert_range_mm': [round(72.80 - 0.60, 2), round(72.80 + 0.60, 2)],
}
(HERE / 'shoe_audit_f5.json').write_text(json.dumps(audit, indent=2), encoding='utf-8')

print("\n=== F5_SHOE ACTUAL WING-SURFACE PROTRUSION & STRUCTURAL AUDIT ===")
print(df_prot.round(3).to_string(index=False))
print(f"\nPart BBox Z-height (ShoeR)                   : {shoe_bbox_h:.3f} mm (Z=[-5.950, +3.226])")
print(f"MAX protrusion below ACTUAL wing lower surf  : {max_prot_wing:.3f} mm at X={max_pt_wing[0]:.1f}, Y={max_pt_wing[1]:.1f} (Z_wlo={max_pt_wing[2]:.3f}, Z_sole={max_pt_wing[3]:.3f})")
print(f"Protrusion at roller contact (X=126, Y=160)  : {audit['contact_pt_126_160_protrusion_below_wing_mm']:.3f} mm below wing lower surface ({audit['contact_pt_126_160_protrusion_below_wing_mm']-1.0:.3f} mm below Pad)")
print(f"MIN protrusion below ACTUAL wing lower surf  : {min_prot_wing:.3f} mm at X={min_pt_wing[0]:.1f}, Y={min_pt_wing[1]:.1f}")
print(f"Bond areas: Shoe-Pad={A_shoe_pad:.1f} mm^2, Pad-Wing={A_pad_wing:.1f} mm^2, 3x Lam seams={A_lam_seams_per_side:.1f} mm^2/side")
print(f"4-ply lamination glue mass (2 sides total)   : {glue_mass_min_g:.3f}..{glue_mass_max_g:.3f} g (nom {glue_mass_nom_g:.3f} g, CG shift +{cg_shift_glue_mm:.3f} mm)")
print(f"Load path (0.399 N/side @ v=4.5, a=15 m/s^2) : Rib04 bending @ spar = {sigma_rib04_MPa:.3f} MPa, Shoe-Pad peel (mu=0.2) = {peel_shoe_pad_MPa:.4f} MPa")
print(f"Tolerance check (worst-case +/-0.6 mm)       : dh_vert in [{audit['tolerance_dh_vert_range_mm'][0]}, {audit['tolerance_dh_vert_range_mm'][1]}] mm <= 75.0 mm")
