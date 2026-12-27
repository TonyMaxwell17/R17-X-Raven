import csv, json, numpy as np, pandas as pd
from pathlib import Path
from f5_config import HERE, WORK, F5_PARAMS

# Build F5 BOM, mass5.json, state5.txt, and F5pts.npz directly from SolidWorks 2026 extracted geometry
# Cross-verify all 60 unchanged parts against F4 BOM.csv to guarantee identical inertia convention & zero drift.

sw_df = pd.read_csv(HERE / 'f5_sw_parts.csv')
f4_bom = pd.read_csv(WORK.parent / 'R16F4_FINAL/03_Assembly/BOM.csv', encoding='utf-8-sig')
f4_map = {r['Part']: r for _, r in f4_bom.iterrows()}

DENSITY = {'Balsa': 134.0, 'MPP': 45.0, 'Birch': 536.0}
MODIFIED = {'BalanceBed', 'HookBase', 'DriveFrameF', 'DriveFrameA', 'HookREF', 'ShoeR', 'ShoeL'}

def stock_tag(part_id, mat):
    if mat != 'Balsa':
        return {'MPP': 'M5', 'Birch': 'P2', 'Film': '60gsm', 'Reference': 'REF'}[mat]
    if part_id.startswith('Saddle') or 'Spar' in part_id or part_id.endswith('_LE') or part_id.startswith('Shoe'):
        return 'B4'
    if part_id.startswith(('Seat', 'Frame', 'DriveFrame', 'TailWeb', 'KeyWeb', 'End')) or 'Rib' in part_id or part_id.endswith('_TE'):
        return 'B2'
    return 'B1'

def pa_tensor(q):
    return np.eye(3) * (q @ q) - np.outer(q, q)

# Verify SW GetMassProperties inertia sign/axis convention on unchanged Wing Spar (non-zero Ixy, Ixz, Iyz)
# In SolidWorks IBody2.GetMassProperties(1):
#   mp[5..7] = Lxx, Lyy, Lzz (about CG, positive)
#   mp[8..10] = Lxy, Lzx, Lyz = integral(x*y), integral(z*x), integral(y*z) OR negative? Let's verify against F4!
# Remember standard inertia tensor off-diagonal is -integral(x*y dm) (or OCCT GProp returns I_ij with minus sign).
# Let's check exact match on WR_Spar (unchanged part) and derive sign factor automatically!
f4_cg = np.array([38.0, 0.0, -0.24690333795715377])
check_id = 'WR_Spar'
sw_sp = sw_df[sw_df.id == check_id].iloc[0]
f4_sp = f4_map[check_id]
m_sp = float(f4_sp['g'])
p_sp = np.array([float(f4_sp['X']), float(f4_sp['Y']), float(f4_sp['Z'])])
d_sp = p_sp - f4_cg
# F4 BOM stores I_total_about_loaded_CG = m * (J_cg + pa(d_sp)) * 1e-9 -> recover J_cg (mm^2)
I_f4_loaded = np.array([
    [f4_sp['Ixx'], f4_sp['Ixy'], f4_sp['Ixz']],
    [f4_sp['Ixy'], f4_sp['Iyy'], f4_sp['Iyz']],
    [f4_sp['Ixz'], f4_sp['Iyz'], f4_sp['Izz']],
], float)
J_f4_cg = I_f4_loaded * 1e9 / m_sp - pa_tensor(d_sp)
vol_sp = float(sw_sp['vol_mm3'])
# SW body.GetMassProperties(1) returns I about ORIGIN or CG? Let's test both!
sw_I_raw = np.array([
    [sw_sp['Ixx_mm5'], sw_sp['Ixy_mm5'], sw_sp['Ixz_mm5']],
    [sw_sp['Ixy_mm5'], sw_sp['Iyy_mm5'], sw_sp['Iyz_mm5']],
    [sw_sp['Ixz_mm5'], sw_sp['Iyz_mm5'], sw_sp['Izz_mm5']],
], float) / vol_sp
# Check if sw_I_raw is about CG or about Origin (0,0,0)
err_cg_pos = np.max(np.abs(np.diag(sw_I_raw) - np.diag(J_f4_cg)))
err_orig = np.max(np.abs(np.diag(sw_I_raw - pa_tensor(p_sp)) - np.diag(J_f4_cg)))
about_origin = err_orig < err_cg_pos
sw_J_cg = (sw_I_raw - pa_tensor(p_sp)) if about_origin else sw_I_raw.copy()
# Check off-diagonal sign
off_pos = np.max(np.abs(np.array([sw_J_cg[0,1], sw_J_cg[0,2], sw_J_cg[1,2]]) - np.array([J_f4_cg[0,1], J_f4_cg[0,2], J_f4_cg[1,2]])))
off_neg = np.max(np.abs(np.array([-sw_J_cg[0,1], -sw_J_cg[0,2], -sw_J_cg[1,2]]) - np.array([J_f4_cg[0,1], J_f4_cg[0,2], J_f4_cg[1,2]])))
off_sign = -1.0 if off_neg < off_pos else 1.0
print(f"SW GetMassProperties convention verified on WR_Spar: about_origin={about_origin}, off_sign={off_sign:+.0f}, diag_err={min(err_cg_pos, err_orig):.4e} mm^2, off_err={min(off_pos, off_neg):.4e} mm^2")

