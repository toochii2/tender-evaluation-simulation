"""Check the frozen files against the SHA-256 values recorded in the amendment 3 protocol. Usage (from sandbox/): python -X utf8 -I amendment3/check_hashes.py"""
import hashlib
import re
from pathlib import Path

root = Path(__file__).resolve().parent.parent
rows = re.findall(r"\| (\S+\.py) \| ([0-9a-f]{64}) \|", (root / "amendment3/PROTOCOL_AMENDMENT_3.md").read_text(encoding="utf-8"))
ok = True
for f, h in rows:
    good = hashlib.sha256((root / f).read_bytes()).hexdigest() == h
    ok &= good
    print(("PASS " if good else "FAIL ") + f)
print("All frozen files match." if ok and rows else "Mismatch: stop.")
