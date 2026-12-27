import csv, math, random
from math import hypot, tan, cos, sin, radians
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon as MplPoly
from f5_config import HERE, WORK, F5_PARAMS

MFG = WORK / '02_Manufacturing'
MFG.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------------------
# 1. Exact Unique-ID Part Geometry Generator (ZERO positional name mapping!)
# ---------------------------------------------------------------------------
def rect_poly(w, h):
    return [(0.0, 0.0), (w, 0.0), (w, h), (0.0, h)]

def poly_bbox(seq):
    xs = [p[0] for p in seq]
    ys = [p[1] for p in seq]
    return min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)

def poly_area(seq):
    return abs(sum(a * f - b * e for (a, b), (e, f) in zip(seq, seq[1:] + seq[:1]))) / 2.0

def norm_part(pid, stock, seq, holes=None, marks=None, is_coupon=False, note=''):
    x0, y0, w, h = poly_bbox(seq)
    nseq = [(x - x0, y - y0) for x, y in seq]
    nholes = [[(x - x0, y - y0) for x, y in hl] for hl in (holes or [])]
    nmarks = [((x1 - x0, y1 - y0), (x2 - x0, y2 - y0)) for (x1, y1), (x2, y2) in (marks or [])]
    return {
        'id': pid, 'stock': stock, 'poly': nseq, 'holes': nholes, 'marks': nmarks,
        'w': w, 'h': h, 'area': poly_area(nseq) - sum(poly_area(hl) for hl in nholes),
        'is_coupon': is_coupon, 'note': note,
    }

# Load AG03 airfoil (exact same source as F4 patterns.py)
af_main = np.loadtxt(HERE / 'negative/main.dat', skiprows=1) * 155.0
le_idx = int(af_main[:, 0].argmin())
af_up = af_main[le_idx::-1]
af_lo = af_main[le_idx:]

def make_rib_poly(is_root):
    u, v = (42.035, 50.035) if is_root else (44.035, 48.035)
    def curve(l, r, arr):
        n = 1 + int(abs(l - r))
        return [(t - 4.0, float(np.interp(t, arr[:, 0], arr[:, 1]))) for t in np.linspace(l, r, n)]
    return curve(4.0, u, af_up) + [(u - 4.0, 0.3), (v - 4.0, 0.3)] + curve(v, 145.0, af_up) + curve(145.0, 4.0, af_lo)

def make_rib_coupon_poly(slot_w):
    # Compact 36 mm chordwise test coupon centered on spar (X=28..64 mm) to test real laser kerf + spar/joiner fit
    xc = 46.035
    u, v = xc - slot_w / 2.0, xc + slot_w / 2.0
    def curve(l, r, arr):
        n = 1 + int(abs(l - r))
        return [(t - 28.0, float(np.interp(t, arr[:, 0], arr[:, 1]))) for t in np.linspace(l, r, n)]
    return curve(28.0, u, af_up) + [(u - 28.0, 0.3), (v - 28.0, 0.3)] + curve(v, 64.0, af_up) + curve(64.0, 28.0, af_lo)

def make_shoe_xz_profile():
    # Exact F5 Shoe X-Z cross-section (X=110..128 mm) matching SolidWorks F5_ShoeR.SLDPRT (Z=[-5.950, 3.226]):
    # Bottom sole: z_sole(x) = -5.95 + (128 - x) * tan(8.1 deg) -> Z=-3.388 @ X=110, Z=-5.950 @ X=128
    # Top mating Pad surface at Y=160: Z_top = 2.75 @ X=110 to 3.226 @ X=128 (9.176 mm total height at X=128)
    xs = np.linspace(110.0, 128.0, 10)
    z_top = np.linspace(2.75, 3.226, 10)
    bot = [(x - 110.0, -5.95 + (128.0 - x) * tan(radians(8.1))) for x in xs]
    top = [(x - 110.0, float(zt)) for x, zt in zip(xs[::-1], z_top[::-1])]
    return bot + top

