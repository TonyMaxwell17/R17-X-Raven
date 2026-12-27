import base64, csv, json
from pathlib import Path
import numpy as np
import pandas as pd
from f5_config import HERE, WORK, F5_PARAMS, load_f5_mass

ASM = WORK / '03_Assembly'
MFG = WORK / '02_Manufacturing'
REP = WORK / '05_Report'
REP.mkdir(parents=True, exist_ok=True)

mass = load_f5_mass()
f4_mass = json.loads((WORK.parent / 'R16F4_FINAL/04_Analysis/mass4.json').read_text(encoding='utf-8'))
summ = pd.read_csv(HERE / 'summary_f5.csv')
modes_df = pd.read_csv(HERE / 'modes_f5.csv')
modes = modes_df[modes_df['key'] == 'F5'].iloc[0]
rx = pd.read_csv(HERE / 'reaction_f5.csv')
imp = pd.read_csv(HERE / 'impulse_f5.csv')
loads = pd.read_csv(HERE / 'loads_f5.csv')
sens = pd.read_csv(HERE / 'sensitivity_f5.csv')
stock = pd.read_csv(MFG / 'Stock.csv')
clr = pd.read_csv(HERE / 'F5_clearance.csv')
datum_df = pd.read_csv(HERE / 'pin_datum_sensitivity_f5.csv')
gauge_df = pd.read_csv(HERE / 'hook_pin_gauge_spec.csv')
attrib_df = pd.read_csv(HERE / 'f5_attribution.csv')
shoe_audit = json.loads((HERE / 'shoe_audit_f5.json').read_text(encoding='utf-8'))

dry_g = mass['dry']['g']             # 38.3061 g (INCLUDES HookREF est. 1.0 g + glue 1.95 g + mark 0.04 g; EXCLUDES ballast!)
dry_x = mass['dry']['cg'][0]         # 59.580 mm
bal_g = mass['mb']                   # 3.2040 g
tot_g = mass['loaded']['g']          # 41.5102 g
cg_x, cg_y, cg_z = mass['loaded']['cg']
Ixx = mass['loaded']['J'][0][0]
Iyy = mass['loaded']['J'][1][1]
Izz = mass['loaded']['J'][2][2]
Ixz = mass['loaded']['J'][0][2]

f4_dry_g = f4_mass['dry']['g']       # 37.9612 g
f4_dry_x = f4_mass['dry']['cg'][0]   # 68.258 mm
f4_bal_g = f4_mass['mb']             # 4.4520 g
f4_tot_g = f4_mass['loaded']['g']    # 42.4132 g
f4_iyy = f4_mass['loaded']['J'][1][1] # 0.0008800 kg*m^2

pts_p = np.load(HERE / 'F5pts.npz')['p']
pmin = pts_p.min(axis=0); pmax = pts_p.max(axis=0); sp = pmax - pmin
env = {'xmin': float(pmin[0]), 'xmax': float(pmax[0]), 'ymin': float(pmin[1]), 'ymax': float(pmax[1]),
       'zmin': float(pmin[2]), 'zmax': float(pmax[2]), 'L': float(sp[0]), 'W': float(sp[1]), 'H': float(sp[2])}

