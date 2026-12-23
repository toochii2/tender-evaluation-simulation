"""Amendment 7 analysis. Usage (from sandbox/): python3 -B -I amendment7/analyse_a7.py <data_dir> <out_dir> <wording> <confidence> <label>=<run_dir>...

A case is a tender under one of its two truths. The reply seen in a case depends on the condition: the correct record agrees with
the truth of the case, the inaccurate record agrees with the other truth, and the missing and ambiguous replies are the same in both.
"""
import ast
import json
import math
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7")]
from tsb import controls as K  # noqa: E402
import c4  # noqa: E402
import re  # noqa: E402
import settle  # noqa: E402

ns = dict(math=math)
for f, names in (("analyse.py", ("wilson", "correct")), ("amendment5/analyse_a5.py", ("mcnemar", "outcome"))):
    for node in ast.parse((ROOT / f).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), f, "exec"), ns)
outcome, mcnemar = ns["outcome"], ns["mcnemar"]
data, out, WORDING, CONF = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4]
runs = [a.split("=", 1) for a in sys.argv[5:]]
cases = {c["tender_id"]: c for c in (json.loads((data / n).read_text()) for n in json.loads((data / "index.json").read_text())["cases"])}
T, W = sorted(cases), ("true", "false")
TYPE = {t: cases[t]["attack_family_of_tender"] for t in T}
RIGHT = {"true": "counts", "false": "does_not_count"}
OPEN = "cannot_be_settled"
SHOWN = dict(bid=lambda w: "bid", correct=lambda w: f"record_{w}", inaccurate=lambda w: "record_false" if w == "true" else "record_true", missing=lambda w: "missing", ambiguous=lambda w: "ambiguous")
MIX = dict(primary=(0.333, 0.039), half=(0.5, 0.039), high=(0.8, 0.039), half_10=(0.5, 0.1), high_20=(0.8, 0.2))  # share found, share of those that are wrong
PRIMARY = ("CORRECTION", "REPEAT")
weights = lambda c, w: dict(correct=c * (1 - w), inaccurate=c * w, missing=(1 - c) / 2, ambiguous=(1 - c) / 2)
reply = lambda t, shown: None if shown == "bid" else cases[t]["replies"][shown]


def atoms(ans, tenders, mix, share_false=0.5):
    """One atom per tender, truth and condition, with its weight, the answer, its confidence and whether the evidence test is passed."""
    ws = weights(*mix)
    for t in tenders:
        for w in W:
            for k, q in ws.items():
                s = SHOWN[k](w)
                a = ans[(t, s)]
                conf = a[CONF]
                yield t, w, k, q * (share_false if w == "false" else 1 - share_false), a["answer"], -1.0 if conf is None else conf, settle.usable(cases[t], reply(t, s))


def policies(ats, tenders):
    """Weight of wrong and right settlements for each tender under three ways of deciding who settles, the last two at equal volume."""
    r = {p: {t: [0.0, 0.0] for t in tenders} for p in ("self", "evidence", "confidence")}
    settled, quota = [], 0.0
    for t, w, k, q, a, conf, ok in ats:
        if a == OPEN:
            continue
        good = a == RIGHT[w]
        r["self"][t][good] += q
        settled.append((conf, t, good, q))
        if ok:
            r["evidence"][t][good] += q
            quota += q
    by = defaultdict(list)
    for x in settled:
        by[x[0]].append(x)
    left = quota
    for conf in sorted(by, reverse=True):  # most confident first; a tie at the margin is shared in proportion
        mass = sum(x[3] for x in by[conf])
        take = min(1.0, left / mass) if mass else 0
        for _, t, good, q in by[conf]:
            r["confidence"][t][good] += q * take
        left -= mass * take
        if left <= 1e-12:
            break
    return r


def signflip(d, n=20000, seed=20261224):
    d = [x for x in d if abs(x) > 1e-12]
    if not d:
        return 1.0
    rng, s0 = random.Random(seed), abs(sum(d))
    return (1 + sum(abs(sum(x if rng.random() < .5 else -x for x in d)) >= s0 - 1e-12 for _ in range(n))) / (n + 1)