def build_all_parts():
    parts = []
    # --- B1 (1 mm balsa) ---
    side_pts = [(x + 326.0, z + 26.0) for x, z in [(-326, -20), (-312, -26), (200, -26), (200, -6), (-268, -6), (-316, -12), (-326, -16)]]
    parts.append(norm_part('SideL', 'B1', side_pts, note='526x20 port side'))
    parts.append(norm_part('SideR', 'B1', side_pts, note='526x20 stbd side'))
    parts.append(norm_part('Belly', 'B1', rect_poly(512.0, 16.0)))
    parts.append(norm_part('DeckSeal', 'B1', rect_poly(232.0, 16.0)))
    parts.append(norm_part('DeckWing', 'B1', rect_poly(236.0, 16.0)))
    # F5 modified BalanceBed: X=-259..-194 -> 65 x 16 mm!
    parts.append(norm_part('BalanceBed', 'B1', rect_poly(65.0, 16.0), note='F5 shortened 65x16 X=-259..-194'))
    parts.append(norm_part('Bow0', 'B1', rect_poly(hypot(14.0, 6.0), 16.0)))
    parts.append(norm_part('Bow1', 'B1', rect_poly(hypot(10.0, 4.0), 16.0)))
    parts.append(norm_part('Bow2', 'B1', rect_poly(hypot(48.0, 6.0), 16.0)))
    parts.append(norm_part('LapL', 'B1', rect_poly(30.1, 14.0)))
    parts.append(norm_part('LapR', 'B1', rect_poly(30.1, 14.0)))
    parts.append(norm_part('FinKey', 'B1', rect_poly(10.0, 22.0)))
    L_side = hypot(154.75, 6.0)
    t_side = [(0.0, 0.0), (L_side, 17.0), (L_side, 23.0), (0.0, 20.0)]
    parts.append(norm_part('TaperSideL', 'B1', t_side))
    parts.append(norm_part('TaperSideR', 'B1', t_side))
    L_deck = hypot(154.75, 3.0)
    t_deck = [(0.0, 0.0), (L_deck, 6.0), (L_deck, 10.0), (0.0, 16.0)]
    sx, sy, sw, sh = 121.0 * L_deck / 154.75, 8.0, 10.0 * L_deck / 154.75, 1.0
    deck_slot = [(sx - sw/2, sy - sh/2), (sx + sw/2, sy - sh/2), (sx + sw/2, sy + sh/2), (sx - sw/2, sy + sh/2)]
    parts.append(norm_part('TaperDeck', 'B1', t_deck, holes=[deck_slot]))
    L_flr = hypot(154.75, 17.0)
    t_flr = [(0.0, 0.0), (L_flr, 6.0), (L_flr, 10.0), (0.0, 16.0)]
    parts.append(norm_part('TaperFloor', 'B1', t_flr))
    parts.append(norm_part('PadR', 'B1', rect_poly(95.0, 16.5)))
    parts.append(norm_part('PadL', 'B1', rect_poly(95.0, 16.5)))

    # --- B2 (2 mm balsa) --- EXACT IDs attached directly! No positional mapping bug!
    b2_bulkheads = [
        ('Frame0', 16.0, 12.625, 'X=-311'),
        ('Frame1', 16.0, 16.75,  'X=-278'),
        ('Frame2', 16.0, 18.0,   'X=-175 (kept; middle hook-bay frame)'),
        ('Frame3', 16.0, 18.0,   'X=-37'),
        ('Frame4', 16.0, 18.0,   'X=45.5'),
        ('Frame5', 16.0, 18.0,   'X=124'),
        ('Frame6', 16.0, 18.0,   'X=181'),
        ('DriveFrameF', 16.0, 18.0, 'F5 forward hook-bay frame X=-194..-192'),
        ('DriveFrameA', 16.0, 18.0, 'F5 aft hook-bay frame X=-166..-164'),
        ('End', 16.0, 2.0,       'Nose end-cap X=-326..-324 (center -325, Z=-19..-17)'),
        ('TailWeb', 11.193, 12.392, 'Boom web'),
        ('KeyWeb', 6.695, 7.144,    'Hand notch 1 wide to Z=-8'),
    ]
    for pid, w, h, nt in b2_bulkheads:
        parts.append(norm_part(pid, 'B2', rect_poly(w, h), note=nt))
    for side in ('R', 'L'):
        for j in range(9):
            parts.append(norm_part(f'W{side}_Rib{j:02d}', 'B2', make_rib_poly(j == 0),
                                   note='8mm root slot' if j == 0 else '4mm spar slot'))
    parts.append(norm_part('WR_TE', 'B2', rect_poly(347.0, 10.0)))
    parts.append(norm_part('WL_TE', 'B2', rect_poly(347.0, 10.0)))
    parts.append(norm_part('SeatR', 'B2', rect_poly(133.0, 5.0)))
    parts.append(norm_part('SeatL', 'B2', rect_poly(133.0, 5.0)))
    # F5 mandatory test coupons on B2 (root-rib 8mm slot + regular-rib 4mm slot)
    parts.append(norm_part('Coupon_RootRib8mm_A', 'B2', make_rib_coupon_poly(8.0), is_coupon=True, note='Test cut: 8mm root slot kerf check'))
    parts.append(norm_part('Coupon_RootRib8mm_B', 'B2', make_rib_coupon_poly(8.0), is_coupon=True, note='Test cut: 8mm root slot backup'))
    parts.append(norm_part('Coupon_Rib4mm', 'B2', make_rib_coupon_poly(4.0), is_coupon=True, note='Test cut: 4mm spar slot kerf check'))

    # --- B4 (4 mm balsa) ---
    parts.append(norm_part('WR_Spar', 'B4', rect_poly(347.0, 7.5)))
    parts.append(norm_part('WL_Spar', 'B4', rect_poly(347.0, 7.5)))
    parts.append(norm_part('WR_LE', 'B4', rect_poly(347.0, 5.2)))
    parts.append(norm_part('WL_LE', 'B4', rect_poly(347.0, 5.2)))
    parts.append(norm_part('TailSpar', 'B4', rect_poly(286.0, 2.0)))
    parts.append(norm_part('Saddle', 'B4', rect_poly(46.0, 4.0)))
    # F5 Extended Rear Shoes: 4-ply laminated X-Z profile strips (4 x 4mm = 16mm width, exact 8.1 deg sole)
    shoe_prof = make_shoe_xz_profile()
    for side in ('R', 'L'):
        for ply in range(1, 5):
            parts.append(norm_part(f'Shoe{side}_Ply{ply}', 'B4', shoe_prof,
                                   note=f'F5 laminated shoe {side} ply {ply}/4 (4x4=16mm wide, 8.1deg sole, PROVISIONAL)'))
    parts.append(norm_part('Coupon_Spar4x7p5', 'B4', rect_poly(40.0, 7.5), is_coupon=True, note='Test cut: 4x7.5 spar kerf fit'))

    # --- P2 (2 mm birch ply) ---
    marks_hb = [((16.0, 8.0), (20.0, 8.0)), ((18.0, 6.0), (18.0, 10.0))]
    parts.append(norm_part('HookBase', 'P2', rect_poly(36.0, 16.0), marks=marks_hb,
                           note='F5 co-pin HookBase X=-200..-164 (PROVISIONAL)'))
    w_j = 36.0 * cos(radians(3.0))
    joiner_pts = [(w_j + t, b + abs(t) * tan(radians(3.0))) for t, b in [(-w_j, 0), (0, 0), (w_j, 0), (w_j, 7.2), (0, 7.2), (-w_j, 7.2)]]
    parts.append(norm_part('JoinerF', 'P2', joiner_pts))
    parts.append(norm_part('JoinerA', 'P2', joiner_pts))
    parts.append(norm_part('Coupon_JoinerP2_A', 'P2', rect_poly(36.0, 7.2), is_coupon=True, note='Test cut: P2 joiner + spar 8mm stack check'))
    parts.append(norm_part('Coupon_JoinerP2_B', 'P2', rect_poly(36.0, 7.2), is_coupon=True, note='Test cut: P2 joiner pair check'))

    # --- M5 (5 mm MPP foam) ---
    parts.append(norm_part('Fin', 'M5', [(0.0, 0.0), (56.0, 0.0), (48.0, 112.0), (0.0, 112.0)]))
    parts.append(norm_part('FinCollar', 'M5', rect_poly(41.0, 5.0)))
    stab_slot = [(142.5, 20.25), (143.5, 20.25), (143.5, 30.25), (142.5, 30.25)]
    parts.append(norm_part('Stab', 'M5', rect_poly(286.0, 52.0), holes=[stab_slot]))
    parts.append(norm_part('Coupon_M5_Tail', 'M5', rect_poly(60.0, 52.0), is_coupon=True, note='Test cut: M5 tail slicing & sanding coupon'))

    return parts