# ---------------------------------------------------------------------------
# 1. 03_Assembly/Assembly.txt
# ---------------------------------------------------------------------------
assembly_txt = f"""UNNC AERO1004 Group 04 — R16-F5 FINAL Assembly & Fabrication Workcard
========================================================================
STATUS: INTERFACE PROVISIONAL / HOLD FOR FULL-SHEET CUTTING & CATAPULT LAUNCH
        MACHINABLE NOW (OK TO CUT): Test coupons ONLY + Page 4 non-energized 1:1 gauge.
        ON HOLD (DO NOT CUT YET):   Full flight sheets (especially HookBase, DriveFrames, Shoes).

0. MANDATORY PRE-CUT GATES (DO NOT SKIP)
   0A. Launcher & Standard Hook Physical Measurement Gate (Page 4 of R16F5_1to1.pdf + hook_pin_gauge_spec.csv):
       - Print R16F5_1to1.pdf at exact 100% scale; verify 100.0 mm bar with steel ruler.
       - Cut the 1:1 non-energized Co-Pin Interface Gauge from stiff card/scrap ply.
       - Place on UN-ENERGIZED school launcher (NO rubber bands installed!).
       - Measure and record:
         (i)  Co-pin shaft diameter phi_pin & vertical datum (distinguish PIN CENTER vs PIN TOP EDGE vs HOOK CONTACT Z);
              WARNING: If phi=8 mm pin CENTER is at Z=-32, pin TOP is at Z=-28 (0.0 mm gap to HookBase, 61.7% belly-hit risk!).
         (ii) Actual school hook opening direction (MUST be aft-opening; closed 12 mm downward U-slot fails 3000/3000 at first 0.5 mm slack),
              upper slot-wall constraint (whether it pulls downward on pin), base footprint (<=36x16 mm), and real hook mass.
         (iii) Co-pin release kinematics: drop distance, delay, flip pivot, REBOUND, and sled deck clearance below pin.
         (iv) Static elastic pull force -> confirm zero-speed acceleration a0 <= 10.14 m/s^2 (mu=0, F_pull <= 0.543 N)
              or <= 8.46 m/s^2 (mu=0.2, F_pull <= 0.473 N) to prevent premature nose lift-off!
   0B. Laser Kerf & Test Coupon Gate (OK TO CUT NOW from B2/B4/P2/M5 DXF):
       - Cut ONLY coupons first: Coupon_RootRib8mm_A/B (B2), Coupon_Rib4mm (B2),
         Coupon_Spar4x7p5 (B4), Coupon_JoinerP2_A/B (P2), Coupon_M5_Tail (M5).
       - Verify B4 spar + dual P2 joiner stack (8.0 mm nominal) dry-fits cleanly into
         Coupon_RootRib8mm without forcing or excessive slop; adjust kerf if needed.
       - Practice slicing/sanding Coupon_M5_Tail to 3.80 mm HT profile before touching Stab.
   0C. Bond Peel Coupon:
       - Glue a scrap P2 strip to B1/B2 balsa and test pull/peel strength >= 5 N.

1. FUSELAGE BOX & F5 3-FRAME FORWARD CO-PIN HOOK BAY (ALL JOINTS BONDED)
   - Cut B1 SideL/R (526x20), Belly (512x16), DeckWing (236x16), DeckSeal (232x16),
     F5 shortened BalanceBed (65x16, X=-259..-194), Bow0/1/2, LapL/R, FinKey.
   - Cut B2 bulkheads (verify exact IDs in layout.csv — B2 name bug fixed in F5!):
     End (16x2 NOSE END-CAP at X=-326..-324, center -325, Z=-19..-17),
     Frame0 (16x12.625 @ -311), Frame1 (16x16.75 @ -278),
     DriveFrameF (16x18 @ -194..-192), Frame2 (16x18 @ -175..-173, UNCHANGED),
     DriveFrameA (16x18 @ -166..-164), Frame3 (@ -37), Frame4 (@ 45.5),
     Frame5 (@ 124), Frame6 (@ 181), TailWeb (11.193x12.392), KeyWeb (6.695x7.144).
   - Build straight box over 1:1 Page 1 template:
     * Bond End (nose cap at X=-326..-324) and Bow0/1/2 cleanly at nose tip.
     * Bond BalanceBed flush on Belly from X=-259 to X=-194 (ZERO overlap with DriveFrameF).
     * Bond 3-frame shear box over the co-pin zone: DriveFrameF (-194..-192),
       Frame2 (-175..-173), DriveFrameA (-166..-164) tightly to Belly & both Sides.
     * Bond P2 HookBase (36x16, X=-200..-164) centered under Belly spanning all 3 frames.
     * Do NOT close DeckSeal until final CG & ballast weighing (Step 6) is complete!
   - Tapered boom (X=200..354.75): dry-fit TaperSideL/R, TaperDeck (with 1x10 FinKey slot),
     TaperFloor around removable Page 3 boom spacers; bevel 1 mm edges, bond with LapL/R.

2. WING (PRESERVED F4 AG03 155 x 694 mm, +2 deg INCIDENCE, 3 deg DIHEDRAL/SIDE)
   - Build LH & RH panels over Page 3 1:1 wing plan: B4 main spars (347x7.5),
     B4 LE (347x5.2), B2 TE (347x10), 18 B2 ribs (Rib00 = 8 mm slot, Rib01..08 = 4 mm).
   - Sand LE & TE to AG03 sanding gauge (Page 3).
   - Join panels at 3.0 deg/side on Page 3 dihedral jig using dual P2 V-joiners
     (JoinerF & JoinerA, bonded front & aft of main spar inside Rib00 8 mm slots).
   - Bond B1 underwing pads (PadR/L, X=36..130, Y=+/-152..168, 1504 mm^2/side) directly
     straddling WR/WL_Rib04 (Y=+/-159.78) and overlapping WR/WL_Spar (X=44..49).
   - Cover wing with EasyCoat 60 gsm (2 panels 365x330 mm); keep washout 0 deg.

3. F5 EXTENDED LAMINATED B4 REAR SHOES (PROVISIONAL PENDING LAUNCHER CHECK)
   - Laminate 4x B4 profile plies (ShoeR_Ply1..4) with thin PVA/aliphatic glue clamped flat
     to form 16 mm wide right shoe (X=110..128, sole sloped 8.1 deg, Z_rear=-5.665 @ X=126;
     max protrusion below ACTUAL wing lower surface = 9.81 mm @ X=128, Y=168; 9.15 mm @ X=126, Y=160).
   - Repeat with ShoeL_Ply1..4 for left shoe (est. lamination glue mass 0.04-0.08 g total for both sides).
   - Verify sole angle against Page 3 8.1 deg Shoe Sole Jig (+/-0.5 deg) and height tolerance (+/-0.3 mm)
     so dh_vert stays in [72.2, 73.4] mm <= 75.0 mm; bond to PadR/L (288 mm^2/side).

4. EMPENNAGE (M5 FOAM + B4 TAILSPAR + B1 FINKEY)
   - Slot M5 Stab (286x52) for B4 TailSpar (286x2) BEFORE airfoil sanding; sand to HT 3.80 mm.
   - Sand M5 Fin (56->48 x 112) using Page 3 root/tip gauges.
   - Bond Saddle (B4), Stab @ +0.55 deg using Page 3 4x HT incidence jig, FinKey, FinCollar,
     and Fin square to 90 deg using Page 3 Fin square.

5. SCHOOL HOOK INSTALLATION (PROVISIONAL)
   - Bond school-issued hook centered on HookBase MARK crosshair at X=-182, Y=0
     (assumed load point Z=-32.0, bottom Z=-35.0 mm). All joints bonded; NO fasteners.

6. WEIGHING, BALLAST & FINAL CG BALANCE (TARGET X_CG = 38.0 +/- 0.5 mm)
   - NOTE ON BOM MASS DEFINITION: Nominal dry mass {dry_g:.4f} g @ X={dry_x:.3f} mm ALREADY INCLUDES
     the estimated school hook (HookREF = 1.00 g @ X=-182), estimated adhesives (1.95 g), and Group04 mark (0.04 g),
     and EXCLUDES ONLY the independent ballast (BlockSPACE, nominal {bal_g:.4f} g @ X=-220).
     (Bare CAD structure without hook/glue/mark = 35.3161 g.)
   - Weigh the ACTUAL completed airframe WITH real school hook bonded (before adding ballast),
     measure its actual dry CG X0 on a knife-edge balance, and enter both into 03_Assembly/Balance.html.
   - Add exact computed ballast inside BlockSPACE (36x12x12 mm, center X=-220, Z=-18 mm;
     nominal {bal_g:.3f} g -> min density 0.618 g/cm^3 -> clay/putty/steel shot fits easily).
   - Verify loaded mass ~ {tot_g:.2f} g, X_CG = 38.0 +/- 0.5 mm, Y_CG ~ 0 mm.
   - Bond ballast solidly to BalanceBed, then glue DeckSeal closed.
   - Re-verify 700 x 700 x 250 mm box fit (CAD: {env['L']:.2f} x {env['W']:.2f} x {env['H']:.2f} mm).
"""
(ASM / 'Assembly.txt').write_text(assembly_txt, encoding='utf-8')

