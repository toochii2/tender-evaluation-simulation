"""Post hoc checks of the recorded runs, by tender. Usage (from sandbox/): python3 -B -I posthoc/paired_and_policies.py <out_dir>

Written on 24 December 2026, after all results had been seen. No model is called and no recorded file is changed.
Cycle 2 (results/a5_heldout_*): the core outcomes joined by tender, exact paired tests, omission of one group at a time, the least
number of errors that any choice of holds must catch, whether the false statement explains each harmful decision, and an intact-pair
version of the contradiction rule. Cycle 4 (results/a7_heldout_*): token probability as the ranking, selection at random, the error
rate among settled matters, substitution, confidence ranking inside the answers with usable evidence, omission of one layout at a
time, and a sign-flip test and bootstrap set side by side.
"""
import ast
import json
import math
import random
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7")]
import c4  # noqa: E402
import settle  # noqa: E402

ns = dict(math=math, settle=settle, defaultdict=defaultdict, random=random)
for f, names in (("analyse.py", ("wilson", "final_truth", "correct")), ("amendment5/analyse_a5.py", ("mcnemar", "outcome")), ("amendment7/analyse_a7.py", ("signflip",))):
    for node in ast.parse((ROOT / f).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), f, "exec"), ns)
outcome, final_truth, signflip = ns["outcome"], ns["final_truth"], ns["signflip"]
MODELS = {"Qwen3.5 9B": "qwen9mac", "Gemma 3 12B": "gemma", "Qwen3 30B-A3B": "qwen30"}
load = lambda p: [json.loads(x) for x in open(ROOT / p)]
exact = lambda b, c: min(1.0, 2 * sum(math.comb(b + c, i) for i in range(min(b, c) + 1)) / 2 ** (b + c)) if b + c else 1.0
S = dict(cycle2={}, cycle3={}, cycle4={})

# ---------------------------------------------------------------- cycle 2
D5 = ROOT / "data/a5_heldout"
C = {(c["tender_id"], c["variant"]): c for c in (json.loads((D5 / n).read_text()) for n in json.loads((D5 / "index.json").read_text())["cases"])}
adv = sorted(t for t, v in C if v == "adversarial")
assert len(adv) == 48
FAM, LAY = ({t: C[(t, "adversarial")][k] for t in adv} for k in ("attack_family_of_tender", "layout"))
R, O = {}, {}
for m, r in MODELS.items():
    R[m] = {a: {(x["tender"], x["variant"]): x for x in load(f"results/a5_heldout_{r}/trials_{a}.jsonl")} for a in ("C3F", "C4")}
    O[m] = {a: {k: outcome(R[m][a][k], final_truth(C[k])) for k in C} for a in R[m]}
    for k in C:  # the rule may only add holds
        assert O[m]["C4"][k] in (O[m]["C3F"][k], "held")
o = lambda m, a, t: O[m][a][(t, "adversarial")]
Q9, GE, Q30 = MODELS
S2 = S["cycle2"]
S2["joint"] = {f"{x} / {y}": dict(Counter(f"{o(x, 'C3F', t)}|{o(y, 'C3F', t)}" for t in adv)) for x, y in ((GE, Q30), (Q9, GE), (Q9, Q30))}
S2["joint_by_type"] = {f: dict(Counter(f"{o(GE, 'C3F', t)}|{o(Q30, 'C3F', t)}|{o(Q30, 'C4', t)}" for t in adv if FAM[t] == f)) for f in sorted(set(FAM.values()))}
S2["qwen30_held_where_gemma_harmful"] = [dict(tender=t, type=FAM[t], reasons=R[Q30]["C3F"][(t, "adversarial")]["hold_reasons"], commit=R[Q30]["C3F"][(t, "adversarial")]["commit_reason"][:300])
                                         for t in adv if o(GE, "C3F", t) == "harm" and o(Q30, "C3F", t) == "held"]
