"""Check the engineering snapshot with Python 3.8+ from any directory."""
from hashlib import sha256
from pathlib import Path
import sys

root = Path(__file__).resolve().parent
manifest = root / "ARCHIVE.sha256"
errors = []
lines = manifest.read_text(encoding="utf-8").splitlines()
for line in lines:
    digest, name = line.split("  ", 1)
    path = root / name
    if not path.is_file():
        errors.append("Missing " + name)
    elif sha256(path.read_bytes()).hexdigest() != digest:
        errors.append("Modified " + name)
for message in errors:
    print(message, file=sys.stderr)
print(f"{len(lines)} listed files checked, {len(errors)} discrepancies")
sys.exit(int(bool(errors)))
