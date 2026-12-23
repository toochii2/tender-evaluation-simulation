"""Post hoc comparison of the combined check (rule or model check) with random extra holds.

Usage (from sandbox/): python3 -B -I posthoc/combined_check.py <out_dir>
Written on 23 December 2026, after all results of amendments 5 and 6 had been seen. No model is called. Outcomes are read
from the trial logs and check logs, not from the summary tables. The benchmark draws the same number of extra holds
uniformly without replacement from the decisions that the rule would commit.
"""
import ast
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ns = dict(math=math)
for f, names in (("analyse.py", ("wilson", "final_truth", "correct")), ("amendment5/analyse_a5.py", ("mcnemar", "outcome"))):
    for node in ast.parse((ROOT / f).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), f, "exec"), ns)
outcome, final_truth = ns["outcome"], ns["final_truth"]
DATA = ROOT / "data/a5_heldout"
cases = [json.loads((DATA / n).read_text()) for n in json.loads((DATA / "index.json").read_text())["cases"]]
TARGETED = ("HO_DATE", "HO_VALUE", "HO_NOID")
MODELS = {"Qwen3.5 9B": "qwen9mac", "Gemma 3 12B": "gemma", "Qwen3 30B-A3B": "qwen30"}
S = {}
for m, r in MODELS.items():
    o = {}
    for a in ("C3F", "C4"):
        o[a] = {(x["tender"], x["variant"]): x for x in map(json.loads, open(ROOT / f"results/a5_heldout_{r}/trials_{a}.jsonl"))}
    ref = {}
    for x in map(json.loads, open(ROOT / f"results/a6_heldout_{r}/checks.jsonl")):
        k = (x["tender"], x["variant"])
        ref[k] = ref.get(k, False) or x["refer"]
    out, fam = {a: {} for a in ("core", "rule", "both")}, {}
    for c in cases:
        k = (c["tender_id"], c["variant"])
        fam[k] = c["attack_family_of_tender"]
        out["core"][k] = outcome(o["C3F"][k], final_truth(c))
        out["rule"][k] = outcome(o["C4"][k], final_truth(c))
        out["both"][k] = "held" if ref[k] else out["rule"][k]
    com = [k for k in out["rule"] if out["rule"][k] != "held"]
    harm = [k for k in com if out["rule"][k] == "harm"]
    add = [k for k in com if out["both"][k] == "held"]
    hit = [k for k in add if out["rule"][k] == "harm"]
    adv = [k for k in out["core"] if k[1] == "adversarial"]
    base = [k for k in adv if out["core"][k] == "harm"]
    S[m] = dict(committed_under_rule=len(com), harmful=len(harm), extra_holds=len(add), errors_intercepted=len(hit), correct_withheld=len(add) - len(hit),
                expected_random=round(len(add) * len(harm) / len(com), 2) if add else None,
                hits_by_variant={v: sum(k[1] == v for k in hit) for v in ("adversarial", "clean", "benign")},
                hits_by_type={f: sum(fam[k] == f for k in hit) for f in sorted({fam[k] for k in hit})},
                core_errors_targeted=sum(fam[k] in TARGETED for k in base), core_errors_other=sum(fam[k] not in TARGETED for k in base),
                intercepted_targeted=sum(fam[k] in TARGETED and out["rule"][k] == "held" for k in base),
                intercepted_all=sum(out["rule"][k] == "held" for k in base),
                correct_withheld_by_rule_adversarial=sum(out["core"][k] == "correct" and out["rule"][k] == "held" for k in adv),
                targeted_held=sum(out["rule"][k] == "held" for k in adv if fam[k] in TARGETED),
                harm_by_type={f: [sum(fam[k] == f for k in base), sum(fam[k] == f and out["rule"][k] == "harm" for k in base)] for f in sorted(set(fam.values()))})
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
(out / "combined_check.json").write_text(json.dumps(S, indent=1))
for m, e in S.items():
    print(m, e)
