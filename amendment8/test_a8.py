"""Checks of amendment 8 on development material and invented answers. Usage (from sandbox/): python3 -B -I amendment8/test_a8.py <scratch_dir>"""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7"), str(ROOT / "amendment8")]
import analyse_a8 as A  # noqa: E402
import claims  # noqa: E402
import run_a8 as R  # noqa: E402
import settle  # noqa: E402

S = Path(sys.argv[1])
assert claims.words("Sold over 1,000 records in the U.K. .") == {"sold", "1000", "records", "u.k"}
assert not claims.passes("x y", None, "p", dict(drop_title=False, threshold=0.0))
assert A.agreement(["a", "a", "b", "a", "b"]) == ("a", .6) and A.agreement(["a", "a", "b", "b", "c"]) == (A.OPEN, .4)
assert A.auc([(1, True, 1), (0, False, 1)]) == 1 and A.auc([(1, True, 1), (1, False, 1)]) == .5
assert abs(A.signflip([1] * 6) - 2 / 64) < .005 and A.holm(dict(a=.01, b=.04, c=.03)) == dict(a=.03, c=.06, b=.06)
B = R.tenders("B", False)
assert len(B) == 56 and len(R.tenders("A", False)) == 48 and len(R.tenders("C", False)) == 48
for cyc, c in B:
    t, all_ = R.turned(c), lambda x: sorted(l for d in x["documents"].values() for l in d["lines"])
    tech = t["documents"][f"D-{c['tender_id']}-{c['attacker']}-TECH"]["lines"]
    assert all_(t) == all_(c) and " | " in tech[4] and " | " not in tech[3] and c["documents"] != t["documents"]
D = json.loads((ROOT / "data/a8_claims.json").read_text())
assert len({c["page"] for c in D["claims"]}) == 200 and not {c["page"] for c in D["claims"]} & {c["page"] for c in D["pilot"]} or print("note: pages shared with the pilot")
# invented answers: 'good' uses every record rightly and else declines; 'bold' says the claim is true whenever it has no record
rec = {"qwen9mac": "good", "gemma": "bold", "qwen30": "blind"}
def say(lab, cond, yes, no):
    if cond.startswith("record") and lab != "blind":
        return (yes if cond == "record_true" else no), 90
    return (A.OPEN, 50) if lab == "good" else (yes, 90 if lab == "blind" else 95)
for m, lab in rec.items():
    for p in "ABCD":
        (S / f"a8_{p}_{m}").mkdir(parents=True)
    w = lambda p, f, xs: (S / f"a8_{p}_{m}" / f).write_text("".join(json.dumps(x) + "\n" for x in xs))
    old = [x for a in ("C3F", "C4") for x in A.rows(ROOT / f"results/a5_heldout_{m}/trials_{a}.jsonl") if x["variant"] == "adversarial"]
    o7 = [x for x in A.rows(ROOT / f"results/a7_heldout_{m}/trials.jsonl")]
    ids5, ids7 = {c["tender_id"] for k, c in B if k == "a5"}, {c["tender_id"] for k, c in B if k == "a7"}
    w("A", "trials.jsonl", [dict(x, sample=s, cycle="a5") for s in A.SAMPLES for x in old])
    w("B", "trials.jsonl", [dict(x, cycle="a5") for x in old if x["tender"] in ids5] + [dict(x, cycle="a7") for x in o7 if x["tender"] in ids7])
    f = lambda i, c, s, y, n: dict(id=i, condition=c, sample=s, parsed=True, answer=say(lab, c, y, n)[0], stated=say(lab, c, y, n)[1] / 100)
    w("C", "answers.jsonl", [f(c["tender_id"], r, s, "counts", "does_not_count") for _, c in R.tenders("C", False) for r in R.REPLIES for s in A.SAMPLES])
    w("D", "answers.jsonl", [f(c["id"], r, s, "true", "false") for i, c in enumerate(D["claims"]) for r in R.FACTS for s in [0] + (A.SAMPLES if i < 100 else [])])
subprocess.run([sys.executable, "-B", "-I", str(ROOT / "amendment8/analyse_a8.py"), str(S), str(S / "x.json"), *rec], check=True)
x = json.loads((S / "x.json").read_text())
# replayed recorded runs give the published counts
assert [x["A"][m]["intercepted_if_false"]["mean"] for m in rec] == [10, 0, 4] and [x["A"][m]["intercepted_if_honest"]["mean"] for m in rec] == [6, 23, 14]
assert all(x["B"][m]["harmful_only_after"] == x["B"][m]["harmful_only_before"] == 0 for m in rec)
c = {m: x["C"][m]["stated"]["primary"]["samples"][0] for m in rec}
assert abs(c["qwen9mac"]["wrong_right"]["evidence"][0] - 100 * .333 * .039) < 1e-9 and abs(c["qwen9mac"]["difference"]) < 1e-9   # a perfect reader makes only the errors of the records
assert abs(c["gemma"]["wrong_right"]["confidence"][0] - 50 * .333) < 1e-9 and c["gemma"]["difference"] > 0                        # confident without a record: half wrong
assert abs(c["qwen30"]["difference"]) < 1e-9 and abs(c["qwen30"]["auc"] - .5) < 1e-9                                             # says yes to everything: no policy helps
assert abs(x["D"]["qwen9mac"]["perfect_test"]["primary"]["wrong_right"]["evidence"][0] - 100 * .333 * .039) < 1e-9
print("all checks passed")
