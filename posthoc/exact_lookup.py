"""Expected counts of the simulated lookup at full precision. Usage (from sandbox/): python3 -B -I posthoc/exact_lookup.py <out_dir>

Written on 23 December 2026, after all results had been seen. The recorded analysis (results/a6_analysis) stores the expected
counts to two decimals, so a table with one decimal would round them twice. This script computes the same counts again with the
same frozen functions, checks that they agree with the recorded ones, and stores them unrounded. No model is called and no
recorded file is changed.
"""
import json
import runpy
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main(out):
    argv = sys.argv
    with tempfile.TemporaryDirectory() as d:  # loads cases, logs and outcomes exactly as in the earlier re-analysis
        sys.argv = ["reanalysis.py", d]
        g = runpy.run_path(str(ROOT / "posthoc/reanalysis.py"), run_name="__main__")
    sys.argv = argv
    c5, cases, logs, O, T = (g[k] for k in ("c5", "cases", "logs", "O", "T"))
    recorded = json.loads((ROOT / "results/a6_analysis/summary_a6.json").read_text())
    wrong = {f"{w:.4f}": w for w in (0, .05, .1, .2, recorded["anchors"]["wrong"])}
    cover = {f"{c:.4f}": c for c in [i / 10 for i in range(11)] + [recorded["anchors"]["by_id"], recorded["anchors"]["by_name"]]}
    s = {}
    for m in g["MODELS"]:
        s[m] = {}
        for key, old in recorded["models"][m]["c5"].items():
            rule, c, w = key.split("/")
            e = {}
            for v in ("adversarial", "clean", "benign"):
                o = {t: O[m]["C4"][(t, v)] for t in T}
                h = {t: 1.0 if o[t] == "held" else c5.tender_hold(cases[(t, v)], cases[(t, "clean")], logs[m]["C4"][(t, v)]["decision"],
                                                                   cover[c], wrong[w], rule, False) for t in T}
                e[v] = dict(harm=sum(1 - h[t] for t in T if o[t] == "harm"), held=sum(h.values()))
                for x in e[v]:
                    assert abs(e[v][x] - old[v][x]) < .0051, (m, key, v, x, e[v][x], old[v][x])
            s[m][key] = e
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "exact_lookup.json").write_text(json.dumps(s, indent=1) + "\n")
    diff = [(m, k, v, x, s[m][k][v][x], recorded["models"][m]["c5"][k][v][x]) for m in s for k in s[m] for v in s[m][k] for x in s[m][k][v]
            if f"{s[m][k][v][x]:.1f}" != f"{recorded['models'][m]['c5'][k][v][x]:.1f}"]
    print(sum(len(z) for z in s.values()), "settings agree with the recorded values; one-decimal display differs in", len(diff))
    for z in diff:
        print(" ", *z)


if __name__ == "__main__":
    main(sys.argv[1])