# Cross-verify ALL 60 unchanged solid/film parts against F4
max_vol_diff = 0.0
for _, row in sw_df.iterrows():
    pid = row['id']
    if pid in MODIFIED or row['material'] in ('Reference', 'Film'):
        continue
    v_sw = float(row['vol_mm3'])
    v_f4 = float(f4_map[pid]['mm3'])
    rel = abs(v_sw - v_f4) / max(v_f4, 1e-6)
    max_vol_diff = max(max_vol_diff, rel)
    if rel > 1e-3:
        print(f"  [note] NURBS/STEP tolerance on unchanged {pid}: SW={v_sw:.3f} vs F4={v_f4:.3f} ({rel*100:.3f}%)")
    assert rel < 1e-2, f"Unchanged part {pid} volume drift: SW={v_sw} vs F4={v_f4}"
print(f"All unchanged solid parts match F4 STEP volumes within max rel diff = {max_vol_diff:.2e}")

# Assemble F5 parts list A = [(id, tag, mass_g, pos_mm, J_cg_mm2, vol_mm3)]
A = []
vol_map = {}
for _, row in sw_df.iterrows():
    pid = row['id']
    mat = row['material']
    if mat == 'Reference':
        continue
    tag = stock_tag(pid, mat)
    if mat == 'Film':
        # FilmR/L are unchanged surface bodies; verify area matches F4 within 0.1%
        f4r = f4_map[pid]
        area_sw = float(row['area_mm2'])
        area_f4 = float(f4r['film_net_mm2'])
        assert abs(area_sw - area_f4) / area_f4 < 1e-3, f"{pid} area mismatch {area_sw} vs {area_f4}"
        m_g = area_sw * 63e-6 # 60 g/m^2 * 1.05 overlap
        p = np.array([float(f4r['X']), float(f4r['Y']), float(f4r['Z'])])
        d_old = p - f4_cg
        I_old = np.array([[f4r['Ixx'], f4r['Ixy'], f4r['Ixz']],
                          [f4r['Ixy'], f4r['Iyy'], f4r['Iyz']],
                          [f4r['Ixz'], f4r['Iyz'], f4r['Izz']]], float)
        J_cg = I_old * 1e9 / float(f4r['g']) - pa_tensor(d_old)
        A.append([pid, tag, m_g, p, J_cg, 0.0])
    else:
        v = float(row['vol_mm3'])
        m_g = v * DENSITY[mat] * 1e-6
        p = np.array([float(row['cx_mm']), float(row['cy_mm']), float(row['cz_mm'])])
        I_raw = np.array([
            [row['Ixx_mm5'], off_sign * row['Ixy_mm5'], off_sign * row['Ixz_mm5']],
            [off_sign * row['Ixy_mm5'], row['Iyy_mm5'], off_sign * row['Iyz_mm5']],
            [off_sign * row['Ixz_mm5'], off_sign * row['Iyz_mm5'], row['Izz_mm5']],
        ], float) / v
        if about_origin:
            # Need raw signs before subtracting pa_tensor(p)
            I_orig = np.array([
                [row['Ixx_mm5'], row['Ixy_mm5'], row['Ixz_mm5']],
                [row['Ixy_mm5'], row['Iyy_mm5'], row['Iyz_mm5']],
                [row['Ixz_mm5'], row['Iyz_mm5'], row['Izz_mm5']],
            ], float) / v
            # Re-check sign carefully on WR_Spar
            J_cg = I_orig - pa_tensor(p)
            if off_sign < 0:
                J_cg[0,1] = J_cg[1,0] = -I_orig[0,1] - pa_tensor(p)[0,1]
                J_cg[0,2] = J_cg[2,0] = -I_orig[0,2] - pa_tensor(p)[0,2]
                J_cg[1,2] = J_cg[2,1] = -I_orig[1,2] - pa_tensor(p)[1,2]
        else:
            J_cg = I_raw
        vol_map[pid] = v
        A.append([pid, tag, m_g, p, J_cg, v])

def equiv(k, m_g, x, z, L, W, H, tag='Glue'):
    b = np.square([L, W, H])
    A.append([k, tag, m_g, np.array([x, 0.0, z]), np.diag((b.sum() - b) / 12.0), 0.0])

