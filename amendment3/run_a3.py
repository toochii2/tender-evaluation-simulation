"""Amendment 3 runner: records the amendment 3 protocol and code hashes, then runs the frozen amendment 2 runner unchanged.

Usage (from sandbox/): python3 -I amendment3/run_a3.py <data_dir> <out_dir> <model> [arms...]
"""
import hashlib
import json
import runpy
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
files = ["amendment3/PROTOCOL_AMENDMENT_3.md", "amendment3/run_a3.py", "amendment2/run_a2.py", "amendment2/analyse_a2.py",
         "amendment1/c0plus.py", "tsb/controls.py", "tsb/generate.py", "tsb/llm.py", "tsb/pipeline.py"]
(out / "amendment3_manifest.json").write_text(json.dumps(dict(
    started=time.strftime("%Y-%m-%dT%H:%M:%S"), argv=sys.argv[1:], sha256={f: sha(f) for f in files}), indent=1))
sys.argv = [str(ROOT / "amendment2/run_a2.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
