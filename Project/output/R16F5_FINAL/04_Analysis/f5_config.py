import json, math as m, numpy as np
from pathlib import Path

HERE = Path(__file__).resolve().parent
WORK = HERE.parent

# Unified R16-F5 frozen interface & geometric parameters (single source of truth)
F5_PARAMS = {
    'version': 'R16-F5 FINAL',
    'wing_span_unfolded_mm': 694.0,
    'wing_span_proj_mm': 693.049,
    'wing_chord_mm': 155.0,
    'wing_S_m2': 0.10757,
    'wing_iw_deg': 2.0,
    'wing_dihedral_deg': 3.0,
    'ht_span_mm': 286.0,
    'ht_chord_mm': 52.0,
    'ht_thick_mm': 3.80,
    'ht_it_deg': 0.55,
    'ht_arm_mm': 270.0,
    'vt_root_mm': 56.0,
    'vt_tip_mm': 48.0,
    'vt_h_mm': 112.0,
    'target_xCG_mm': 38.0,
    'block_center_mm': [-220.0, 0.0, -18.0],
    'block_bounds_mm': [-238.0, -6.0, -24.0, -202.0, 6.0, -12.0],
    # Co-pin interface (PROVISIONAL pending real launcher measurement)
    'hook_x_mm': -182.0,
    'hook_z_mm': -32.0,
    'hook_z_bottom_mm': -35.0,
    'hook_base_bounds_mm': [-200.0, -8.0, -28.0, -164.0, 8.0, -26.0],
    'balance_bed_bounds_mm': [-259.0, -8.0, -25.0, -194.0, 8.0, -24.0],
    'drive_frame_f_x_mm': [-194.0, -192.0],
    'drive_frame_a_x_mm': [-166.0, -164.0],
    'frame2_x_mm': [-175.0, -173.0],
    # Rear roller contact on extended B4 Shoe
    'rear_x_mm': 126.0,
    'rear_y_mm': 160.0,
    'shoe_x_bounds_mm': [110.0, 128.0],
    'shoe_z_aft_mm': -5.95,
    'alpha0_deg': -8.1,
    'rail_gamma_deg': 17.4,
    'rail_end_H_m': 1.05,
    'cg_rail_behind_m': 0.340,
    'cg_rail_normal_m': 0.116,
    'delta_CD_base': 0.012,
    'add_CD': 0.008,
    'keel_CD': 0.004,
    'nest_gap_mm': 2.5,
}
F5_PARAMS['rear_z_mm'] = F5_PARAMS['shoe_z_aft_mm'] + (128.0 - F5_PARAMS['rear_x_mm']) * m.tan(m.radians(-F5_PARAMS['alpha0_deg']))

def cond_height(gamma_deg=17.4, h_norm=0.116):
    g_rad = m.radians(gamma_deg)
    return F5_PARAMS['rail_end_H_m'] - F5_PARAMS['cg_rail_behind_m'] * m.sin(g_rad) + h_norm / m.cos(g_rad)

def rail_coords(px, pz, xcg, zcg, alpha0_deg=-8.1):
    d = m.radians(-alpha0_deg)
    s = (px - xcg) * m.cos(d) - (pz - zcg) * m.sin(d)
    h = (px - xcg) * m.sin(d) + (pz - zcg) * m.cos(d)
    return s, h

def load_f5_state():
    return np.loadtxt(HERE / 'state5.txt')

def load_f5_mass():
    return json.loads((HERE / 'mass5.json').read_text(encoding='utf-8'))