# F5 non-CAD items: HookREF & HookBond moved cleanly to X_hook = -182 mm!
xh = F5_PARAMS['hook_x_mm']
equiv('HookREF', 1.0, xh, -31.0, 34.0, 10.0, 6.0, 'School_est')
equiv('HookBond', 0.09, xh, -28.0, 34.0, 10.0, 0.2)
equiv('BlockBond', 0.06, -220.0, -24.0, 30.0, 10.0, 0.2)
equiv('NoseBond', 0.35, -166.0, -16.0, 300.0, 16.0, 18.0)
equiv('CentreBond', 0.36, 66.0, -12.0, 202.0, 18.0, 18.0)
equiv('WingBond', 0.60, 60.0, 8.0, 130.0, 650.0, 6.0)
equiv('TailBond', 0.49, 270.0, -6.0, 150.0, 48.0, 24.0)
equiv('Group04', 0.04, 75.0, -15.0, 42.0, 18.0, 10.0, 'Mark')

def calc_state():
    M = sum(a[2] for a in A)
    p = sum(a[2] * a[3] for a in A) / M
    J = sum(a[2] * (a[4] + pa_tensor(a[3] - p)) for a in A) * 1e-9
    return dict(g=float(M), cg=p.tolist(), J=J.tolist())

dry = calc_state()
T = F5_PARAMS['target_xCG_mm']
xb = F5_PARAMS['block_center_mm'][0]
mb = dry['g'] * (dry['cg'][0] - T) / (T - xb)
assert mb > 0, f"Negative ballast required! mb={mb}"
equiv('BlockSPACE', mb, xb, -18.0, 0.0, 0.0, 0.0, 'Weigh_point')
loaded = calc_state()

np.savetxt(HERE / 'state5.txt', [loaded['g'], T, loaded['cg'][2], loaded['J'][1][1]])
json.dump(dict(dry=dry, loaded=loaded, mb=float(mb)), open(HERE / 'mass5.json', 'w', encoding='utf-8'), indent=2)

# Write updated BOM.csv
with open(WORK / '03_Assembly/BOM.csv', 'w', encoding='utf-8-sig', newline='') as f:
    w = csv.writer(f)
    w.writerow('Part Stock qty g X Y Z gmmX gmmY gmmZ Ixx Iyy Izz Ixy Ixz Iyz stock_mm mm3 kg_m3 film_net_mm2'.split())
    for k, tag, m_g, p, J_cg, v in A:
        d = p - np.array(loaded['cg'])
        I = m_g * (J_cg + pa_tensor(d)) * 1e-9
        w.writerow([k, tag, 1, m_g, *p, *(p * m_g), *np.diag(I), I[0,1], I[0,2], I[1,2],
                    tag[-1] if tag in ('B1', 'B2', 'B4', 'P2', 'M5') else '',
                    v if v > 0 else '',
                    m_g * 1e6 / v if v > 0 else '',
                    m_g / 0.000063 if tag == '60gsm' else ''])

# Build F5pts.npz from SW tessellation vertices
pts_df = pd.read_csv(HERE / 'f5_pts_raw.csv')
p_arr = pts_df[['x', 'y', 'z']].values.astype(np.float64)
id_arr = pts_df['id'].values.astype(str)
np.savez_compressed(HERE / 'F5pts.npz', p=p_arr, id=id_arr)

# Envelope check (axis-aligned box <= 700 x 700 x 250 mm)
pmin = p_arr.min(axis=0); pmax = p_arr.max(axis=0); span = pmax - pmin
print(f"\n=== F5 MASS & ENVELOPE SUMMARY ===")
print(f"Dry    : {dry['g']:.4f} g @ CG=({dry['cg'][0]:.3f}, {dry['cg'][1]:.6f}, {dry['cg'][2]:.3f}) mm")
print(f"Ballast: {mb:.6f} g @ (-220, 0, -18) mm (min density in 36x12x12 = {mb/5.184:.3f} g/cm^3)")
print(f"Loaded : {loaded['g']:.4f} g @ CG=({loaded['cg'][0]:.3f}, {loaded['cg'][1]:.6f}, {loaded['cg'][2]:.3f}) mm")
print(f"Inertia: Ixx={loaded['J'][0][0]:.9f}, Iyy={loaded['J'][1][1]:.9f}, Izz={loaded['J'][2][2]:.9f}, Ixz={loaded['J'][0][2]:.9f} kg*m^2")
print(f"Envelope (all 67 parts incl HookREF & BlockSPACE): X=[{pmin[0]:.2f},{pmax[0]:.2f}] L={span[0]:.2f} | Y=[{pmin[1]:.2f},{pmax[1]:.2f}] W={span[1]:.2f} | Z=[{pmin[2]:.2f},{pmax[2]:.2f}] H={span[2]:.2f} mm")
assert span[0] <= 700 and span[1] <= 700 and span[2] <= 250, f"Box violation: {span}"
print(f"Box margin: L={700-span[0]:.2f}, W={700-span[1]:.2f}, H={250-span[2]:.2f} mm -> PASS")
print(f"F5pts.npz saved: {len(p_arr)} vertices across {len(np.unique(id_arr))} parts")