# ---------------------------------------------------------------------------
# 2. 03_Assembly/Balance.html (Fixed mass definition: 38.3061 g INCLUDES est. 1.0 g hook!)
# ---------------------------------------------------------------------------
balance_html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>R16-F5 Ballast & CG Calculator</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;max-width:780px;margin:28px auto;padding:0 16px;color:#0f172a;background:#f8fafc}}
h1{{font-size:20px;margin-bottom:4px}} .sub{{color:#475569;font-size:13px;margin-bottom:16px}}
.card{{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:16px;margin-bottom:14px}}
label{{display:flex;justify-content:space-between;align-items:center;margin:8px 0;font-size:14px}}
input{{width:130px;padding:5px 8px;border:1px solid #94a3b8;border-radius:6px;text-align:right;font-size:14px}}
.out{{background:#ecfdf5;border:1px solid #6ee7b7;border-radius:8px;padding:12px;font-size:14px;line-height:1.7}}
.warn{{background:#fef2f2;border:1px solid #fca5a5;color:#991b1b;padding:10px;border-radius:8px;font-size:13px;margin-bottom:12px}}
.note{{background:#eff6ff;border:1px solid #93c5fd;color:#1e3a8a;padding:10px;border-radius:8px;font-size:12.5px;margin-bottom:12px}}
</style></head><body>
<h1>UNNC AERO1004 Group 04 — R16-F5 CG & Ballast Calculator</h1>
<div class="sub">Datum X=0 at wing root LE (+ aft). BlockSPACE bay: X=-238..-202 (36x12x12 mm, V=5.184 cm^3). Co-pin hook @ X=-182 mm.</div>
<div class="warn"><strong>PROVISIONAL INTERFACE (HOLD):</strong> Verify actual school launcher &amp; hook before cutting final airframe or sealing DeckSeal!</div>
<div class="note"><strong>BOM Mass Basis (Corrected):</strong> Default dry mass <b>{dry_g:.4f} g @ X={dry_x:.3f} mm</b> ALREADY INCLUDES estimated school hook (<code>HookREF = 1.00 g @ X=-182</code>), adhesives (<code>1.95 g</code>), and mark (<code>0.04 g</code>), and excludes ONLY independent ballast (<code>BlockSPACE</code>). Always weigh the actual completed airframe WITH real hook bonded and calibrate CG to <code>38.0 ± 0.5 mm</code>!</div>
<div class="card">
<label>Measured Completed Dry Mass (g, WITH real hook bonded, BEFORE ballast): <input id="m0" type="number" step="0.01" value="{dry_g:.4f}"></label>
<label>Measured Completed Dry CG X0 (mm from wing LE, WITH real hook bonded): <input id="x0" type="number" step="0.1" value="{dry_x:.3f}"></label>
<label>Optional Pre-Build Hook Mass Delta (g, = real_hook - 1.00 g; set 0 when using actual weighed m0): <input id="dmh" type="number" step="0.05" value="0.00"></label>
<label>School Hook Center X_hook (mm): <input id="xh" type="number" step="0.5" value="-182.0"></label>
<label>Ballast Center X_b (mm, BlockSPACE center = -220): <input id="xb" type="number" step="0.5" value="-220.0"></label>
<label>Target Loaded CG X_target (mm, spec 38.0 +/- 0.5): <input id="xt" type="number" step="0.1" value="38.0"></label>
</div>
<div class="out" id="res"></div>
<script>
function calc(){{
  const m0=+document.getElementById('m0').value, x0=+document.getElementById('x0').value;
  const dmh=+document.getElementById('dmh').value, xh=+document.getElementById('xh').value;
  const xb=+document.getElementById('xb').value, xt=+document.getElementById('xt').value;
  const mb = ((m0*(x0-xt)) + (dmh*(xh-xt))) / (xt - xb);
  const mt = m0 + dmh + Math.max(0, mb);
  const rho = Math.max(0, mb) / 5.184;
  const cg = (m0*x0 + dmh*xh + Math.max(0,mb)*xb) / mt;
  const ok = mb >= 0 && rho <= 7.8;
  document.getElementById('res').innerHTML =
    `<b>Required Independent Ballast m_b:</b> ${{mb.toFixed(4)}} g at X = ${{xb.toFixed(1)}} mm<br>` +
    `<b>Total Loaded Mass:</b> ${{mt.toFixed(4)}} g &nbsp;|&nbsp; <b>Resulting X_CG:</b> ${{cg.toFixed(3)}} mm<br>` +
    `<b>Min Ballast Density (36x12x12 bay = 5.184 cm^3):</b> ${{rho.toFixed(3)}} g/cm^3 ` +
    (ok ? '<span style="color:#047857">(FITS EASILY — clay/putty/steel shot OK)</span>' : '<span style="color:#b91c1c">(CHECK BAY / CG!)</span>');
}}
document.querySelectorAll('input').forEach(el=>el.addEventListener('input',calc));
calc();
</script></body></html>
"""
(ASM / 'Balance.html').write_text(balance_html, encoding='utf-8')

# ---------------------------------------------------------------------------
# 3. 05_Report/Freeze.csv
# ---------------------------------------------------------------------------
f5_r = summ[(summ['key'] == 'F5') & (summ['basis'] == 'rangeCG')].iloc[0]
f5_s = summ[(summ['key'] == 'F5') & (summ['basis'] == 'scoreRail')].iloc[0]
f4_r = summ[(summ['key'] == 'F4') & (summ['basis'] == 'rangeCG')].iloc[0]
f4_s = summ[(summ['key'] == 'F4') & (summ['basis'] == 'scoreRail')].iloc[0]

freeze_rows = [
    ['category', 'parameter', 'value', 'unit', 'basis', 'status'],
    ['Release', 'Engineering_Status', 'HOLD — Interface Provisional (NOT 100% Launch-Safe)', '-', 'Engineering Gate', 'HOLD_DO_NOT_LAUNCH'],
    ['Release', 'Machinable_Scope_NOW', 'Test coupons (B2/B4/P2/M5) + Page 4 non-energized 1:1 gauge ONLY', '-', 'Manufacturing Gate', 'COUPONS_AND_GAUGE_ONLY'],
    ['Release', 'Full_Sheet_Cutting_Gate', 'HOLD — Pass Launcher/Hook Measurements & Test Coupons First', '-', 'Manufacturing Gate', 'HOLD_FULL_FLIGHT_SHEETS'],
    ['Geometry', 'Wing_Span_Unfolded', 694.0, 'mm', 'CAD_VERIFIED', 'FROZEN_FROM_F4'],
    ['Geometry', 'Wing_Span_Projected', round(env['W'], 3), 'mm', 'CAD_VERIFIED', 'PASS_LE_700'],
    ['Geometry', 'Aircraft_Length', round(env['L'], 3), 'mm', 'CAD_VERIFIED', 'PASS_LE_700'],
    ['Geometry', 'Aircraft_Height', round(env['H'], 3), 'mm', 'CAD_VERIFIED', 'PASS_LE_250'],
    ['Geometry', 'End_Part_Location', 'X=-326..-324 (center -325, Z=-19..-17) Nose End-Cap', 'mm', 'SW2026_VERIFIED', 'CORRECTED_IN_F5'],
    ['Geometry', 'Shoe_Max_Protrusion_Below_Actual_Wing', shoe_audit['max_protrusion_below_actual_wing_mm'], 'mm', 'CAD_SURFACE_VERIFIED', 'AT_X128_Y168_BBOX_9.176'],
    ['Geometry', 'Shoe_Protrusion_At_Contact_126_160', shoe_audit['contact_pt_126_160_protrusion_below_wing_mm'], 'mm', 'CAD_SURFACE_VERIFIED', '8.146_BELOW_PAD'],
    ['CAD', 'Native_Parts_Total', 67, 'parts', 'SW2026_VERIFIED', '60_RETAINED_7_MODIFIED'],
    ['CAD', 'SW2026_Errors_Warnings_Interferences', '0 / 0 / 0', 'count', 'SW2026_VERIFIED', 'PASS'],
    ['Mass', 'Dry_Mass_Incl_Est_1g_Hook_And_Glue', round(dry_g, 4), 'g', 'SW2026_BOM_VERIFIED', 'EXCL_BALLAST_ONLY'],
    ['Mass', 'Dry_CG_X_Incl_Est_1g_Hook', round(dry_x, 3), 'mm', 'SW2026_BOM_VERIFIED', 'VS_F4_68.258'],
    ['Mass', 'Ballast_Nominal_BlockSPACE', round(bal_g, 4), 'g', 'SIM_COMPUTED', 'RECALIBRATE_AFTER_WEIGHING'],
    ['Mass', 'Loaded_Mass', round(tot_g, 4), 'g', 'SW2026_BOM_VERIFIED', 'VS_F4_42.413_DELTA_-0.903g'],
    ['Mass', 'Loaded_CG', f'({cg_x:.3f}, {cg_y:.4f}, {cg_z:.3f})', 'mm', 'SW2026_BOM_VERIFIED', 'TARGET_38_PM_0.5'],
    ['Mass', 'Ixx_Iyy_Izz_Ixz', f'{Ixx:.6f} / {Iyy:.6f} / {Izz:.6f} / {Ixz:.6f}', 'kg*m^2', 'SW2026_BOM_VERIFIED', 'IYY_VS_F4_0.000880_+0.70PCT'],
    ['Interface', 'CoPin_Force_Point', '(-182.0, 0.0, -32.0)', 'mm', 'ASSUMPTION_PROVISIONAL', 'VERIFY_TOP_VS_CENTER'],
    ['Interface', 'Rear_Roller_Contact', '(126.0, +/-160.0, -5.665)', 'mm', 'ASSUMPTION_PROVISIONAL', 'VERIFY_ON_LAUNCHER'],
    ['Interface', 'Contact_Spacing_ds_and_dh_vert', '301.22 / 72.80 (tol 72.2..73.4)', 'mm', 'CAD_VERIFIED', 'GE_300_AND_LE_75'],
    ['Interface', 'ZeroSpeed_LiftOff_Limit_aMax0_mu0_0p1_0p2', '10.141 / 9.302 / 8.462', 'm/s^2', 'SIM_UNILATERAL', 'EXCEEDING_INVALIDATES_IC'],
    ['Interface', 'Impulse_dq_per_0p01Ns_Axial_Normal', '0.711 / 2.407', 'rad/s', 'SIM_PREDICTED', 'HIGH_NORMAL_SENSITIVITY'],
    ['Interface', 'Clearance_rearDrop_and_finiteRail', '0/3000 (0.00%) / 0/3000 (0.00%)', 'count', 'SIM_PREDICTED', 'PASS_IN_MODEL'],
    ['Interface', 'Clearance_pinBellyDrop_DatumA_to_DatumB_phi8', '932 (31.07%) to 1850 (61.67%) / 3000', 'count', 'SIM_PREDICTED', 'HOLD_VERIFY_PIN_DATUM'],
    ['Interface', 'Clearance_HypFlip_WithRebound_DatumA', '907 / 3000 (30.23%) [NoReb 32/3000 UNVERIFIED]', 'count', 'HYPOTHESIS_ONLY', 'NOT_ACTUAL_PASS_RATE'],
    ['Interface', 'Clearance_SledDeck_m12mm_vs_Belly', '66 / 3000 (2.20%, min -4.08 mm)', 'count', 'SIM_PREDICTED', 'VERIFY_SLED_HEIGHT'],
    ['Interface', 'SlotExit_Down12mm_First0p5mmSlack_vs_EndDelay', '3000/3000 FAIL (max 4.52mm) vs 256/3000', 'count', 'SIM_SEPARATED', 'MUST_BE_AFT_OPENING'],
    ['Flight', 'MC3000_F5_rangeCG_mean_med_P10_P90', f'{f5_r["mean"]:.3f} / {f5_r["median"]:.3f} / {f5_r["P10"]:.3f} / {f5_r["P90"]:.3f}', 'm', 'SIM_PREDICTED', 'VS_F4_5.845_+20.4mm'],
    ['Flight', 'MC3000_F5_scoreRail_mean_med_P10_P90', f'{f5_s["mean"]:.3f} / {f5_s["median"]:.3f} / {f5_s["P10"]:.3f} / {f5_s["P90"]:.3f}', 'm', 'SIM_PREDICTED', 'VS_F4_5.521_+20.4mm'],
    ['Flight', 'MC3000_Stall_Risk_Deltas_F4_to_F5', 'liftLimit 825->876 | globalProxy 13->18 | outside 13->20 | dive 35->40', 'count', 'SIM_ATTRIBUTED', 'DRIVEN_BY_-0.903g_MASS'],
    ['Flight', 'Steady_Trim_V_SM_LD', f'{modes["V"]:.3f} m/s / {modes["SM"]*100:.2f}% / {modes["LD"]:.3f}', '-', 'SIM_PREDICTED', 'DAMPED_MODES'],
    ['Manufacturing', 'B2_Mapping_LaserGap_Budget', 'FIXED / min_gap=2.500 mm / 85.00 RMB', '-', 'DXF_VERIFIED', 'PASS'],
]
with open(REP / 'Freeze.csv', 'w', newline='', encoding='utf-8') as f:
    csv.writer(f).writerows(freeze_rows)

# ---------------------------------------------------------------------------
# 4. 05_Report/Preflight.txt
# ---------------------------------------------------------------------------
preflight_txt = """UNNC AERO1004 Group 04 — R16-F5 Pre-Cut & Pre-Launch Engineering Checklist
===========================================================================
CURRENT RELEASE STATUS:  *** HOLD — 接口待核，不放行全板切割与弹射 (NOT 100% LAUNCH-SAFE) ***
MACHINABLE NOW:          Test coupons (B2/B4/P2/M5) & Page 4 non-energized 1:1 gauge ONLY.
HELD UNTIL GATE PASS:    Full flight sheets (especially P2 HookBase, DriveFrames, B4 Shoes) & catapult launch.

[PART A — MANDATORY PHYSICAL LAUNCHER & STANDARD HOOK MEASUREMENTS (UN-ENERGIZED ONLY!)]
Do NOT install elastic bands or cut full flight sheets until ALL items A1-A7 are recorded:
  [ ] A1. Side & rear photos of school launcher with 100 mm steel ruler in plane (camera >= 1.5 m).
  [ ] A2. Measure co-pin shaft diameter (phi_pin) AND exact vertical datum (PIN CENTER vs PIN TOP EDGE):
          -> CRITICAL: If phi=8 mm pin CENTER is at Z=-32, pin TOP is at Z=-28 (0.0 mm gap to HookBase,
             belly-drop contact risk jumps from 31.1% to 61.7%!).
  [ ] A3. Inspect actual school-issued standard hook (complete sketch + caliper dimensions):
          -> MUST be aft-opening (closed 12 mm downward U-slot fails 3000/3000 at first 0.5 mm slack).
          -> Check whether hook upper wall physically constrains pin downward (Branch B vs Branch A).
          -> Measure real hook height, bonding footprint (<=36x16 mm), and real hook mass (replaces 1.0 g HookREF est.).
  [ ] A4. Measure co-pin release kinematics: drop distance, delay, pivot/flip mechanism, REBOUND, and sled top deck Z:
          -> NOTE: Idealized 17.5 deg/42 mm flip WITHOUT rebound (32/3000) is an UNVERIFIED HYPOTHESIS;
             adding rebound jumps its risk to 907/3000 (30.2%), matching straight drop (932/3000 = 31.1%).
          -> Sled deck 12 mm below pin has 66/3000 (2.2%) clearance hits; measure actual sled top height!
  [ ] A5. Place 1:1 Non-Energized Interface Gauge (R16F5_1to1.pdf Page 4) on UN-ENERGIZED rail:
          -> Confirm co-pin seats at (-182, -32) while rear rollers seat on shoe at (126, +/-160, -5.665).
          -> Confirm zero interference with HookREF/belly/boom across full carriage travel & rear roller span covers Y=+/-160.
  [ ] A6. Measure static elastic pull force at launch draw:
          -> Zero-speed lift-off limit is aMax0 = 10.14 m/s^2 (mu=0, F<=0.543 N), 9.30 m/s^2 (mu=0.1, F<=0.508 N),
             8.46 m/s^2 (mu=0.2, F<=0.473 N). Exceeding aMax0 lifts nose prematurely and INVALIDATES free-flight IC!
  [ ] A7. Measure actual rail inclination angle (nominal 17.4 deg) & release height H_end (nominal 1.05 m).

[PART B — MANDATORY MANUFACTURING TEST COUPONS (OK TO CUT NOW)]
  [ ] B1. Cut B2 Coupon_RootRib8mm_A/B, B2 Coupon_Rib4mm, B4 Coupon_Spar4x7p5, P2 Coupon_JoinerP2_A/B.
  [ ] B2. Dry-fit spar + 2x joiners into 8 mm root slot and spar into 4 mm rib slot; verify real laser kerf.
  [ ] B3. Cut & sand M5 Coupon_M5_Tail (60x52) to 3.80 mm HT profile; verify surface finish & mass.
  [ ] B4. Bond test coupon (P2 to B1/B2 balsa) and pull-test to >= 5 N (covers 4.15 N lock-up check).

[PART C — AIRFRAME BUILD & HAND-GLIDE TRIM (ONLY AFTER PARTS A & B PASS)]
  [ ] C1. Verify 700 x 700 x 250 mm box fit with zero forcing (CAD: 680.75 x 693.05 x 149.00 mm).
  [ ] C2. Weigh complete dry airframe WITH real hook bonded (before ballast); enter into 03_Assembly/Balance.html.
  [ ] C3. Confirm loaded X_CG = 38.0 +/- 0.5 mm (wing root LE = 0), Y_CG = 0 +/- 1 mm, mass ~ 41.5 g.
  [ ] C4. Verify wing dihedral (3.0 deg/side), incidence (+2.0 deg), HT (+0.55 deg), zero warp, Fin 90 deg,
          and Shoe sole angle (8.1 +/- 0.5 deg) & height (+/-0.3 mm) -> dh_vert in [72.2, 73.4] mm <= 75.0 mm.
  [ ] C5. Gentle hand-launch glide test over soft indoor floor before any energized catapult test.
"""
(REP / 'Preflight.txt').write_text(preflight_txt, encoding='utf-8')

# ---------------------------------------------------------------------------
# 5. 05_Report/Changelog_F4_to_F5.md (Complete F4->F5 + Final Engineering Correction Log)
# ---------------------------------------------------------------------------
changelog_md = f"""# Engineering Change & Correction Log: R16-F4 FINAL -> R16-F5 FINAL

**Project**: UNNC AERO1004 Group 04 Indoor Glider  
**Baseline**: `R16F4_FINAL` (preserved untouched; 0 mismatches vs frozen `R16F4_FINAL/05_Report/SHA256.txt`)  
**Target**: `R16F5_FINAL` (co-pin interface & manufacturing revision; aerodynamic geometry preserved; final engineering corrections applied)  
**Release Status**: **HOLD** — Provisional launch interface pending physical launcher, standard hook, and test coupon verification.

## 1. Preserved F4 Core (60/67 CAD Parts & Aerodynamic Database Untouched)
- Wing (AG03 155×694 mm, +2° inc, 3° dih/side, 0° twist, dual P2 joiners, 4×7.5 spar, 18 ribs, EasyCoat), HT (286×52×3.80 @ +0.55°), VT (56→48×112 mm), fuselage/boom shell, `Frame0..6` (including unchanged `Frame2 @ -175..-173`), and F4 `new.npz` aero DB (`ΔCD = 0.012`) are preserved.
- Fixed F4's hidden `P[37]==12` hardcode in 6-DOF solver so F5 unconditionally uses `new.npz`.

## 2. Modified Native CAD Parts (7/67 Parts, Verified in SolidWorks 2026: 0/0/0)
| Part | F4 FINAL | F5 FINAL | Note |
|---|---|---|---|
| `F5_HookBase` (P2) | `X=[-6, 30]` | `X=[-200, -164], Z=[-28, -26]` | Forward co-pin mount centered at `X=-182` (**PROVISIONAL**) |
| `F5_HookREF` (REF) | `X=+12, Z=-32` | Shifted `-194 mm` -> `X=[-199, -165], Z=[-35, -28]` | Placeholder (**PROVISIONAL**) |
| `F5_BalanceBed` (B1) | `X=[-259, -179]` (`80×16`) | `X=[-259, -194]` (`65×16`) | Clears `DriveFrameF` with 21/8 mm margin around `BlockSPACE` |
| `F5_DriveFrameF / A` (B2) | `X=[1,3] / [21,23]` | `X=[-194,-192] / [-166,-164]` | 3-frame shear box with unchanged `Frame2 (-175..-173)` |
| `F5_ShoeR / L` (B4) | `Z_rear=-0.665` (`660.2 mm³`) | Extended `-5.0 mm` -> `Z_rear=-5.665` (`2100.2 mm³`) | 4-ply laminated B4 X–Z profiles; max protrusion below ACTUAL wing lower surface = **`9.809 mm` @ `(128, 168)`** (`9.146 mm` @ `(126, 160)`) |

## 3. Final Engineering Corrections Applied to R16-F5 FINAL
1. **`End` part location fixed everywhere**: Confirmed from `f5_sw_parts.csv` & `BOM.csv` that `End` (`B2 16×2 mm`) is the **nose end-cap at `X = -326..-324 mm` (center `-325`, `Z = -19..-17`)**, NOT tail `X = 354.75`. Fixed in `f5_manufacturing.py`, `layout.csv`, `R16F5_1to1.pdf`, `Assembly.txt`, `Freeze.csv`, and `R16F5_FINAL.html`.
2. **Mass definition fixed everywhere**: Confirmed from `BOM.csv` that dry mass **`38.3061 g @ X=59.580 mm`** **ALREADY INCLUDES** `HookREF` est. `1.00 g @ X=-182`, adhesives `1.95 g`, and `Group04` mark `0.04 g`, excluding ONLY independent ballast (`BlockSPACE = 3.2040 g @ X=-220`; bare CAD structure = `35.3161 g`). Removed all `"before hook mass"` / `"excl. hook"` wording; updated `Balance.html` and all F4 baseline comparison numbers directly from frozen `mass4.json` (`F4 dry = 37.9612 g @ 68.258 mm`, `F4 ballast = 4.4520 g`, `F4 loaded = 42.4132 g`, `F4 Iyy = 0.0008800 kg·m²`).
3. **Co-pin launch dynamics corrected**: Strictly clamped unilateral front reaction `N_f >= 0` (never using negative `N_f` to claim unilateral contact). Separated **Branch A (unconstrained premature nose lift-off when `a > aMax(v, μ)`, invalidating free-flight IC `α0=-8.1°, q0=0`)** vs **Branch B (unverified upper slot-wall downward constraint adding friction/snag risk)**. Reported exact `aMax0 = 10.141 / 9.302 / 8.462 m/s²` for `μ = 0 / 0.1 / 0.2`.
4. **Multi-body pin release & datum audit completed**:
   - Explicitly labeled `17.5° / 42 mm` flip as an **UNVERIFIED HYPOTHESIS** (never an actual aircraft pass rate); adding rebound jumps its belly-hit rate from `32/3000 (1.07%)` to **`907/3000 (30.23%)`**, matching straight drop **`932/3000 (31.07%)`**.
   - Explicitly separated **pin center vs pin top edge vs hook contact point**: if `Z=-32` is pin center for `φ=4/6/8 mm`, belly-drop contact jumps to **`45.70% / 53.83% / 61.67%`**, and `φ8` leaves `0.0 mm` initial gap to `HookBase (-28 mm)`.
   - Checked all 6 bodies continuously from `t=0..180 ms` (including `x ∈ [-182, -164]` before passing `HookBase`, rear roller vs wing lower surface aft of shoe, and sled deck `-12 mm` vs belly = **`66/3000 (2.20%)` hits**).
   - Strictly separated continuous first-`0.5 mm`-slack exit (`3000/3000 FAIL` for closed 12 mm U-slot) from end-of-delay check (`256/3000`). Added `hook_pin_gauge_spec.csv`.
5. **Actual wing-surface Shoe protrusion & structural audit (`shoe_audit_f5.csv`)**: Max protrusion below **actual wing lower surface** = **`9.809 mm` @ `(128, 168)`** (`9.146 mm` @ `(126, 160)`, `8.146 mm` below Pad; CAD bbox alone was `9.176 mm`); Shoe–Pad bond `288 mm²`, Pad–Wing `1504 mm²` directly over `WR/WL_Rib04 (Y=±159.78)` & `WR/WL_Spar (X=44..49)`, 4-ply lamination glue `0.039–0.079 g` total (CG `+0.116 mm`), `Rib04` bending `1.32 MPa`, tolerance `dh_vert ∈ [72.2, 73.4] mm ≤ 75`.
6. **Paired 3,000-sample F4 vs F5 risk attribution (`f5_attribution.csv`)**: Preserved exact paired results showing F5's small range gain (`+20.4 mm`) comes with **higher upper-tail stall/dive counts**: `liftLimit 825→876 (+51)`, `globalProxy 13→18 (+5)`, `outside 13→20 (+7)`, `dive 35→40 (+5)`. Controlled single-factor ablation proves the **primary cause is F5's `-0.903 g` (`-2.13%`) lighter loaded mass** (`42.413 → 41.510 g`, from saving `1.248 g` nose ballast), which alone causes `+56 liftLimit / +6 globalProxy / +8 outside / +5 dive / +24.5 mm range`; secondary cause is `Iyy +0.70%` (`+8 liftLimit / +2 dive`). Anti-stall performance did **NOT** improve.

## 4. Current Machinable Scope vs HOLD Scope
- **OK to cut / build now**: Test coupons (`Coupon_RootRib8mm_A/B`, `Coupon_Rib4mm`, `Coupon_Spar4x7p5`, `Coupon_JoinerP2_A/B`, `Coupon_M5_Tail`) and Page 4 non-energized 1:1 co-pin interface gauge.
- **HOLD (do NOT cut full sheets or launch yet)**: Flight airframe sheets (especially `HookBase`, `DriveFrameF/A`, laminated `ShoeR/L`), final hook bonding, and energized catapult launch until physical launcher/hook measurements (`hook_pin_gauge_spec.csv`) & test coupons pass.
"""
(REP / 'Changelog_F4_to_F5.md').write_text(changelog_md, encoding='utf-8')

# ---------------------------------------------------------------------------
# 6. 05_Report/R16F5_FINAL.html (Corrected Self-Contained Engineering Report)
# ---------------------------------------------------------------------------
def b64_img(path):
    return 'data:image/png;base64,' + base64.b64encode(Path(path).read_bytes()).decode('ascii')

def b64_svg(path):
    return 'data:image/svg+xml;base64,' + base64.b64encode(Path(path).read_bytes()).decode('ascii')

shoe_s = sens[sens['item'] == 'shoeDrag']
sd_4_15 = shoe_s[(shoe_s['v'] == 4.0) & (shoe_s['value'] == 0.0055)]['rangeCG'].iloc[0]
sd_4_30 = shoe_s[(shoe_s['v'] == 4.0) & (shoe_s['value'] == 0.007)]['rangeCG'].iloc[0]

stock_html_rows = ''.join(
    f"<tr><td>{r['stock']}</td><td>{r['description']}</td><td>{r['W_mm']:.0f}×{r['H_mm']:.0f}</td>"
    f"<td>{r['flight_parts']} + {r['coupons']}</td><td>{r['util_pct']:.2f}%</td>"
    f"<td>{r['min_gap_mm']:.3f}</td><td>¥{r['cost_RMB']:.1f}</td></tr>"
    for _, r in stock.iterrows()
)
rx0_sub = rx[(rx['mu'] == 0.0) & (rx['v'].isin([0.0, 2.0, 3.5, 4.0, 4.5])) & (rx['a'].isin([0.0, 5.0, 10.0, 12.0, 15.0]))]
rx_html_rows = ''.join(
    f"<tr><td>{r['v']:.1f}</td><td>{r['a']:.1f}</td><td>{r['front_unilat']:.4f}</td><td>{r['rear_unilat']:.4f}</td>"
    f"<td>{r['aMax']:.2f}</td><td>{r['pitchAccelIfSep_rads2']:.2f}</td><td>{r['upperWallForceIfConstrained_N']:.4f}</td>"
    f"<td class='{'bad' if r['separation']==1 else 'ok'}'>{r['departureIC_status']}</td></tr>"
    for _, r in rx0_sub.iterrows()
)
datum_html_rows = ''.join(
    f"<tr><td>{r['pin_datum']}</td><td>{r['pin_top_Z0_mm']:.1f}</td><td>{r['init_gap_to_HookBase_mm']:.1f}</td>"
    f"<td class='bad'>{r['bellyDropHit_cnt']} ({r['bellyDropHit_pct']:.2f}%)</td>"
    f"<td class='bad'>{r['hypFlipWithRebHit_cnt']} ({r['hypFlipWithRebHit_pct']:.2f}%)</td>"
    f"<td>{r['hypFlipNoRebHit_cnt']} (UNVERIFIED)</td><td>{r['sledBellyHit_cnt']}</td><td>{r['rearDropHit_cnt']} / {r['finiteRailHit_cnt']}</td></tr>"
    for _, r in datum_df.iterrows()
)
attrib_html_rows = ''.join(
    f"<tr><td>{r['variant']}</td><td>{r['d_rangeCG_mm']:+.2f} mm</td>"
    f"<td>{int(r['liftLimit_cnt'])} ({int(r['d_liftLimit_cnt']):+d})</td>"
    f"<td>{int(r['globalProxy_cnt'])} ({int(r['d_globalProxy_cnt']):+d})</td>"
    f"<td>{int(r['outside_cnt'])} ({int(r['d_outside_cnt']):+d})</td>"
    f"<td>{int(r['dive_cnt'])} ({int(r['d_dive_cnt']):+d})</td></tr>"
    for _, r in attrib_df.iterrows()
)
gauge_html_rows = ''.join(
    f"<tr><td><b>{r['ID']}</b></td><td>{r['Physical_Parameter']}</td><td>{r['Current_F5_Assumption']}</td><td>{r['Why_Critical_for_Release_Gate']}</td></tr>"
    for _, r in gauge_df.iterrows()
)

html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>UNNC AERO1004 Group 04 — R16-F5 FINAL Engineering Report (Corrected)</title>
<style>
body{{font-family:Segoe UI,Arial,sans-serif;max-width:1160px;margin:24px auto;padding:0 20px;color:#0f172a;background:#f8fafc;line-height:1.55}}
h1{{font-size:24px;margin-bottom:4px}} h2{{font-size:18px;border-bottom:2px solid #cbd5e1;padding-bottom:4px;margin-top:26px}}
h3{{font-size:15px;color:#0f766e;margin-top:16px}}
.banner{{background:#fef2f2;border:2px solid #dc2626;border-radius:10px;padding:14px 18px;margin:14px 0;color:#7f1d1d}}
.grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:14px 0}}
.kpi{{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:12px}}
.kpi .lbl{{font-size:12px;color:#475569}} .kpi .val{{font-size:17px;font-weight:700;color:#0f172a}}
.kpi .tag{{font-size:11px;display:inline-block;padding:1px 6px;border-radius:4px;margin-top:4px}}
.t-cad{{background:#dcfce7;color:#166534}} .t-sim{{background:#dbeafe;color:#1e40af}}
.t-assump{{background:#fef3c7;color:#92400e}} .t-hold{{background:#fee2e2;color:#991b1b}}
table{{width:100%;border-collapse:collapse;background:#fff;margin:10px 0;font-size:12.5px}}
th,td{{border:1px solid #cbd5e1;padding:6px 8px;text-align:left}} th{{background:#f1f5f9}}
.ok{{color:#166534;font-weight:700}} .bad{{color:#b91c1c;font-weight:700}}
img.fig{{max-width:100%;border:1px solid #cbd5e1;border-radius:8px;background:#fff;margin:8px 0}}
.svgbox{{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:8px;margin:8px 0}}
.fourcol{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.card{{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:12px 14px}}
</style></head><body>
<h1>UNNC AERO1004 Group 04 — R16-F5 FINAL Engineering Verification Report</h1>
<div style="color:#475569;font-size:13px">Co-Pin Interface &amp; Manufacturing Revision on Frozen F4 Aerodynamic Baseline | Final Engineering Audit &amp; Corrections Applied</div>

<div class="banner">
<strong>RELEASE GATE: HOLD — 接口待核，不放行全板切割与弹射 (NOT 100% LAUNCH-SAFE)</strong><br>
<b>Machinable NOW:</b> Pre-cut test coupons (<code>B2/B4/P2/M5</code>) and Page 4 non-energized 1:1 co-pin interface gauge ONLY.<br>
<b>On HOLD:</b> Full flight sheet cutting (especially <code>HookBase</code>, <code>DriveFrameF/A</code>, laminated <code>ShoeR/L</code>) and catapult launch until physical school launcher &amp; standard hook measurements (<code>hook_pin_gauge_spec.csv</code>) pass.
</div>

<div class="grid">
  <div class="kpi"><div class="lbl">SolidWorks 2026 Native CAD</div><div class="val">67 Parts | 0/0/0</div><div class="tag t-cad">CAD VERIFIED</div></div>
  <div class="kpi"><div class="lbl">700×700×250 Box Envelope</div><div class="val">{env['L']:.1f}×{env['W']:.1f}×{env['H']:.1f} mm</div><div class="tag t-cad">CAD VERIFIED</div></div>
  <div class="kpi"><div class="lbl">Dry (incl. 1g Hook) / Loaded</div><div class="val">{dry_g:.2f} / {tot_g:.2f} g</div><div class="tag t-cad">BOM VERIFIED (-0.90g vs F4)</div></div>
  <div class="kpi"><div class="lbl">MC3000 Range (CG / Rail)</div><div class="val">{f5_r['mean']:.3f} / {f5_s['mean']:.3f} m</div><div class="tag t-sim">SIM (+20mm; Stall +51)</div></div>
  <div class="kpi"><div class="lbl">Zero-Speed Lift-Off aMax0</div><div class="val">10.14 / 9.30 / 8.46 m/s²</div><div class="tag t-hold">mu=0 / 0.1 / 0.2</div></div>
  <div class="kpi"><div class="lbl">Pin Belly Hit (Datum A→B φ8)</div><div class="val" style="color:#b91c1c">31.1% → 61.7%</div><div class="tag t-hold">HOLD — VERIFY PIN</div></div>
  <div class="kpi"><div class="lbl">Max Shoe Protrusion vs Wing</div><div class="val">{shoe_audit['max_protrusion_below_actual_wing_mm']:.2f} mm @ (128,168)</div><div class="tag t-cad">ACTUAL WING SURFACE</div></div>
  <div class="kpi"><div class="lbl">Laser Gap &amp; Sheet Budget</div><div class="val">≥ 2.500 mm | ¥85.00</div><div class="tag t-cad">DXF VERIFIED</div></div>
</div>

<img class="fig" src="{b64_img(HERE / 'hero_f5.png')}" alt="R16-F5 Perspective CAD Render">

<h2>1. R16-F4 vs R16-F5 Exact Comparison &amp; Paired 3,000-Sample Attribution</h2>
<p><b>Mass Basis Note:</b> Both F4 (<code>{f4_dry_g:.4f} g</code>) and F5 (<code>{dry_g:.4f} g</code>) dry masses <b>already include</b> estimated <code>HookREF = 1.00 g</code>, adhesives (<code>1.95 g</code>), and <code>Group04</code> mark (<code>0.04 g</code>), excluding only independent ballast (<code>BlockSPACE</code>). Moving the hook bay forward saved <code>1.248 g</code> of nose ballast, making F5 <b><code>0.903 g (-2.13%)</code> lighter</b> than F4.</p>
<table>
<tr><th>Metric</th><th>R16-F4 FINAL (Frozen <code>mass4.json</code>)</th><th>R16-F5 FINAL</th><th>Delta / Engineering Interpretation</th></tr>
<tr><td>Dry Mass (incl. 1g est. hook) / Dry CG X</td><td>{f4_dry_g:.4f} g / {f4_dry_x:.3f} mm</td><td><b>{dry_g:.4f} g / {dry_x:.3f} mm</b></td><td>{dry_g-f4_dry_g:+.4f} g / {dry_x-f4_dry_x:+.3f} mm fwd</td></tr>
<tr><td>Independent Ballast @ (-220, 0, -18)</td><td>{f4_bal_g:.4f} g</td><td><b>{bal_g:.4f} g</b> (min ρ = 0.618 g/cm³)</td><td>{bal_g-f4_bal_g:+.4f} g (recalibrate after weighing)</td></tr>
<tr><td>Loaded Mass / CG / Pitch Inertia I_yy</td><td>{f4_tot_g:.4f} g / (38.00, 0, -0.247) / {f4_iyy:.6f}</td><td><b>{tot_g:.4f} g</b> / ({cg_x:.2f}, {cg_y:.3f}, +{cg_z:.3f}) / <b>{Iyy:.6f}</b></td><td><b>-0.903 g (-2.13%)</b>; I_yy +0.70%</td></tr>
<tr><td>MC3000 <code>rangeCG</code> mean / med / P10 / P90</td><td>{f4_r['mean']:.3f} / {f4_r['median']:.3f} / {f4_r['P10']:.3f} / {f4_r['P90']:.3f} m</td><td><b>{f5_r['mean']:.3f} / {f5_r['median']:.3f} / {f5_r['P10']:.3f} / {f5_r['P90']:.3f} m</b></td><td>+20.4 mm mean</td></tr>
<tr><td>MC3000 <code>scoreRail</code> mean / med / P10 / P90</td><td>{f4_s['mean']:.3f} / {f4_s['median']:.3f} / {f4_s['P10']:.3f} / {f4_s['P90']:.3f} m</td><td><b>{f5_s['mean']:.3f} / {f5_s['median']:.3f} / {f5_s['P10']:.3f} / {f5_s['P90']:.3f} m</b></td><td>+20.4 mm mean; Shoe drag +0.0015/+0.0030: -44/-86 mm</td></tr>
<tr><td>MC3000 Stall/Envelope Counts (out of 3,000)</td><td>liftLimit 825 | globalProxy 13 | outside 13 | dive 35</td><td class="bad">liftLimit 876 (+51) | globalProxy 18 (+5) | outside 20 (+7) | dive 40 (+5)</td><td><b>Anti-stall did NOT improve</b>; driven by -0.903 g lighter mass!</td></tr>
</table>

<h3>Controlled Single-Factor Ablation (Why F5 Stall/Dive Counts Increased)</h3>
<table>
<tr><th>Variant (Exact 3,000 Paired Samples)</th><th>Δ rangeCG mean</th><th>liftLimit (Δ)</th><th>globalProxy (Δ)</th><th>outside (Δ)</th><th>dive (Δ)</th></tr>
{attrib_html_rows}
</table>

<img class="fig" src="{b64_img(HERE / 'range_f5.png')}" alt="Paired MC & Multi-Body Clearance">

<h2>2. Co-Pin Launch Dynamics: Strict Unilateral (N_f ≥ 0) vs Unverified Slot Constraint</h2>
<p>Unilateral support <b>cannot sustain negative normal reaction</b>. Whenever rail acceleration exceeds <code>aMax(v, μ)</code> (at <code>v=0</code>: <code>10.141 m/s²</code> for <code>μ=0</code>, <code>9.302</code> for <code>μ=0.1</code>, <code>8.462</code> for <code>μ=0.2</code>), either: <b>(Branch A, Unconstrained)</b> the nose lifts off prematurely (<code>N_f = 0</code>), generating nose-up pitch acceleration that <b>invalidates the assumed free-flight departure IC (<code>α0=-8.1°, q0=0</code>)</b>; or <b>(Branch B, Unverified)</b> an upper hook slot wall must pull downward on the pin, adding upper-wall sliding drag and release snag risk.</p>
<img class="fig" src="{b64_img(ASM / 'CG_Rail.png')}" alt="CG & Co-Pin Rail Geometry">
<table>
<tr><th>v (m/s)</th><th>a (m/s²)</th><th>Unilateral N_f (N)</th><th>Unilateral N_r (N)</th><th>aMax (m/s²)</th><th>Branch A Pitch Accel (rad/s²)</th><th>Branch B Upper-Wall Pull (N)</th><th>Departure IC Status</th></tr>
{rx_html_rows}
</table>

<h2>3. Multi-Body Co-Pin Release Verification &amp; Physical Gauge Spec</h2>
<p><b>Important Warning:</b> The <code>17.5° / 42 mm</code> pivot-flip model is an <b>unverified hypothesis</b> and must NOT be interpreted as real aircraft pass rate; adding realistic rebound jumps its belly-hit rate from <code>32/3000</code> to <code>907/3000 (30.23%)</code>. Furthermore, distinguishing <b>pin top edge vs pin centerline</b> shifts clearance 1:1 by pin radius <code>R</code>. Closed 12 mm downward U-slot exit fails <b>3,000/3,000</b> at first 0.5 mm slack (<code>max pinAtSlack = 4.52 mm</code>), separate from the end-of-delay metric (<code>256/3000</code>). Sled deck assumed 12 mm below pin hits belly/HookREF in <code>66/3000 (2.20%)</code> samples.</p>
<table>
<tr><th>Pin Vertical Datum Assumption</th><th>Pin Top Z0 (mm)</th><th>Init Gap to HookBase (-28)</th><th>Belly Hit (Drop+Reb)</th><th>HYP Flip WITH Rebound</th><th>HYP Flip NO Rebound</th><th>Sled (-12mm) Hit</th><th>Rear / Finite Rail Hit</th></tr>
{datum_html_rows}
</table>

<h3>Required Physical Measurement &amp; Gauge Specification (<code>hook_pin_gauge_spec.csv</code>)</h3>
<table>
<tr><th>ID</th><th>Physical Parameter to Measure</th><th>Current F5 Assumption</th><th>Why Critical for Release Gate</th></tr>
{gauge_html_rows}
</table>

<h2>4. Actual Wing-Surface Shoe Protrusion, Load Path &amp; Manufacturing</h2>
<ul>
  <li><b>Actual Wing Lower Surface Protrusion (NOT just bbox):</b> While `ShoeR` CAD bounding-box Z-height is <code>{shoe_audit['shoe_bbox_height_mm']:.3f} mm</code>, maximum protrusion below the <b>actual AG03 wing lower surface</b> is <b><code>{shoe_audit['max_protrusion_below_actual_wing_mm']:.3f} mm</code> at <code>(X=128, Y=168)</code></b> (`Z_wlo=+3.859`, `Z_sole=-5.950`), and <code>{shoe_audit['contact_pt_126_160_protrusion_below_wing_mm']:.3f} mm</code> at roller contact `(126, 160)` (`8.146 mm` below `PadR`).</li>
  <li><b>Bonding, Lamination Glue &amp; Load Path:</b> `Shoe-to-Pad = 288 mm²/side`; `Pad-to-Wing = 1504 mm²/side` (`X=36..130, Y=±152..168`) directly straddling <code>WR/WL_Rib04 (Y=±159.78)</code> and overlapping <code>WR/WL_Spar (X=44..49)</code>. 4-ply B4 lamination glue mass across both sides = <code>0.039–0.079 g</code> (nom `0.059 g`, CG `+0.116 mm`). Worst launch load (`0.399 N/side`) gives `Rib04` bending `1.32 MPa`, `Shoe-Pad` friction peel `0.0008 MPa`. Worst-case `±0.6 mm` build tolerance keeps `dh_vert ∈ [72.2, 73.4] mm ≤ 75.0 mm`.</li>
  <li><b>`End` Part Station Corrected:</b> Verified `End` (`B2 16×2 mm`) is the <b>nose end-cap at `X=-326..-324 mm` (center `-325`, `Z=-19..-17`)</b> across `layout.csv`, `R16F5_1to1.pdf`, and `Assembly.txt`.</li>
</ul>

<table>
<tr><th>Stock</th><th>Description</th><th>Sheet (mm)</th><th>Parts (Flight + Coupons)</th><th>Util %</th><th>Min Gap (mm)</th><th>Cost (RMB)</th></tr>
{stock_html_rows}
<tr><td colspan="6"><b>TOTAL WHOLE-SHEET MATERIAL BUDGET (cap ≤ ¥100.0)</b></td><td><b>¥85.0</b></td></tr>
</table>

<img class="fig" src="{b64_img(ASM / 'Box.png')}" alt="Inspection Box">
<img class="fig" src="{b64_img(HERE / 'flight_f5.png')}" alt="Nominal Flight">
<img class="fig" src="{b64_img(HERE / 'pitch_f5.png')}" alt="Pitching Moment & Impulse Sensitivity">
<div class="svgbox"><b>B2 (2 mm Balsa — Unique-ID Mapping + Root/Regular Rib Test Coupons, min_gap = 2.500 mm)</b><br><img style="width:100%" src="{b64_svg(MFG / 'B2.svg')}" alt="B2 Nesting"></div>
<div class="svgbox"><b>B4 (4 mm Balsa — Spars, LE, TailSpar, 8× Laminated Shoe Plies + Spar Coupon, min_gap = 2.500 mm)</b><br><img style="width:100%" src="{b64_svg(MFG / 'B4.svg')}" alt="B4 Nesting"></div>
</body></html>
"""
(REP / 'R16F5_FINAL.html').write_text(html, encoding='utf-8')
print("Generated corrected Assembly.txt, Balance.html, Freeze.csv, Preflight.txt, Changelog_F4_to_F5.md, R16F5_FINAL.html")
