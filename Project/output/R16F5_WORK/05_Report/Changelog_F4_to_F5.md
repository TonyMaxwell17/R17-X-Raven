# Engineering Change & Correction Log: R16-F4 FINAL -> R16-F5 FINAL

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