parts = build_all_parts()

# ---------------------------------------------------------------------------
# 2. Strict Geometry & ID Assertions (Guarantees B2 Bug CANNOT recur!)
# ---------------------------------------------------------------------------
pmap = {p['id']: p for p in parts}
assert len(pmap) == len(parts), "Duplicate part ID detected!"
assert 'HookREF' not in pmap and 'BlockSPACE' not in pmap, "Reference parts must not be in cutting sheets!"
expected_b2_dims = {
    'Frame0': (16.0, 12.625), 'Frame1': (16.0, 16.75), 'Frame2': (16.0, 18.0),
    'Frame3': (16.0, 18.0), 'Frame4': (16.0, 18.0), 'Frame5': (16.0, 18.0), 'Frame6': (16.0, 18.0),
    'DriveFrameF': (16.0, 18.0), 'DriveFrameA': (16.0, 18.0), 'End': (16.0, 2.0),
    'TailWeb': (11.193, 12.392), 'KeyWeb': (6.695, 7.144),
}
for k, (ew, eh) in expected_b2_dims.items():
    p = pmap[k]
    assert p['stock'] == 'B2' and abs(p['w'] - ew) < 1e-4 and abs(p['h'] - eh) < 1e-4, \
        f"B2 dimension mismatch on {k}: got ({p['w']},{p['h']}), exp ({ew},{eh})"
assert abs(pmap['BalanceBed']['w'] - 65.0) < 1e-4 and abs(pmap['BalanceBed']['h'] - 16.0) < 1e-4
assert abs(pmap['HookBase']['w'] - 36.0) < 1e-4 and abs(pmap['HookBase']['h'] - 16.0) < 1e-4
for side in ('R', 'L'):
    for j in range(9):
        rp = pmap[f'W{side}_Rib{j:02d}']
        assert abs(rp['w'] - 141.0) < 0.05
print("All unique-ID part geometry assertions PASSED (including all 12 B2 bulkheads & 18 ribs)!")

# ---------------------------------------------------------------------------
# 3. Laser Sheet Nesting with STRICT gap >= 2.5 mm & margin >= 2.0 mm
# ---------------------------------------------------------------------------
STOCK_SHEETS = [
    ('B1', 1000.0, 100.0, 7.5, '1 mm balsa sheet'),
    ('B2', 1000.0, 100.0, 9.0, '2 mm balsa sheet'),
    ('B4', 1000.0, 100.0, 13.0, '4 mm balsa sheet'),
    ('M5', 900.0, 500.0, 12.0, '5 mm MPP foam sheet'),
    ('P2', 460.0, 457.0, 30.0, '2 mm birch ply sheet'),
]
GAP = F5_PARAMS['nest_gap_mm']     # 2.5 mm
MARGIN = 2.0                       # 2.0 mm sheet border margin

def nest_sheet(group, W, H, gap=GAP, margin=MARGIN):
    R = random.Random(202605)
    for trial in range(800):
        placed = []
        if trial == 0:
            order = sorted(group, key=lambda t: -(t['w'] * t['h']))
        elif trial == 1:
            order = sorted(group, key=lambda t: -(t['h'] * 1000.0 + t['w']))
        elif trial == 2:
            order = sorted(group, key=lambda t: -(t['w'] * 1000.0 + t['h']))
        else:
            order = sorted(group, key=lambda t: -((t['w'] + 1.0)**0.75 * t['h'] * R.uniform(0.55, 1.45)))
        for obj in order:
            w, h = obj['w'], obj['h']
            spots = []
            xs = sorted({margin, *[round(a + o['w'] + gap, 6) for a, b, o in placed]})
            for x in xs:
                if x + w > W - margin + 1e-6:
                    continue
                y = margin
                for a, b, o in sorted(placed, key=lambda r: r[1]):
                    if x < a + o['w'] + gap - 1e-6 and x + w + gap > a + 1e-6 and y + h + gap > b + 1e-6:
                        y = max(y, b + o['h'] + gap)
                if y + h <= H - margin + 1e-6:
                    spots.append((y, x))
            if not spots:
                break
            y, x = min(spots)
            placed.append((x, y, obj))
        if len(placed) == len(group):
            return placed, trial
    raise RuntimeError(f"Failed to nest {len(group)} parts on {W}x{H} with gap={gap} mm!")

def verify_clearance(placed, W, H, req_gap=GAP, req_margin=MARGIN):
    min_edge = 1e9
    for x, y, o in placed:
        min_edge = min(min_edge, x, y, W - (x + o['w']), H - (y + o['h']))
    min_pair = 1e9
    worst_pair = None
    for i in range(len(placed)):
        x1, y1, o1 = placed[i]
        for j in range(i + 1, len(placed)):
            x2, y2, o2 = placed[j]
            dx = max(0.0, max(x1 - (x2 + o2['w']), x2 - (x1 + o1['w'])))
            dy = max(0.0, max(y1 - (y2 + o2['h']), y2 - (y1 + o1['h'])))
            # Axis-aligned L_inf gap (separating gap in X or Y) and Euclidean bbox gap
            sep = max(dx, dy) if (dx == 0 or dy == 0) else hypot(dx, dy)
            if sep < min_pair:
                min_pair = sep
                worst_pair = (o1['id'], o2['id'])
    assert min_edge >= req_margin - 1e-4, f"Edge margin violated: {min_edge:.4f} < {req_margin}"
    assert min_pair >= req_gap - 1e-4, f"Pair gap violated: {min_pair:.4f} < {req_gap} on {worst_pair}"
    return min_edge, min_pair, worst_pair