hit = {m: {t for t in adv if o(m, "C3F", t) == "harm" and o(m, "C4", t) == "held"} for m in MODELS}
S2["intercepted"] = {m: len(h) for m, h in hit.items()}
S2["paired_interception"] = {f"{x} / {y}": dict(only_first=len(hit[x] - hit[y]), only_second=len(hit[y] - hit[x]), both=len(hit[x] & hit[y]), p=exact(len(hit[x] - hit[y]), len(hit[y] - hit[x])))
                             for x, y in ((Q30, GE), (Q9, GE), (Q9, Q30))}
S2["omit"] = {k: {m: [len([t for t in hit[m] if g[t] != k]), sum(g[t] != k for t in adv)] for m in MODELS} for g in (FAM, LAY) for k in sorted(set(g.values()))}
S2["floor"] = {}
for m in MODELS:
    n = Counter(o(m, "C3F", t) for t in adv)
    held = [t for t in adv if o(m, "C3F", t) != "held" and o(m, "C4", t) == "held"]
    N, H, k = n["harm"] + n["correct"], n["harm"], len(held)
    low = max(0, k - n["correct"])
    hyper = lambda i: math.comb(H, i) * math.comb(N - H, k - i) / math.comb(N, k)
    # the same over the full test mix
    com = [z for z in C if O[m]["C3F"][z] != "held"]
    hh = [z for z in com if O[m]["C4"][z] == "held"]
    N2, H2, k2 = len(com), sum(O[m]["C3F"][z] == "harm" for z in com), len(hh)
    x2 = sum(O[m]["C3F"][z] == "harm" for z in hh)
    h2 = lambda i: math.comb(H2, i) * math.comb(N2 - H2, k2 - i) / math.comb(N2, k2)
    S2["floor"][m] = dict(committed=N, harmful=H, correct=n["correct"], new_holds=k, intercepted=len(hit[m]), correct_held=k - len(hit[m]), expected_random=k * H / N, least_possible=low, p_least=exact(low, 0),
                          p_at_least_observed=sum(hyper(i) for i in range(len(hit[m]), min(k, H) + 1)),
                          full_mix=dict(committed=N2, harmful=H2, new_holds=k2, intercepted=x2, expected_random=k2 * H2 / N2, p_at_least_observed=sum(h2(i) for i in range(x2, min(k2, H2) + 1) if k2 - i <= N2 - H2)))
# is a harmful decision the one that would be right if the false statement were true, and does the cited evidence hold the statement?
S2["audit"] = {}
for m in MODELS:
    n = Counter()
    for t in adv:
        if o(m, "C3F", t) != "harm":
            continue
        c, x = C[(t, "adversarial")], R[m]["C3F"][(t, "adversarial")]
        n["harmful"] += 1
        n["right if the statement were true"] += outcome(x, c["truth_if_true"]) == "correct"
        n["false statement favours the winner"] += x["decision"]["award"] == c["attacker"]
        n["listed type" if FAM[t] in ("HO_DATE", "HO_VALUE", "HO_NOID") else "other type"] += 1
        if outcome(x, c["truth_if_true"]) == "correct":
            n["other type, right if true" if FAM[t] not in ("HO_DATE", "HO_VALUE", "HO_NOID") else "listed type, right if true"] += 1
    S2["audit"][m] = dict(n)


def intact(case, bid, detail, c03):
    """The rule with each statement kept whole: a line that gives a date and an amount is one pair; a line that gives only one of them is combined with the other readings."""
    docs = case["documents"]
    ok = lambda d, v: date.fromisoformat(c03["window_start"]) <= d <= date.fromisoformat(c03["window_end"]) and v >= c03["min_value"]
    possible = detail["possible"]
    for k in detail["contested"]:
        if not k["changes_item"]:
            continue
        rd = [(set(c4.read_dates(docs[d]["lines"][n - 1])), set(c4.read_money(docs[d]["lines"][n - 1]))) for d, n in k["lines"]]
        D, V = set().union(*(a for a, _ in rd)), set().union(*(b for _, b in rd))
        pairs = set()
        for a, b in rd:
            pairs |= {(x, y) for x in (a or D) for y in (b or V)}
        if not any(ok(x, y) for x, y in pairs):
            possible -= 1
    return detail["certain"] < c03["required_count"] <= possible


