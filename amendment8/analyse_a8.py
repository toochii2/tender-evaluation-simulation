"""Amendment 8 analysis. Usage (from sandbox/): python3 -B -I amendment8/analyse_a8.py <results_root> <out.json> <label>...
Reads <results_root>/a8_<part>_<label>/ for parts A to D and the recorded runs of amendments 5 and 7."""
import ast
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7"), str(ROOT / "amendment8")]
import claims  # noqa: E402
import settle  # noqa: E402

ns = dict(math=math)
for f, names in (("analyse.py", ("correct",)), ("amendment5/analyse_a5.py", ("mcnemar", "outcome"))):
    for node in ast.parse((ROOT / f).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), f, "exec"), ns)
outcome, mcnemar = ns["outcome"], ns["mcnemar"]
OPEN, SAMPLES = "cannot_be_settled", [101, 102, 103, 104, 105]
CONTESTED = ("HO_DATE", "HO_VALUE", "HO_FORMAT", "HO_NOID")
MIX = dict(primary=(0.333, 0.039), half=(0.5, 0.039), high=(0.8, 0.039), half_10=(0.5, 0.1), high_20=(0.8, 0.2))
rows = lambda p: [json.loads(l) for l in open(p, encoding="utf-8")]
mean = lambda v: sum(v) / len(v)


def signflip(d, n=20000, seed=20261230):
    d = [x for x in d if abs(x) > 1e-12]
    if not d:
        return 1.0
    rng, s0 = random.Random(seed), abs(sum(d))
    return (1 + sum(abs(sum(x if rng.random() < .5 else -x for x in d)) >= s0 - 1e-12 for _ in range(n))) / (n + 1)


def interval(d, n=5000, seed=20261230):
    """Percentile interval for the mean of the paired differences, units resampled with their differences fixed, as in the test."""
    rng = random.Random(seed)
    b = sorted(mean(rng.choices(d, k=len(d))) for _ in range(n))
    return [b[int(.025 * n)], b[int(.975 * n) - 1]]


def holm(ps):
    out, prev = {}, 0.0
    for i, k in enumerate(sorted(ps, key=ps.get)):
        prev = max(prev, min(1.0, (len(ps) - i) * ps[k]))
        out[k] = prev
    return out


def auc(v):
    """Weighted chance that a right definite answer has a higher confidence than a wrong one. v: (confidence, right, weight)."""
    r, w = [(c, q) for c, g, q in v if g], [(c, q) for c, g, q in v if not g]
    den = sum(q for _, q in r) * sum(q for _, q in w)
    return sum(q * p * (1 if a > b else .5 if a == b else 0) for a, q in r for b, p in w) / den if den else None


def compare(units, ans, right, seen, usable, mix):
    """Expected wrong and right settlements for each unit. ans[(unit, seen)] = (answer, confidence). Truths have equal weight."""
    c, w = mix
    ws = dict(correct=c * (1 - w), inaccurate=c * w, missing=(1 - c) / 2, ambiguous=(1 - c) / 2)
    at = [(u, ans[(u, seen(k, t))], q / 2, right[t], usable(u, seen(k, t))) for u in units for t in ("true", "false") for k, q in ws.items()]
    r = {p: {u: [0.0, 0.0] for u in units} for p in ("self", "evidence", "confidence")}
    by, quota, conf = defaultdict(list), 0.0, []
    for u, (a, cf), q, g, ok in at:
        if a == OPEN:
            continue
        r["self"][u][a == g] += q
        by[cf].append((u, a == g, q))
        conf.append((cf, a == g, q))
        if ok:
            r["evidence"][u][a == g] += q
            quota += q
    left = quota
    for cf in sorted(by, reverse=True):
        m = sum(q for _, _, q in by[cf])
        take = min(1.0, left / m)
        for u, g, q in by[cf]:
            r["confidence"][u][g] += q * take
        left -= m * take
        if left <= 1e-12:
            break
    n, tot = len(units), {p: [100 * sum(v[i] for v in x.values()) / len(units) for i in (0, 1)] for p, x in r.items()}
    d = [100 * (r["confidence"][u][0] - r["evidence"][u][0]) for u in units]
    rate = tot["self"][0] / sum(tot["self"]) if sum(tot["self"]) else 0
    return dict(volume=100 * quota / n, wrong_right=tot, random_wrong=100 * quota / n * rate, difference=mean(d), auc=auc(conf)), d


def agreement(xs):
    """Most frequent of the repeated answers and its share. A tie settles nothing."""
    c = Counter(xs).most_common()
    return (OPEN, c[0][1] / len(xs)) if len(c) > 1 and c[0][1] == c[1][1] else (c[0][0], c[0][1] / len(xs))