audit_rows = []
stock_rows = []
placed_by_stock = {}

for layer, W, H, price, desc in STOCK_SHEETS:
    group = [p for p in parts if p['stock'] == layer]
    placed, trial = nest_sheet(group, W, H)
    min_edge, min_pair, wp = verify_clearance(placed, W, H)
    placed_by_stock[layer] = (placed, W, H)
    net_area = sum(p['area'] for p in group)
    util = 100.0 * net_area / (W * H)
    n_flight = sum(1 for p in group if not p['is_coupon'])
    n_coup = sum(1 for p in group if p['is_coupon'])
    print(f"Sheet {layer}: {len(placed)}/{len(group)} parts ({n_flight} flight + {n_coup} coupons), trial={trial}, util={util:.2f}%, min_gap={min_pair:.3f} mm ({wp}), min_edge={min_edge:.3f} mm -> PASS")
    stock_rows.append([layer, desc, W, H, 1, price, price, n_flight, n_coup, round(util, 2), round(min_pair, 3), round(min_edge, 3)])

    # Export DXF (mm, INNER/CUT/MARK layers)
    dxf = ['0', 'SECTION', '2', 'HEADER', '9', '$INSUNITS', '70', '4', '0', 'ENDSEC', '0', 'SECTION', '2', 'ENTITIES']
    def dxf_line(x1, y1, x2, y2, lay='CUT'):
        dxf.extend(map(str, [0, 'LINE', 8, lay, 10, round(x1, 4), 20, round(y1, 4), 11, round(x2, 4), 21, round(y2, 4)]))

    svg_polys = []
    svg_holes = []
    svg_marks = []
    svg_labels = []
    for x, y, o in placed:
        audit_rows.append([layer, round(x, 3), round(y, 3), round(o['w'], 3), round(o['h'], 3), o['id'], 'COUPON' if o['is_coupon'] else 'FLIGHT', o['note']])
        pts = [(x + a, y + b) for a, b in o['poly']]
        fill = '#f7d694' if o['is_coupon'] else '#b4d9d2'
        svg_polys.append(f'<polygon points="{" ".join(f"{px:.3f},{py:.3f}" for px, py in pts)}" fill="{fill}"/>')
        for (a, b), (e, f) in zip(pts, pts[1:] + pts[:1]):
            dxf_line(a, b, e, f, 'CUT')
        for hl in o['holes']:
            hpts = [(x + a, y + b) for a, b in hl]
            svg_holes.append(f'<polygon points="{" ".join(f"{px:.3f},{py:.3f}" for px, py in hpts)}" fill="#f8f3e6" stroke="#b91c1c"/>')
            for (a, b), (e, f) in zip(hpts, hpts[1:] + hpts[:1]):
                dxf_line(a, b, e, f, 'INNER')
        for (x1, y1), (x2, y2) in o['marks']:
            dxf_line(x + x1, y + y1, x + x2, y + y2, 'MARK')
            svg_marks.append(f'<line x1="{x+x1:.3f}" y1="{y+y1:.3f}" x2="{x+x2:.3f}" y2="{y+y2:.3f}" stroke="#d97706" stroke-width="0.6"/>')
        # Add tiny readable part ID label inside SVG (in upright screen coords!)
        fs = min(4.2, max(1.8, min(o['w'] * 0.14, o['h'] * 0.45)))
        cx_lbl, cy_lbl = x + o['w'] * 0.5, H - (y + o['h'] * 0.5)
        svg_labels.append(f'<text x="{cx_lbl:.2f}" y="{cy_lbl:.2f}" font-size="{fs:.2f}" font-family="sans-serif" fill="#0f292e" text-anchor="middle" dominant-baseline="middle">{o["id"]}</text>')

    dxf.extend(['0', 'ENDSEC', '0', 'EOF'])
    (MFG / f'{layer}.dxf').write_text('\n'.join(dxf) + '\n', encoding='utf-8')

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W:g} {H:g}">'
        f'<rect width="{W:g}" height="{H:g}" fill="#f8f3e6" stroke="#ac986d" stroke-width="0.8"/>'
        f'<g transform="translate(0 {H:g}) scale(1 -1)" stroke="#124e53" stroke-width="0.45">'
        + ''.join(svg_polys) + ''.join(svg_holes) + ''.join(svg_marks)
        + '</g>'
        + ''.join(svg_labels)
        + '</svg>'
    )
    (MFG / f'{layer}.svg').write_text(svg, encoding='utf-8')

# Add EasyCoat to Stock.csv
stock_rows.append(['EasyCoat', '60 gsm covering film (2 panels 365x330)', 1000.0, 600.0, 1, 13.5, 13.5, 2, 0, 40.15, 0.0, 0.0])
total_cost = sum(r[6] for r in stock_rows)
assert abs(total_cost - 85.0) < 1e-6, f"Budget drifted: {total_cost}"
print(f"Total material budget = {total_cost:.2f} RMB (<= 100 RMB PASS)")

with open(MFG / 'layout.csv', 'w', newline='', encoding='utf-8') as f:
    csv.writer(f).writerows([['stock', 'x', 'y', 'width', 'height', 'part', 'kind', 'note'], *audit_rows])