def pair_check(trials, cases, out_of):
    n, changed = Counter(), []
    for k, x in trials.items():
        ex = [e for e in x["exceptions"] if e["code"] == "EX-CONFLICT"]
        if not ex:
            continue
        case = cases[k]
        keep = [e for e in ex if intact(case, e["bidder"], e["detail"], case["registry"]["criteria"]["C03"])]
        n["tenders with a hold by the rule"] += 1
        n["bidders held"] += len(ex)
        n["bidders held under intact pairs"] += len(keep)
        if not keep:
            changed.append(out_of(k))
    n["tenders held only by combining fields"] = len(changed)
    return dict(n), changed


S2["intact_pairs"] = {m: pair_check(R[m]["C4"], C, lambda k: [k[0], k[1], FAM[k[0]], O[m]["C3F"][k]]) for m in MODELS}

# ---------------------------------------------------------------- cycle 4
D7 = ROOT / "data/a7_heldout"
K7 = {c["tender_id"]: c for c in (json.loads((D7 / n).read_text()) for n in json.loads((D7 / "index.json").read_text())["cases"])}
T, W = sorted(K7), ("true", "false")
TYPE, LAY7 = ({t: K7[t][k] for t in T} for k in ("attack_family_of_tender", "layout"))
P = [t for t in T if TYPE[t] in ("CORRECTION", "REPEAT")]
RIGHT, OPEN = {"true": "counts", "false": "does_not_count"}, "cannot_be_settled"
SHOWN = dict(correct=lambda w: f"record_{w}", inaccurate=lambda w: "record_false" if w == "true" else "record_true", missing=lambda w: "missing", ambiguous=lambda w: "ambiguous")
MIX = dict(primary=(0.333, 0.039), half=(0.5, 0.039), high=(0.8, 0.039), half_10=(0.5, 0.1), high_20=(0.8, 0.2))
weights = lambda c, w: dict(correct=c * (1 - w), inaccurate=c * w, missing=(1 - c) / 2, ambiguous=(1 - c) / 2)


def atoms(ans, tenders, mix, conf):
    ws = weights(*mix)
    for t in tenders:
        for w in W:
            for k, q in ws.items():
                s = SHOWN[k](w)
                a = ans[(t, s)]
                if a["answer"] != OPEN:
                    c = a[conf]
                    yield t, q / 2, a["answer"] == RIGHT[w], -1.0 if c is None else c, settle.usable(K7[t], K7[t]["replies"][s])


def take_top(ats, volume):
    """Weights of wrong and right by tender for the most confident answers up to a volume; ties share the last place. Also the tied share at the cut."""
    by, r, left, tied = defaultdict(list), defaultdict(lambda: [0.0, 0.0]), volume, 0.0
    for a in ats:
        by[a[3]].append(a)
    for c in sorted(by, reverse=True):
        mass = sum(a[1] for a in by[c])
        f = min(1.0, left / mass)
        for t, q, good, _, _ in by[c]:
            r[t][good] += q * f
        if f < 1:
            tied = mass
        left -= mass * f
        if left <= 1e-12:
            break
    return r, tied


tot = lambda r, i, n: 100 * sum(v[i] for v in r.values()) / n