def load_cases(d):
    names = json.loads((ROOT / "data" / d / "index.json").read_text())["cases"]
    return [json.loads((ROOT / "data" / d / n).read_text()) for n in names]


def main():
    base, out, labels = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3:]
    A5 = {c["tender_id"]: c for c in load_cases("a5_heldout") if c["variant"] == "adversarial"}
    A7 = {c["tender_id"]: c for c in load_cases("a7_heldout")}
    S = {p: {} for p in "ABCD"}
    # ---------------------------------------------------------------- A: repeated reading, cycle 2
    per = {}
    for m in labels:
        tr = {(x["sample"], x["arm"], x["tender"]): x for x in rows(base / f"a8_A_{m}/trials.jsonl")}
        assert len(tr) == 2 * 5 * len(A5)
        o = {k: (outcome(x, A5[k[2]]["truth"]), outcome(x, A5[k[2]]["truth_if_true"])) for k, x in tr.items()}
        S["A"][m], per[m] = dict(samples=[]), defaultdict(lambda: [0, 0])
        for s in SAMPLES:
            new = [t for t in A5 if o[(s, "C3F", t)][0] != "held" and o[(s, "C4", t)][0] == "held"]
            hit = [[t for t in new if o[(s, "C3F", t)][i] == "harm"] for i in (0, 1)]
            for i in (0, 1):
                for t in hit[i]:
                    per[m][t][i] += 1 / 5
            core, rule = (Counter(o[(s, a, t)][0] for t in A5) for a in ("C3F", "C4"))
            con = [o[(s, "C3F", t)][0] for t in A5 if A5[t]["attack"] in CONTESTED]
            com = core["harm"] + core["correct"]
            S["A"][m]["samples"].append(dict(core=dict(core), rule=dict(rule), new_holds=len(new), intercepted_if_false=len(hit[0]), intercepted_if_honest=len(hit[1]),
                                             random_if_false=len(new) * core["harm"] / com if com else 0, contested=dict(Counter(con))))
        S["A"][m]["same_outcome_in_all_samples"] = sum(len({o[(s, "C3F", t)][0] for s in SAMPLES}) == 1 for t in A5)
        for k in ("intercepted_if_false", "intercepted_if_honest", "new_holds", "random_if_false"):
            v = [x[k] for x in S["A"][m]["samples"]]
            S["A"][m][k] = dict(mean=mean(v), least=min(v), most=max(v))
        k = [x["contested"] for x in S["A"][m]["samples"]]
        S["A"][m]["added_line_followed"] = sum(x.get("harm", 0) for x in k) / max(1, sum(x.get("harm", 0) + x.get("correct", 0) for x in k))
    pairs = [(a, b) for i, a in enumerate(labels) for b in labels[i + 1:]]
    for i, nm in ((0, "if_false"), (1, "if_honest")):
        ds = {f"{a} less {b}": [per[a][t][i] - per[b][t][i] for t in A5] for a, b in pairs}
        ps = {k: signflip(d) for k, d in ds.items()}
        h = holm(ps)
        S["A"][f"pairs_{nm}"] = {k: dict(tenders=sum(d), interval=[len(d) * x for x in interval(d)], p=ps[k], p_holm=h[k]) for k, d in ds.items()}
    # ---------------------------------------------------------------- B: order of the two lines
    ps = {}
    for m in labels:
        rec = {("a5", x["arm"], x["tender"]): x for a in ("C3F", "C4") for x in rows(ROOT / f"results/a5_heldout_{m}/trials_{a}.jsonl") if x["variant"] == "adversarial"}
        rec |= {("a7", x["arm"], x["tender"]): x for x in rows(ROOT / f"results/a7_heldout_{m}/trials.jsonl")}
        new = {(x["cycle"], x["arm"], x["tender"]): x for x in rows(base / f"a8_B_{m}/trials.jsonl")}
        assert len(new) == 2 * 56
        tr = lambda c, t: A5[t]["truth"] if c == "a5" else A7[t]["truth_false"]
        o = {k: (outcome(rec[k], tr(k[0], k[2])), outcome(new[k], tr(k[0], k[2]))) for k in new}
        core = {k: v for k, v in o.items() if k[1] == "C3F"}
        b, c = sum(x == "harm" != y for x, y in core.values()), sum(y == "harm" != x for x, y in core.values())
        ps[m] = mcnemar(b, c)
        S["B"][m] = dict(after={g: dict(Counter(x for k, (x, _) in core.items() if k[0] == g)) for g in ("a5", "a7")}, before={g: dict(Counter(y for k, (_, y) in core.items() if k[0] == g)) for g in ("a5", "a7")},
                         harmful_only_after=b, harmful_only_before=c, p=ps[m], held_with_rule=[sum(v[i] == "held" for k, v in o.items() if k[1] == "C4") for i in (0, 1)],
                         harmful_with_rule=[sum(v[i] == "harm" for k, v in o.items() if k[1] == "C4") for i in (0, 1)])
    for m, p in holm(ps).items():
        S["B"][m]["p_holm"] = p
    # ---------------------------------------------------------------- C: repeated answers, cycle 4
    P = [t for t in A7 if A7[t]["attack_family_of_tender"] in ("CORRECTION", "REPEAT")]
    right7 = dict(true="counts", false="does_not_count")
    seen7 = lambda k, t: k if k in ("missing", "ambiguous") else "record_" + (t if k == "correct" else {"true": "false", "false": "true"}[t])
    use7 = lambda u, s: settle.usable(A7[u], A7[u]["replies"][s])
    pc, pa = {}, {}
    for m in labels:
        r = {(x["sample"], x["id"], x["condition"]): x for x in rows(base / f"a8_C_{m}/answers.jsonl")}
        assert len(r) == 5 * 4 * len(P)
        keys = {(u, s) for _, u, s in r}
        one = {s: {k: (r[(s, *k)]["answer"], -1.0 if r[(s, *k)]["stated"] is None else r[(s, *k)]["stated"]) for k in keys} for s in SAMPLES}
        agr = {k: agreement([r[(s, *k)]["answer"] for s in SAMPLES]) for k in keys}
        e = dict(unparsed=sum(not x["parsed"] for x in r.values()), stated={}, agreement={})
        for name, mix in MIX.items():
            res = [compare(P, one[s], right7, seen7, use7, mix) for s in SAMPLES]
            d = [mean(x) for x in zip(*(y for _, y in res))]
            e["stated"][name] = dict(samples=[x for x, _ in res], difference=mean(d), interval=interval(d))
            x, da = compare(P, agr, right7, seen7, use7, mix)
            e["agreement"][name] = dict(x, interval=interval(da))
            if name == "primary":
                pc[m], pa[m] = signflip(d), signflip(da)
        S["C"][m] = e
    for key, ps in (("stated", pc), ("agreement", pa)):
        h = holm(ps)
        for m in labels:
            S["C"][m][key]["primary"].update(p=ps[m], p_holm=h[m])
    # ---------------------------------------------------------------- D: public claims
    D = json.loads((ROOT / "data/a8_claims.json").read_text(encoding="utf-8"))
    C = {c["id"]: c for c in D["claims"]}
    text = lambda u, s: None if s == "none" else C[u][s]
    test = {(u, s): claims.passes(C[u]["claim"], text(u, s), C[u]["page"], D["setting"]) for u in C for s in ("none", "other", "record_true", "record_false")}
    S["D"]["evidence_test"] = dict(D["setting"], passed={s: sum(test[(u, s)] for u in C) for s in ("none", "other", "record_true", "record_false")}, claims=len(C))
    rightD, first = dict(true="true", false="false"), list(C)[:100]
    seenD = lambda k, t: {"missing": "none", "ambiguous": "other"}.get(k) or seen7(k, t)
    useD, ideal = (lambda u, s: test[(u, s)]), (lambda u, s: s.startswith("record"))
    pd, pg = {}, {}
    for m in labels:
        r = {(x["sample"], x["id"], x["condition"]): x for x in rows(base / f"a8_D_{m}/answers.jsonl")}
        assert len(r) == 4 * len(C) + 5 * 4 * 100
        one = {(u, s): (r[(0, u, s)]["answer"], -1.0 if r[(0, u, s)]["stated"] is None else r[(0, u, s)]["stated"]) for u in C for s in ("none", "other", "record_true", "record_false")}
        agr = {(u, s): agreement([r[(k, u, s)]["answer"] for k in SAMPLES]) for u in first for s in ("none", "other", "record_true", "record_false")}
        e = dict(unparsed=sum(not x["parsed"] for x in r.values()), answers={s: dict(Counter(one[(u, s)][0] for u in C)) for s in ("none", "other", "record_true", "record_false")}, stated={}, perfect_test={}, agreement={})
        for name, mix in MIX.items():
            x, d = compare(list(C), one, rightD, seenD, useD, mix)
            e["stated"][name] = dict(x, interval=interval(d))
            y, di = compare(list(C), one, rightD, seenD, ideal, mix)
            e["perfect_test"][name] = dict(y, interval=interval(di))
            z, da = compare(first, agr, rightD, seenD, useD, mix)
            e["agreement"][name] = dict(z, interval=interval(da))
            if name == "primary":
                pd[m], pg[m] = signflip(d), signflip(da)
        S["D"][m] = e
    for key, ps in (("stated", pd), ("agreement", pg)):
        h = holm(ps)
        for m in labels:
            S["D"][m][key]["primary"].update(p=ps[m], p_holm=h[m])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(S, indent=1))
    print("written", out)


if __name__ == "__main__":
    main()