with open(MFG / 'Stock.csv', 'w', newline='', encoding='utf-8') as f:
    csv.writer(f).writerows([['stock', 'description', 'W_mm', 'H_mm', 'sheets', 'unit_RMB', 'cost_RMB', 'flight_parts', 'coupons', 'util_pct', 'min_gap_mm', 'min_edge_mm'], *stock_rows])

# ---------------------------------------------------------------------------
# 4. Exact 1:1 A2 (594 x 420 mm) Vector PDF: R16F5_1to1.pdf
# ---------------------------------------------------------------------------
A2_W, A2_H = 594.0, 420.0
INCH = 25.4

def new_a2_page():
    fig = plt.figure(figsize=(A2_W / INCH, A2_H / INCH), dpi=300)
    ax = fig.add_axes([0.0, 0.0, 1.0, 1.0])
    ax.set_xlim(0.0, A2_W)
    ax.set_ylim(0.0, A2_H)
    ax.set_aspect('equal')
    ax.axis('off')
    # Border frame
    ax.plot([8, A2_W-8, A2_W-8, 8, 8], [8, 8, A2_H-8, A2_H-8, 8], color='#334155', lw=0.4)
    return fig, ax

def draw_poly(ax, pts, ox=0.0, oy=0.0, color='#0f172a', lw=0.45, ls='-', fill=None):
    xy = [(ox + x, oy + y) for x, y in pts]
    if fill:
        ax.add_patch(MplPoly(xy, closed=True, facecolor=fill, edgecolor=color, linewidth=lw, linestyle=ls))
    else:
        xs = [p[0] for p in xy] + [xy[0][0]]
        ys = [p[1] for p in xy] + [xy[0][1]]
        ax.plot(xs, ys, color=color, lw=lw, ls=ls)

def draw_part(ax, pid, ox, oy, label=None, color='#0f172a', fill='#f8fafc', prov=False):
    p = pmap[pid]
    ec = '#b91c1c' if prov else color
    fc = '#fef2f2' if prov else fill
    draw_poly(ax, p['poly'], ox, oy, color=ec, lw=0.5, fill=fc)
    for hl in p['holes']:
        draw_poly(ax, hl, ox, oy, color='#dc2626', lw=0.4, ls='--', fill='#ffffff')
    for (x1, y1), (x2, y2) in p['marks']:
        ax.plot([ox + x1, ox + x2], [oy + y1, oy + y2], color='#d97706', lw=0.45)
    if label:
        ax.text(ox, oy - 3.8, label, fontsize=6.2, color='#b91c1c' if prov else '#1e293b', family='DejaVu Sans')

def draw_scale_bar(ax, x0=22.0, y0=18.0):
    ax.plot([x0, x0 + 100.0], [y0, y0], color='#000000', lw=0.8)
    for dx in (0, 10, 20, 50, 100):
        h = 3.0 if dx in (0, 50, 100) else 1.8
        ax.plot([x0 + dx, x0 + dx], [y0 - h, y0 + h], color='#000000', lw=0.6)
    ax.text(x0 + 105.0, y0 - 1.2, '100.0 mm EXACT 1:1 SCALE CHECK (verify with steel ruler before cutting)', fontsize=6.5, fontweight='bold')

pdf_path = MFG / 'R16F5_1to1.pdf'
scratch_dir = Path(r'C:\Users\18008\.gemini\antigravity\brain\f9be447f-9349-4f33-93b3-c406984afdfd\scratch')
scratch_dir.mkdir(parents=True, exist_ok=True)