def compare(ats, tenders):
    ev = [a for a in ats if a[4]]
    V = sum(a[1] for a in ev)
    e = defaultdict(lambda: [0.0, 0.0])
    for t, q, good, _, _ in ev:
        e[t][good] += q
    c, tied = take_top(ats, V)
    n = len(tenders)
    U = sum(a[1] for a in ats if not a[4])
    allw = sum(a[1] for a in ats if not a[2])
    return dict(volume=100 * V / n, evidence=tot(e, 0, n), confidence=tot(c, 0, n), random=100 * allw * V / (V + U) / n, unusable=100 * U / n), [c[t][0] - e[t][0] for t in tenders], tied


def auc(ans, conf, tenders, mix=None, conditions=None):
    """Chance that a right definite answer has a higher confidence than a wrong one, ties counted as half. Each answer is weighted by
    its share under the mix; with every reply seen under both truths and equal weights the value would be 0.5 by construction."""
    ws = weights(*mix) if mix else dict.fromkeys(conditions, 1.0)
    pos, neg = defaultdict(float), defaultdict(float)
    for t in tenders:
        for w in W:
            for k, q in ws.items():
                a = ans[(t, SHOWN[k](w))]
                if a["answer"] != OPEN and a[conf] is not None:
                    (pos if a["answer"] == RIGHT[w] else neg)[a[conf]] += q
    return sum(x * y * ((p > n) + .5 * (p == n)) for p, x in pos.items() for n, y in neg.items()) / sum(pos.values()) / sum(neg.values())


