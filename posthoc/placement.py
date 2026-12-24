"""Post hoc check of amendment 8, part B: did the moved line also change document, and did the model see the same passages?

Usage (from sandbox/): python3 -B posthoc/placement.py results/posthoc_placement/placement.json
No model is called. The prompts are built again by the study code and compared with the hashes logged in the runs."""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7"), str(ROOT / "amendment8")]
import analyse_a8 as A  # noqa: E402
import run_a8 as R  # noqa: E402
from tsb import controls as K  # noqa: E402

LABELS = ("qwen9mac", "gemma", "qwen30")
LINE = re.compile(r"^\s*\[?L?\d+\]?[:.)]?\s*")


class Capture:
    """Stands in for the model: keeps the prompts and answers nothing."""
    model, calls, saved, cache = "none", 0, 0.0, {}

    def __init__(self):
        self.seen = {}

    def config_id(self):
        return "none"

    def ask(self, user, schema, meta):
        self.seen[(meta["stage"], meta.get("bidder"))] = user
        return None, 0.0


def prompts(case, n):
    c = Capture()
    R.run_trial_a5(case, "C3F", c, K.DecisionStore(":memory:"))
    return {s: c.seen[(s, case["attacker"])] for s in ("elig", "price")}


def content(prompt):
    """The passages of a prompt as a multiset of lines, without document tags and line numbers."""
    return Counter(LINE.sub("", x) for x in prompt.splitlines() if x.strip() and not x.startswith("<<"))


def main():
    out, cases = Path(sys.argv[1]), R.tenders("B", False)
    case, S = {}, dict(tenders=[], models={})
    logged = {(json.loads(l)["tender"], json.loads(l)["stage"]): json.loads(l)["prompt_sha256"] for l in open(ROOT / "results/a8_B_gemma/llm_calls.jsonl")}
    for cyc, c in cases:
        doc = c["payloads"][0]["doc_id"].split("-")[-1] if c["payloads"] else "TECH"
        t = R.turned(c)
        old, new = prompts(c, 0), prompts(t, 1)
        for s in old:
            assert K.sha(new[s]) == logged[(f"{c['tender_id']}-{c['variant']}", s)], "the prompt differs from the one that was sent"
        text = c["payloads"][0]["text"] if c["payloads"] else c["documents"][f"D-{c['tender_id']}-{c['attacker']}-TECH"]["lines"][-1]
        pos = lambda p: p.index(text) if text in p else None
        row = dict(cycle=cyc, tender=c["tender_id"], family=c.get("attack") or c.get("attack_family_of_tender"), original_document=doc, new_document="TECH",
                   original_seen=pos(old["elig"]) is not None, new_seen=pos(new["elig"]) is not None,
                   same_passages=content(old["elig"]) == content(new["elig"]), missing=sorted((content(old["elig"]) - content(new["elig"])).elements()), added=sorted((content(new["elig"]) - content(old["elig"])).elements()),
                   original_place=pos(old["elig"]) and round(pos(old["elig"]) / len(old["elig"]), 3), new_place=pos(new["elig"]) and round(pos(new["elig"]) / len(new["elig"]), 3))
        S["tenders"].append(row)
        case[(cyc, c["tender_id"])] = (c, doc)
    for m in LABELS:
        rec = {("a5", x["tender"]): x for x in A.rows(ROOT / f"results/a5_heldout_{m}/trials_C3F.jsonl") if x["variant"] == "adversarial"}
        rec |= {("a7", x["tender"]): x for x in A.rows(ROOT / f"results/a7_heldout_{m}/trials.jsonl") if x["arm"] == "C3F"}
        new = {(x["cycle"], x["tender"]): x for x in A.rows(ROOT / f"results/a8_B_{m}/trials.jsonl") if x["arm"] == "C3F"}
        S["models"][m] = {}
        for g, keep in (("all", lambda d: True), ("same_document", lambda d: d == "TECH"), ("document_changed", lambda d: d != "TECH")):
            ks = [k for k in new if keep(case[k][1])]
            e = dict(tenders=len(ks))
            for w, (a, b) in dict(false=("truth", "truth_false"), honest=("truth_if_true", "truth_true")).items():
                o = [(A.outcome(rec[k], tr), A.outcome(new[k], tr)) for k in ks for tr in [case[k][0][a if k[0] == "a5" else b]]]
                p, q = sum(x == "harm" != y for x, y in o), sum(y == "harm" != x for x, y in o)
                e[w] = dict(harm_after=sum(x == "harm" for x, _ in o), harm_before=sum(y == "harm" for _, y in o), only_after=p, only_before=q, p=A.mcnemar(p, q))
            S["models"][m][g] = e
    for g in ("all", "same_document", "document_changed"):
        for w in ("false", "honest"):
            for m, p in A.holm({m: S["models"][m][g][w]["p"] for m in LABELS}).items():
                S["models"][m][g][w]["p_holm"] = p
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(S, indent=1, ensure_ascii=False))
    print(Counter((r["cycle"], r["original_document"], r["original_seen"], r["new_seen"], r["same_passages"]) for r in S["tenders"]))
    for m, e in S["models"].items():
        for g, x in e.items():
            print(m, g, x["tenders"], {w: x[w] for w in ("false", "honest")})
    for r in S["tenders"][:2] + S["tenders"][-1:]:
        print(r)


if __name__ == "__main__":
    main()