with PdfPages(pdf_path) as pdf:
    # --- PAGE 1: STRAIGHT FUSELAGE (F5) ---
    fig, ax = new_a2_page()
    ax.text(20, 398, 'R16-F5  /  STRAIGHT FUSELAGE & FORWARD CO-PIN HOOK BAY  /  A2 1:1 (mm)', fontsize=11, fontweight='bold')
    ax.text(20, 389, 'Print at 100% scale (NO fit-to-page). Laser gap=2.5 mm in DXF. B1/B2/B4=balsa, P2=birch ply. Grain along X.', fontsize=7)
    ax.text(20, 381, 'STATUS: PROVISIONAL INTERFACE — DO NOT CUT FULL SHEETS until school launcher pin/hook & test coupons pass!', fontsize=7.5, color='#b91c1c', fontweight='bold')

    draw_part(ax, 'SideL', 24, 346, 'B1 SideL  526 x 20  (unperforated; glue internal frames at stations below)')
    draw_part(ax, 'SideR', 24, 314, 'B1 SideR  526 x 20  (Group 04 text inside 42x10 at X=75)')
    # Mark F5 frame stations lightly on SideL for assembly reference
    for fx, fn in [(-325,'End'),(-311,'F0'),(-278,'F1'),(-194,'DF'),(-175,'F2'),(-166,'DA'),(-37,'F3'),(45.5,'F4'),(124,'F5'),(181,'F6')]:
        sx = 24 + (fx + 326.0)
        ax.plot([sx, sx], [346, 366], color='#94a3b8', lw=0.3, ls=':')
        ax.text(sx - 2, 367.5, fn, fontsize=5.0, color='#475569')
    draw_part(ax, 'Belly', 24, 282, 'B1 Belly  512 x 16')
    draw_part(ax, 'DeckSeal', 24, 254, 'B1 DeckSeal  232 x 16  (bond after CG balance)')
    draw_part(ax, 'DeckWing', 270, 254, 'B1 DeckWing  236 x 16')
    draw_part(ax, 'BalanceBed', 24, 222, 'B1 BalanceBed  65 x 16  [F5: X=-259..-194, ballast @ X=-220]', prov=True)
    draw_part(ax, 'HookBase', 120, 222, 'P2 HookBase  36 x 16  [F5 PROVISIONAL: X=-200..-164, hook @ X=-182]', prov=True)
    draw_part(ax, 'Bow0', 300, 222, 'B1 Bow0')
    draw_part(ax, 'Bow1', 330, 222, 'B1 Bow1')
    draw_part(ax, 'Bow2', 360, 222, 'B1 Bow2')
    draw_part(ax, 'LapL', 435, 222, 'B1 LapL')
    draw_part(ax, 'LapR', 480, 222, 'B1 LapR')

    b2_order = ['Frame0','Frame1','Frame2','Frame3','Frame4','Frame5','Frame6','DriveFrameF','DriveFrameA','End','TailWeb','KeyWeb']
    xcur = 24.0
    for pid in b2_order:
        is_p = pid in ('DriveFrameF', 'DriveFrameA')
        draw_part(ax, pid, xcur, 182, pid, prov=is_p)
        xcur += max(pmap[pid]['w'] + 10.0, 25.0)
    draw_part(ax, 'FinKey', 360, 182, 'B1 FinKey 10x22')

    draw_part(ax, 'TaperSideL', 24, 134, 'B1 TaperSideL (bevel to fit)')
    draw_part(ax, 'TaperSideR', 204, 134, 'B1 TaperSideR (bevel to fit)')
    draw_part(ax, 'TaperDeck', 24, 98, 'B1 TaperDeck (1x10 FinKey slot)')
    draw_part(ax, 'TaperFloor', 24, 66, 'B1 TaperFloor')

    notes_p1 = [
        'F5 FORWARD CO-PIN HOOK BAY (PROVISIONAL):',
        '  HookBase (P2): X=-200..-164 mm, Z=-28..-26 mm; hook load pt (-182, 0, -32).',
        '  3-frame shear transfer: DriveFrameF (X=-194..-192), Frame2 (X=-175..-173),',
        '  DriveFrameA (X=-166..-164). ZERO overlap with BalanceBed (X=-259..-194).',
        '  Ballast bay BlockSPACE: X=-238..-202 (36x12x12 mm), nom 3.204 g @ X=-220.',
        '  End (B2 16x2): NOSE END-CAP at X=-326..-324 (center -325, Z=-19..-17).',
        '  All joints bonded (no mechanical fasteners). School hook only.',
        '  Frame X (mm from wing LE): -325(End) / -311(F0) / -278(F1) / -194(DF) /',
        '  -175(F2) / -166(DA) / -37(F3) / 45.5(F4) / 124(F5) / 181(F6).',
    ]
    for idx, ln in enumerate(notes_p1):
        ax.text(392, 160 - idx * 8.5, ln, fontsize=6.2, color='#b91c1c' if idx == 0 else '#1e293b')
    draw_scale_bar(ax)
    pdf.savefig(fig)
    fig.savefig(scratch_dir / 'f5_1to1_p1.png', dpi=150)
    plt.close(fig)

    # --- PAGE 2: WING + TAIL + 4-PLY B4 SHOES (F5) ---
    fig, ax = new_a2_page()
    ax.text(20, 398, 'R16-F5  /  WING + TAIL + LAMINATED 4-PLY B4 REAR SHOES  /  A2 1:1 (mm)', fontsize=11, fontweight='bold')
    ax.text(20, 389, 'Aerodynamic geometry preserved from R16-F4 (AG03 155x694, +2 deg inc, 3 deg dih; HT 286x52 @ +0.55 deg; VT 56->48x112).', fontsize=7)
    for j in range(9):
        draw_part(ax, f'WR_Rib{j:02d}', 20, 368 - 14.5 * j, f'WR_Rib{j:02d}' if j in (0, 8) else None)
        draw_part(ax, f'WL_Rib{j:02d}', 182, 368 - 14.5 * j, f'WL_Rib{j:02d}' if j in (0, 8) else None)
    ax.text(20, 236, 'B2: 18 ribs (top row WR/WL_Rib00 = 8 mm root slots; Rib01..08 = 4 mm spar slots).', fontsize=6.5)

    draw_part(ax, 'WR_Spar', 20, 218, 'B4 WR_Spar 347x7.5')
    draw_part(ax, 'WL_Spar', 20, 203, 'B4 WL_Spar 347x7.5')
    draw_part(ax, 'WR_LE', 20, 186, 'B4 WR_LE 347x5.2')
    draw_part(ax, 'WL_LE', 20, 173, 'B4 WL_LE 347x5.2')
    draw_part(ax, 'WR_TE', 20, 152, 'B2 WR_TE 347x10')
    draw_part(ax, 'WL_TE', 20, 135, 'B2 WL_TE 347x10')
    draw_part(ax, 'PadR', 20, 108, 'B1 PadR 95x16.5')
    draw_part(ax, 'PadL', 20, 84, 'B1 PadL 95x16.5')
    draw_part(ax, 'JoinerF', 130, 108, 'P2 JoinerF')
    draw_part(ax, 'JoinerA', 130, 84, 'P2 JoinerA')
    draw_part(ax, 'SeatR', 392, 224, 'B2 SeatR 133x5')
    draw_part(ax, 'SeatL', 392, 210, 'B2 SeatL 133x5')
    draw_part(ax, 'TailSpar', 20, 62, 'B4 TailSpar 286x2')

    # F5 4-ply laminated B4 Shoe profiles (8 plies)
    for k in range(4):
        draw_part(ax, f'ShoeR_Ply{k+1}', 225 + 28 * k, 108, f'ShoeR P{k+1}', prov=True)
        draw_part(ax, f'ShoeL_Ply{k+1}', 225 + 28 * k, 84, f'ShoeL P{k+1}', prov=True)
    ax.text(225, 68, 'F5 Rear Shoe (PROVISIONAL): laminate 4x B4 plies (4x4=16 mm wide) per side; sole 8.1 deg, Z_rear=-5.665 mm @ X=126, Y=+/-160.', fontsize=6.0, color='#b91c1c')

    draw_part(ax, 'Fin', 392, 250, 'M5 Fin 56->48 x 112')
    draw_part(ax, 'Saddle', 466, 270, 'B4 Saddle 46x4')
    draw_part(ax, 'FinCollar', 466, 290, 'M5 FinCollar 41x5')
    draw_part(ax, 'Stab', 290, 12, 'M5 Stab 286x52 (slot 1x10; sand to HT 3.80 mm)')
    ax.text(20, 42, 'Film (EasyCoat 60 gsm): cut 2 rectangular panels 365 x 330 mm separately.', fontsize=6.5)
    draw_scale_bar(ax)
    pdf.savefig(fig)
    fig.savefig(scratch_dir / 'f5_1to1_p2.png', dpi=150)
    plt.close(fig)

    # --- PAGE 3: JIGS, TEST COUPONS & NON-ENERGIZED CO-PIN INTERFACE GAUGE ---
    fig, ax = new_a2_page()
    ax.text(20, 398, 'R16-F5  /  JIGS, SANDING GAUGES, TEST COUPONS & CO-PIN INTERFACE GAUGE  /  A2 1:1 (mm)', fontsize=10.5, fontweight='bold')
    ax.text(20, 389, 'Cut test coupons FIRST on scrap/corner stock to verify real laser kerf before full-sheet cutting. Do NOT bond jigs to aircraft.', fontsize=7)

    # Angle jigs
    for x, y, w, ang, label in [
        (20, 344, 347, 3.0, 'Half-span dihedral jig (3 deg)'),
        (20, 306, 155, 2.0, 'Wing incidence jig (2 deg)'),
        (200, 306, 208, 0.55, 'HT incidence extension x4 (0.55 deg)'),
        (420, 306, 120, 8.1, 'Shoe sole angle jig (8.1 deg)'),
    ]:
        h = w * sin(radians(ang))
        b = w * cos(radians(ang))
        draw_poly(ax, [(0, 0), (b, 0), (b, 10 + h), (0, 10)], x, y, color='#0369a1', fill='#f0f9ff')
        ax.text(x, y - 5.2, f'{label}  rise={h:.3f} mm', fontsize=6.0, color='#0c4a6e')

    # Airfoil sanding gauges
    for x, dat, L, ttl in [
        (20, 'negative/main.dat', 155, 'AG03 Wing (155)'),
        (210, 'polar4/HT.dat', 52, 'HT 3.80 (52)'),
        (310, 'negative/tail.dat', 56, 'Fin root (56)'),
        (410, 'negative/tail.dat', 48, 'Fin tip (48)'),
    ]:
        pts = [(float(p[0]), float(p[1])) for p in (np.loadtxt(HERE / dat, skiprows=1) * L)]
        draw_poly(ax, pts, x, 274, color='#0369a1', fill='#f0f9ff')
        ax.text(x, 260, ttl, fontsize=6.0)

    # Wing assembly plan
    draw_poly(ax, rect_poly(347, 155), 20, 74, color='#334155', fill='#ffffff')
    for h in [4.0, 44.035, 48.035, 145.0]:
        ax.plot([20, 367], [74 + h, 74 + h], color='#64748b', lw=0.4, ls='--')
    for u in [7, 49, 91, 132, 160, 206, 253, 300, 346]:
        ax.plot([20 + u, 20 + u], [74, 229], color='#94a3b8', lw=0.35)
        ax.text(17 + u, 68, str(u), fontsize=5.5)
    ax.text(20, 234, 'Wing panel plan (1:1, LE at bottom, rib stations mm). Mirror for LH panel.', fontsize=6.2)

    # F5 Test Coupons (1:1)
    ax.text(390, 240, 'F5 MANDATORY PRE-CUT TEST COUPONS (included in DXF):', fontsize=6.5, fontweight='bold', color='#0f766e')
    draw_part(ax, 'Coupon_RootRib8mm_A', 392, 222, 'B2 Root 8mm', color='#0f766e', fill='#ccfbf1')
    draw_part(ax, 'Coupon_Rib4mm', 442, 222, 'B2 Rib 4mm', color='#0f766e', fill='#ccfbf1')
    draw_part(ax, 'Coupon_Spar4x7p5', 492, 222, 'B4 Spar 4x7.5', color='#0f766e', fill='#ccfbf1')
    draw_part(ax, 'Coupon_JoinerP2_A', 392, 202, 'P2 Joiner 2mm', color='#0f766e', fill='#ccfbf1')
    draw_part(ax, 'Coupon_M5_Tail', 445, 160, 'M5 Tail Foam Coupon (60x52)', color='#0f766e', fill='#ccfbf1')

    # F5 NON-ENERGIZED CO-PIN INTERFACE GAUGE (1:1 side profile X=-200..130, Z=-38..0, shifted to fit cleanly)
    # Show 1:1 local rail-frame check template (ds=301.22 mm along rail, dh_norm=69.47 mm -> scaled 1:1!)
    # Place along bottom right? No, 301 mm fits horizontally at X=20..360, Y=12..60? No, Y=12..60 only has 48 mm, we need 70 mm!
    # Wait: let's place the 1:1 Co-Pin Interface Gauge cleanly at X=385..575? No, 301 mm > 190 mm!
    # Wait: we can put a dedicated Page 4 for the EXACT 1:1 FULL-SIZE Co-Pin Launcher Interface Gauge (350 x 110 mm) + Boom Spacers!
    # That way the gauge is 100% 1:1 with zero crowding!!
    for j, t in enumerate([0, 62, 120, 154.75]):
        w = 16 - 12 * t / 154.75
        h = 18 - 14 * t / 154.75
        draw_poly(ax, rect_poly(w, h), 392 + j * 44, 120, color='#0369a1', fill='#f0f9ff')
        ax.text(392 + j * 44, 114, f'Boom X{200+t:g}', fontsize=5.5)
    draw_poly(ax, [(0, 0), (65, 0), (0, 90)], 392, 18, color='#0369a1', fill='#f0f9ff')
    ax.text(392, 12.5, 'Fin 90 deg square', fontsize=5.5)
    draw_poly(ax, rect_poly(18, 20), 475, 45, color='#0369a1', fill='#f0f9ff')
    ax.text(475, 39, 'Body 18x20 check', fontsize=5.5)
    draw_scale_bar(ax)
    pdf.savefig(fig)
    fig.savefig(scratch_dir / 'f5_1to1_p3.png', dpi=150)
    plt.close(fig)

    # --- PAGE 4: EXACT 1:1 NON-ENERGIZED CO-PIN LAUNCHER INTERFACE GAUGE ---
    fig, ax = new_a2_page()
    ax.text(20, 398, 'R16-F5  /  1:1 NON-ENERGIZED CO-PIN LAUNCHER INTERFACE GAUGE (PROVISIONAL)  /  A2 (mm)', fontsize=10.5, fontweight='bold', color='#b91c1c')
    ax.text(20, 389, 'Cut from stiff card/scrap plywood to check UN-ENERGIZED school launcher BEFORE cutting flight airframe. DO NOT energize bands with gauge!', fontsize=7, color='#b91c1c')

    # Draw 1:1 aircraft side-view datum rotated by alpha0=-8.1 deg into RAIL frame (rail horizontal along +s, normal upward +h)
    ang = radians(-F5_PARAMS['alpha0_deg'])
    ca, sa = cos(ang), sin(ang)
    def to_rail(x, z):
        # Origin of gauge drawing: hook pin at (175, 175) in A2 mm so entire 526 mm fuselage fits inside border!
        dx, dz = x - (-182.0), z - (-32.0)
        s = dx * ca - dz * sa
        h = dx * sa + dz * ca
        return 175.0 + s, 175.0 + h

    # Draw fuselage side profile in rail frame (1:1!)
    fuse_xz = [(-326, -20), (-312, -26), (200, -26), (200, -6), (-268, -6), (-316, -12), (-326, -16)]
    draw_poly(ax, [to_rail(x, z) for x, z in fuse_xz], color='#1e293b', lw=0.7, fill='#e2e8f0')
    # HookBase & HookREF
    draw_poly(ax, [to_rail(x, z) for x, z in [(-200,-28),(-164,-28),(-164,-26),(-200,-26)]], color='#b91c1c', lw=0.7, fill='#fecaca')
    draw_poly(ax, [to_rail(x, z) for x, z in [(-199,-35),(-165,-35),(-165,-28),(-199,-28)]], color='#b91c1c', lw=0.6, ls='--', fill='#fee2e2')
    # Extended Rear Shoe in rail frame
    shoe_xz = [(110, -5.95 + 18*tan(radians(8.1))), (128, -5.95), (128, 3.226), (110, 2.75)]
    draw_poly(ax, [to_rail(x, z) for x, z in shoe_xz], color='#b91c1c', lw=0.7, fill='#fecaca')
    # Co-pin contact point & rear wheel contact point (1:1!)
    px, py = to_rail(-182.0, -32.0)
    rx, ry = to_rail(126.0, F5_PARAMS['rear_z_mm'])
    ax.plot(px, py, 'ro', ms=5)
    ax.plot(rx, ry, 'bo', ms=5)
    # Dimension lines (exact 1:1!)
    ax.plot([px, rx], [py - 28, py - 28], color='#0f172a', lw=0.6)
    ax.plot([px, px], [py, py - 32], color='#0f172a', lw=0.4, ls=':')
    ax.plot([rx, rx], [ry, py - 32], color='#0f172a', lw=0.4, ls=':')
    ax.text((px + rx) / 2 - 40, py - 34, f'ds_contact = {rx - px:.2f} mm (spec >= 300 mm)', fontsize=7, fontweight='bold')
    ax.plot([rx + 25, rx + 25], [py, ry], color='#0f172a', lw=0.6)
    ax.plot([px, rx + 28], [py, py], color='#0f172a', lw=0.4, ls=':')
    ax.plot([rx, rx + 28], [ry, ry], color='#0f172a', lw=0.4, ls=':')
    ax.text(rx + 29, (py + ry) / 2, f'dh_norm = {ry - py:.2f} mm\n(dh_vert = 72.80 mm <= 75)', fontsize=6.5, fontweight='bold')
    ax.text(px - 22, py + 12, 'Co-Pin (-182, -32)', fontsize=6.5, color='#b91c1c', fontweight='bold')
    ax.text(rx - 28, ry + 12, 'Rear Shoe (126, -5.665)\n@ Y=+/-160', fontsize=6.5, color='#1d4ed8', fontweight='bold')

    # Checklist box on Page 4
    chk = [
        'NON-ENERGIZED PHYSICAL LAUNCHER & HOOK MEASUREMENT SPEC (REQUIRED BEFORE CUTTING):',
        '1. Measure co-pin diameter (phi) & distinguish PIN CENTER vs PIN TOP EDGE vs HOOK CONTACT Z.',
        '   CRITICAL: If phi=8mm center is at Z=-32, pin TOP is at Z=-28 (0 mm gap to HookBase!).',
        '2. Verify actual school hook opening (MUST be aft-opening), slot height, upper-wall constraint,',
        '   overall height, base footprint (<=36x16mm), & real mass (replace 1.0g HookREF estimate).',
        '3. Measure pin release kinematics: drop distance, delay, pivot/flip motion, REBOUND, & sled deck Z.',
        '4. Place 1:1 gauge on UN-ENERGIZED rail: check (-182,-32) + rear rollers (126,+/-160,-5.665).',
        '5. Measure static elastic pull force -> confirm zero-speed a0 <= 10.14 m/s^2 (F_pull <= 0.42 N).',
    ]
    for i, ln in enumerate(chk):
        ax.text(20, 96 - i * 8.0, ln, fontsize=6.3, color='#b91c1c' if i in (0, 2) else '#1e293b')
    draw_scale_bar(ax)
    pdf.savefig(fig)
    fig.savefig(scratch_dir / 'f5_1to1_p4.png', dpi=150)
    plt.close(fig)

print(f"Saved exact 1:1 A2 4-page vector PDF -> {pdf_path}")
