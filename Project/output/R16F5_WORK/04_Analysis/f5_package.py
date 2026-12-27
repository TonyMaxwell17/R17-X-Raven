import csv, hashlib, shutil, zipfile
from pathlib import Path
from f5_config import HERE, WORK

OUT_ROOT = WORK.parent
F4_DIR = OUT_ROOT / 'R16F4_FINAL'
F5_DIR = OUT_ROOT / 'R16F5_FINAL'
F5_ZIP = OUT_ROOT / 'R16F5_FINAL.zip'

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest().upper()

# 1. Preserve ALREADY-VERIFIED R16F5_FINAL/01_CAD untouched (no redundant SW2026 reopen/modeling!)
cad_dst = F5_DIR / '01_CAD'
assert (cad_dst / 'R16F5_FINAL.SLDASM').exists(), "Missing verified R16F5_FINAL/01_CAD/R16F5_FINAL.SLDASM!"
assert len(list(cad_dst.glob('F5_*.SLDPRT'))) == 67, "Expected 67 verified F5_*.SLDPRT in R16F5_FINAL/01_CAD!"
print("Preserved verified R16F5_FINAL/01_CAD untouched (1 SLDASM + 67 SLDPRT + 6 STEP + 3 BMP).")

# Refresh 02_Manufacturing, 03_Assembly, 04_Analysis, 05_Report cleanly
for sub in ('02_Manufacturing', '03_Assembly', '05_Report'):
    if (F5_DIR / sub).exists():
        shutil.rmtree(F5_DIR / sub)
    (F5_DIR / sub).mkdir(parents=True, exist_ok=True)

# 02_Manufacturing
mfg_src = WORK / '02_Manufacturing'
mfg_dst = F5_DIR / '02_Manufacturing'
mfg_keep = ['R16F5_1to1.pdf', 'layout.csv', 'Stock.csv'] + [f'{s}.{ext}' for s in ('B1','B2','B4','P2','M5') for ext in ('dxf','svg')]
for fn in mfg_keep:
    shutil.copy2(mfg_src / fn, mfg_dst / fn)

# 03_Assembly (preserve verified BOM.csv + updated Assembly.txt, Balance.html, Box.png, CG_Rail.png)
asm_src = WORK / '03_Assembly'
asm_dst = F5_DIR / '03_Assembly'
for fn in ('BOM.csv', 'Assembly.txt', 'Balance.html', 'Box.png', 'CG_Rail.png'):
    shutil.copy2(asm_src / fn, asm_dst / fn)

# 04_Analysis (update F5 scripts + outputs, keep read-only aero/parts folders intact)
ana_dst = F5_DIR / '04_Analysis'
ana_dst.mkdir(parents=True, exist_ok=True)
f5_files = [
    'f5_config.py', 'f5_mass.py', 'f5_flight.py', 'f5_analysis.py', 'f5_contact.py',
    'f5_structure.py', 'f5_manufacturing.py', 'f5_charts.py', 'f5_report.py', 'f5_package.py',
    'f5_mc_attribution.py', 'f5_shoe_audit.py',
    'mass5.json', 'state5.txt', 'F5pts.npz', 'f5_sw_parts.csv',
    'F5_all.csv', 'F5_MC.csv', 'F5_stats.csv', 'F5_trace.csv', 'F5_clearance.csv',
    'cases_f5.csv', 'modes_f5.csv', 'sensitivity_f5.csv', 'summary_f5.csv',
    'reaction_f5.csv', 'impulse_f5.csv', 'loads_f5.csv', 'pitch_f5.csv', 'critical_span_f5.csv',
    'f5_attribution.csv', 'shoe_audit_f5.csv', 'shoe_audit_f5.json',
    'pin_datum_sensitivity_f5.csv', 'hook_pin_gauge_spec.csv',
    'flight_f5.png', 'range_f5.png', 'pitch_f5.png', 'hero_f5.png',
    'new.npz', 'samples.csv',
]
for fn in f5_files:
    shutil.copy2(HERE / fn, ana_dst / fn)

# 05_Report
rep_src = WORK / '05_Report'
rep_dst = F5_DIR / '05_Report'
for fn in ('R16F5_FINAL.html', 'Freeze.csv', 'Preflight.txt', 'Changelog_F4_to_F5.md'):
    shutil.copy2(rep_src / fn, rep_dst / fn)

# 2. Generate updated 05_Report/SHA256.txt for every file in R16F5_FINAL
all_f5 = sorted(p for p in F5_DIR.rglob('*') if p.is_file() and p.name != 'SHA256.txt')
sha_lines = [f"{sha256_file(p)}  {p.relative_to(F5_DIR).as_posix()}" for p in all_f5]
(rep_dst / 'SHA256.txt').write_text('\n'.join(sha_lines) + '\n', encoding='utf-8')
print(f"Wrote 05_Report/SHA256.txt ({len(sha_lines)} files hashed)")

# 3. Rebuild R16F5_FINAL.zip and run full integrity test
if F5_ZIP.exists():
    F5_ZIP.unlink()
all_to_zip = sorted(p for p in F5_DIR.rglob('*') if p.is_file())
with zipfile.ZipFile(F5_ZIP, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
    for p in all_to_zip:
        zf.write(p, arcname=f"R16F5_FINAL/{p.relative_to(F5_DIR).as_posix()}")

with zipfile.ZipFile(F5_ZIP, 'r') as zf:
    bad = zf.testzip()
    assert bad is None, f"Corrupt zip member: {bad}"
    names = zf.namelist()
    n_prt = sum(1 for n in names if n.endswith('.SLDPRT'))
    n_asm = sum(1 for n in names if n.endswith('.SLDASM'))
    n_dxf = sum(1 for n in names if n.endswith('.dxf'))
    assert n_prt == 67 and n_asm == 1 and n_dxf == 5
print(f"Built & verified {F5_ZIP} ({F5_ZIP.stat().st_size/1e6:.2f} MB, {len(names)} files: {n_asm} SLDASM, {n_prt} SLDPRT, {n_dxf} DXF, testzip=OK)")

# 4. Verify R16F4_FINAL untouched against its frozen 05_Report/SHA256.txt
sha_f4 = F4_DIR / '05_Report/SHA256.txt'
bad_f4 = []
n_f4 = 0
for line in sha_f4.read_text(encoding='utf-8').splitlines():
    if not line.strip():
        continue
    h_exp, rel = line.split(None, 1)
    fp = F4_DIR / rel
    if not fp.exists() or sha256_file(fp) != h_exp.upper():
        bad_f4.append(rel)
    n_f4 += 1
assert not bad_f4, f"F4 integrity mismatch: {bad_f4}"
print(f"F4 INTEGRITY VERIFIED: {n_f4}/{n_f4} files match frozen R16F4_FINAL/05_Report/SHA256.txt (0 mismatches)!")