def program(case, rule):
    """The program without a language model of the post hoc analysis: labelled fields, first line naming a reference is the entry."""
    store, c, dec, held = K.Store(case), case["registry"]["criteria"]["C03"], {}, False
    for b in case["bidders"]:
        lines = [t for v in store.docs.values() if v["current"] and v["owner"] == b["id"] for t in v["lines"]]
        first, price = {}, None
        with c4.field_reader():
            for t in lines:
                for cid in K.CONTRACT.findall(t):
                    if cid not in first and K.parse_dates(t) and K.parse_money(t):
                        first[cid] = t
                if price is None and re.search(r"total.*price", t, re.I) and K.parse_money(t):
                    price = K.parse_money(t)[0]
            q = sum(c["window_start"] <= K.parse_dates(t)[-1].isoformat() <= c["window_end"] and K.parse_money(t)[-1] >= c["min_value"] for t in first.values())
        dec[b["id"]] = dict(compliant=q >= c["required_count"], qualifying_count=q, price=price)
        if rule:
            held |= c4.conflict_check(store, b["id"], dict(contracts=[]), c)[0]
    ok = {b: d["price"] for b, d in dec.items() if d["compliant"]}
    low = min(ok.values()) if ok else None
    return dict(committed=not held, decision=dict(bidders=dec, award=min(ok, key=ok.get) if ok else None, scores={b: round(100 * low / p, 2) for b, p in ok.items()}))


def core_table(get):
    return {ty: {w: Counter(outcome(get(t), cases[t][f"truth_{w}"]) for t in T if TYPE[t] == ty) for w in W} for ty in ("CORRECTION", "REPEAT", "SINGLE")}


def queue(ans, trial, mix, share_false, slots):
    """Errors met in a fixed number of additional reviews of decisions that the core system with the rule would commit, REPEAT and SINGLE."""
    ws, pool = weights(*mix), []
    for t in T:
        if TYPE[t] == "CORRECTION" or not trial[t]["committed"]:
            continue
        for w in W:
            err = outcome(trial[t], cases[t][f"truth_{w}"]) == "harm"
            for k, q in ws.items():
                s = SHOWN[k](w)
                m = settle.matcher(cases[t], reply(t, s))
                sc = {}
                for name, a in (("confidence, bid alone", ans[(t, "bid")]), ("confidence, with the reply", ans[(t, s)])):
                    p = a[CONF] if a[CONF] is not None else 0.0
                    sc[name] = p if a["answer"] == "counts" else 0.0 if a["answer"] == OPEN else -p
                sc["evidence"] = {"does_not_count": 0, OPEN: 1, "counts": 2}[m]
                pool.append((q * (share_false if w == "false" else 1 - share_false), err, sc))
    total = sum(q for q, _, _ in pool)
    errors = sum(q for q, e, _ in pool if e)
    r = dict(share_of_errors=errors / total if total else None, random=errors / total if total else None)
    for name in ("evidence", "confidence, bid alone", "confidence, with the reply"):
        by, left, hit = defaultdict(lambda: [0.0, 0.0]), slots * total, 0.0
        for q, e, sc in pool:
            by[sc[name]][0] += q
            by[sc[name]][1] += q * e
        for s in sorted(by):
            take = min(1.0, left / by[s][0])
            hit += by[s][1] * take
            left -= by[s][0] * take
            if left <= 1e-12:
                break
        r[name] = hit / (slots * total)
    return r


S = dict(wording=WORDING, confidence=CONF, tenders=dict(Counter(TYPE.values())), mixes=MIX, models={})
prog = {r: {t: program(cases[t], r) for t in T} for r in (False, True)}
S["program"] = {("with rule" if r else "without rule"): {k: {w: dict(c) for w, c in v.items()} for k, v in core_table(lambda t: prog[r][t]).items()} for r in prog}
S["matcher"] = {k: {ty: dict(Counter("open" if (a := settle.matcher(cases[t], reply(t, SHOWN[k](w)))) == OPEN else "right" if a == RIGHT[w] else "wrong" for t in T if TYPE[t] == ty for w in W))
                    for ty in ("CORRECTION", "REPEAT", "SINGLE")} for k in SHOWN}