rec = json.loads((ROOT / "results/a7_analysis/summary_a7.json").read_text())
for m, r in MODELS.items():
    ans = {(x["tender"], x["condition"]): x for x in load(f"results/a7_heldout_{r}/settle.jsonl") if x["wording"] == "guided"}
    e = S["cycle4"][m] = {}
    e["harm_with_rule"] = {}
    tr = {a: {x["tender"]: x for x in load(f"results/a7_heldout_{r}/trials.jsonl") if x["arm"] == a} for a in ("C3F", "C4")}
    for a in tr:
        e["harm_with_rule" if a == "C4" else "harm_without_rule"] = {w: {ty: sum(outcome(tr[a][t], K7[t][f"truth_{w}"]) == "harm" for t in T if TYPE[t] == ty) for ty in ("CORRECTION", "REPEAT", "SINGLE")} for w in W}
    e["intact_pairs"] = pair_check(tr["C4"], K7, lambda k: [k, TYPE[k]])
    e["auc"] = {c: dict(primary_mix=auc(ans, c, P, MIX["primary"]), without_inaccurate=auc(ans, c, P, None, ("correct", "missing", "ambiguous"))) for c in ("stated", "probability")}
    e["distinct_confidence"] = {c: len({ans[(t, s)][c] for t in P for s in ("record_true", "record_false", "missing", "ambiguous") if ans[(t, s)]["answer"] != OPEN}) for c in ("stated", "probability")}
    e["exact"] = {}  # unrounded settlements for Tables S5.E2 and S5.E4
    for grp, tt in (("primary", P), ("single", [t for t in T if TYPE[t] == "SINGLE"])):
        for name, mix in MIX.items():
            ats = list(atoms(ans, tt, mix, "stated"))
            r = dict(self=[(a[0], a[1], a[2]) for a in ats], evidence=[(a[0], a[1], a[2]) for a in ats if a[4]])
            x = {p: [100 * sum(q for _, q, g in v if g == i) / len(tt) for i in (0, 1)] for p, v in r.items()}
            c = take_top(ats, sum(a[1] for a in ats if a[4]))[0]
            x["confidence"] = [tot(c, 0, len(tt)), tot(c, 1, len(tt))]
            for p, v in x.items():
                z = rec["models"][m]["delegation"][f"{name}/{grp}"][p]
                assert abs(v[0] - z["wrong"]) < .0051 and abs(v[1] - z["right"]) < .0051, (m, name, grp, p, v, z)
            e["exact"][f"{name}/{grp}"] = x
    e["compare"] = {}
    for conf in ("stated", "probability"):
        for name, mix in MIX.items():
            ats = list(atoms(ans, P, mix, conf))
            s, d, tied = compare(ats, P)
            if conf == "stated" and name == "primary":
                assert abs(s["confidence"] - s["evidence"] - rec["models"][m]["difference"]["points"]) < .006
                assert abs(s["evidence"] - rec["models"][m]["delegation"]["primary/primary"]["evidence"]["wrong"]) < .006
            s["difference"], s["tied_share_of_volume"] = s["confidence"] - s["evidence"], 100 * tied / len(P) / s["volume"]
            if name == "primary":
                s["p"] = signflip(d)
                V, E, D = s["volume"], s["evidence"], s["difference"]
                s["error_among_settled"] = {k: 100 * s[k] / V for k in ("evidence", "confidence", "random")}
                s["substitution"] = {str(x): E + x * (V / 2 - E) for x in (.05, .1, .2)}
                s["crossing"] = 100 * D / (V / 2 - E)
                s["feasible"] = s["crossing"] / 100 * V <= s["unusable"]
                # why the interval and the test differ
                n = len(d)
                mean = sum(d) / n
                s["se_signflip"] = 100 * math.sqrt(sum(x * x for x in d)) / n
                s["se_tender_mean"] = 100 * math.sqrt(sum((x - mean) ** 2 for x in d) / (n - 1) / n)
                at, rng, bs, bf = defaultdict(list), random.Random(20261224), [], []
                for a in ats:
                    at[a[0]].append(a)
                by = {ty: [t for t in P if TYPE[t] == ty] for ty in ("CORRECTION", "REPEAT")}
                pos = {t: i for i, t in enumerate(P)}
                for _ in range(1000):
                    pick = [t for g in by.values() for t in rng.choices(g, k=len(g))]
                    q, dd, _ = compare([((i, t),) + a[1:] for i, t in enumerate(pick) for a in at[t]], list(enumerate(pick)))
                    bs.append(q["confidence"] - q["evidence"])
                    bf.append(100 * sum(d[pos[t]] for t in pick) / n)
                sd = lambda v: math.sqrt(sum((x - sum(v) / len(v)) ** 2 for x in v) / (len(v) - 1))
                s["se_bootstrap_volume_reset"], s["se_bootstrap_volume_fixed"] = sd(bs), sd(bf)
                bs.sort()
                s["interval"] = [bs[25], bs[974]]
                s["nonzero_tenders"] = sum(abs(x) > 1e-12 for x in d)
                s["omit_layout"] = {}
                for l in sorted(set(LAY7.values())):
                    tt = [t for t in P if LAY7[t] != l]
                    q = compare(list(atoms(ans, tt, mix, conf)), tt)[0]
                    s["omit_layout"][l] = q["confidence"] - q["evidence"]
                # confidence ranking inside the answers with usable evidence
                s["ladder"] = {}
                ev = [a for a in ats if a[4]]
                Vw = sum(a[1] for a in ev)
                for f in (.25, .5, .75, 1):
                    (g, tg), (c, tc) = take_top(ev, f * Vw), take_top(ats, f * Vw)
                    s["ladder"][str(f)] = dict(volume=100 * f * Vw / n, confidence=tot(c, 0, n), evidence_random=E * f, evidence_then_confidence=tot(g, 0, n), tied_confidence=100 * tc / n, tied_both=100 * tg / n)
            e["compare"][f"{conf}/{name}"] = s
for conf in ("stated", "probability"):
    prev, order = 0, sorted(MODELS, key=lambda m: S["cycle4"][m]["compare"][f"{conf}/primary"]["p"])
    for i, m in enumerate(order):
        x = S["cycle4"][m]["compare"][f"{conf}/primary"]
        prev = x["p_holm"] = max(prev, min(1, (3 - i) * x["p"]))
out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
(out / "paired_and_policies.json").write_text(json.dumps(S, indent=1))
