"""Post hoc: second 95% interval for the primary comparison of cycle 4 (manuscript Table 9).
Usage (from sandbox/): python3 -B posthoc/fixed_intervals.py <out_file.json>

Written on 24 December 2026, after all results had been seen. No model is called and no recorded file is changed. The planned interval
sets the matched volume again in each sample. This one resamples the 48 tenders within type with their differences fixed, as the
sign-flip test and the intervals of amendment 8 do. The differences come from the functions of posthoc/paired_and_policies.py.
"""
import json
import random
import runpy
import sys
import tempfile
from pathlib import Path

out = Path(sys.argv[1]).resolve()
script = Path(__file__).resolve().parent / "paired_and_policies.py"
with tempfile.TemporaryDirectory() as tmp:
    sys.argv = [str(script), tmp]
    g = runpy.run_path(str(script))
P, res = g["P"], {}
for m, r in g["MODELS"].items():
    ans = {(x["tender"], x["condition"]): x for x in g["load"](f"results/a7_heldout_{r}/settle.jsonl") if x["wording"] == "guided"}
    res[m] = {}
    for conf in ("stated", "probability"):
        _, d, _ = g["compare"](list(g["atoms"](ans, P, g["MIX"]["primary"], conf)), P)
        by = [[x for t, x in zip(P, d) if g["TYPE"][t] == ty] for ty in ("CORRECTION", "REPEAT")]
        rng = random.Random(20261224)
        b = sorted(100 * sum(sum(rng.choices(v, k=len(v))) for v in by) / len(d) for _ in range(20000))
        res[m][conf] = dict(tenders=len(d), difference=100 * sum(d) / len(d), interval=[b[499], b[19499]])
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps(res, indent=1))
print(json.dumps(res))