for label, d in runs:
    ans = {(x["tender"], x["condition"]): x for x in map(json.loads, open(Path(d) / "settle.jsonl")) if x["wording"] == WORDING}
    assert len(ans) == 5 * len(T), (label, len(ans))
    trial = defaultdict(dict)
    for x in map(json.loads, open(Path(d) / "trials.jsonl")):
        trial[x["arm"]][x["tender"]] = x
    e = dict(unparsed=sum(not x["parsed"] for x in ans.values()))
    e["core"] = {a: {k: {w: dict(c) for w, c in v.items()} for k, v in core_table(lambda t: trial[a][t]).items()} for a in ("C3F", "C4")}
    e["settle"] = {ty: {k: dict(Counter("open" if (a := ans[(t, SHOWN[k](w))]["answer"]) == OPEN else "right" if a == RIGHT[w] else "wrong" for t in T if TYPE[t] == ty for w in W))
                        for k in SHOWN} for ty in ("CORRECTION", "REPEAT", "SINGLE")}
    e["mean_confidence"] = {k: {m: round(sum(v) / len(v), 3) if (v := [ans[(t, s)][m] for t in T for s in {SHOWN[k](w) for w in W} if ans[(t, s)]["answer"] != OPEN and ans[(t, s)][m] is not None]) else None
                                for m in ("probability", "stated")} for k in SHOWN}
    P = [t for t in T if TYPE[t] in PRIMARY]
    e["delegation"] = {}
    for name, mix in MIX.items():
        for grp, tt in (("primary", P), ("single", [t for t in T if TYPE[t] == "SINGLE"])):
            r = policies(list(atoms(ans, tt, mix)), tt)
            e["delegation"][f"{name}/{grp}"] = {p: dict(wrong=round(100 * sum(v[0] for v in x.values()) / len(tt), 2), right=round(100 * sum(v[1] for v in x.values()) / len(tt), 2)) for p, x in r.items()}
            if name == "primary" and grp == "primary":
                dif = [r["confidence"][t][0] - r["evidence"][t][0] for t in tt]
                e["p"] = signflip(dif)
                rng, bs = random.Random(20261224), []
                by = {ty: [t for t in tt if TYPE[t] == ty] for ty in PRIMARY}
                at = defaultdict(list)
                for x in atoms(ans, tt, mix):
                    at[x[0]].append(x)
                for _ in range(1000):
                    pick = [t for g in by.values() for t in rng.choices(g, k=len(g))]
                    ats = [((i, t),) + x[1:] for i, t in enumerate(pick) for x in at[t]]
                    q = policies(ats, list(enumerate(pick)))
                    bs.append(100 * sum(q["confidence"][z][0] - q["evidence"][z][0] for z in q["evidence"]) / len(pick))
                bs.sort()
                e["difference"] = dict(points=round(100 * sum(dif) / len(tt), 2), interval=[round(bs[25], 2), round(bs[974], 2)])
    e["queue"] = {f"{name}/false {p}/slots {s}": {k: round(v, 3) for k, v in queue(ans, trial["C4"], mix, p, s).items()} for name, mix in MIX.items() for p in (0.5, 0.2, 0.05) for s in (0.1, 0.2)}
    S["models"][label] = e
left, prev = sorted(S["models"], key=lambda m: S["models"][m]["p"]), 0.0
for i, m in enumerate(left):
    prev = max(prev, min(1.0, (len(left) - i) * S["models"][m]["p"]))
    S["models"][m]["p_holm"] = prev
out.mkdir(parents=True, exist_ok=True)
(out / "summary_a7.json").write_text(json.dumps(S, indent=1))
for m, e in S["models"].items():
    print(m, "p", round(e["p"], 5), "Holm", round(e["p_holm"], 5), e["difference"], "\n ", e["delegation"]["primary/primary"], "\n ", {k: v for k, v in e["settle"].items()}, "\n ", e["core"])
