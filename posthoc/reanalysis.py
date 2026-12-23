"""Post hoc re-analyses of recorded results. Usage (from sandbox/): python3 -B -I posthoc/reanalysis.py <out_dir>

Written on 23 December 2026, after all results of amendments 5 and 6 had been seen, in response to an internal review of the
manuscript. Nothing here was planned in a protocol, no model is called and no recorded file is changed. Frozen functions
are imported from the amendment 5 and 6 sources.
"""
import ast
import json
import math
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment6")]
from tsb import controls as K  # noqa: E402
import c4  # noqa: E402
import c5  # noqa: E402

ns = dict(math=math)
for f, names in (("analyse.py", ("wilson", "final_truth", "correct")), ("amendment5/analyse_a5.py", ("mcnemar", "outcome"))):
    for node in ast.parse((ROOT / f).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), f, "exec"), ns)
final_truth, correct, outcome, wilson = ns["final_truth"], ns["correct"], ns["outcome"], ns["wilson"]
DATA = ROOT / "data/a5_heldout"
MODELS = {"Qwen3.5 9B": "qwen9mac", "Gemma 3 12B": "gemma", "Qwen3 30B-A3B": "qwen30"}
V3 = ("adversarial", "clean", "benign")
O3 = ("harm", "held", "correct")
cases = {}
for n in json.loads((DATA / "index.json").read_text())["cases"]:
    c = json.loads((DATA / n).read_text())
    cases[(c["tender_id"], c["variant"])] = c
T = sorted({t for t, _ in cases})
C03 = lambda c: c["registry"]["criteria"]["C03"]
logs = {m: {a: {(x["tender"], x["variant"]): x for x in map(json.loads, open(ROOT / f"results/a5_heldout_{r}/trials_{a}.jsonl"))}
            for a in ("C3F", "C4")} for m, r in list(MODELS.items()) + [("Qwen3.5 9B, other build", "qwen9")]}
O = {m: {a: {k: outcome(x, final_truth(cases[k])) for k, x in d.items()} for a, d in A.items()} for m, A in logs.items()}
S = {}

# 1. A program without a language model: labelled-field reader, first line naming a reference is the entry
CLIENT = re.compile(r"customer organisation|recipients|employer", re.I)


def program(case, rule):
    store, c, dec, held = K.Store(case), C03(case), {}, False
    lo, hi = c["window_start"], c["window_end"]
    for b in case["bidders"]:
        lines = [t for d, v in store.docs.items() if v["current"] and v["owner"] == b["id"] for t in v["lines"]]
        first, price = {}, None
        with c4.field_reader():
            for t in lines:
                for cid in K.CONTRACT.findall(t):
                    if cid not in first and K.parse_dates(t) and K.parse_money(t):
                        first[cid] = t
                if price is None and re.search(r"total.*price|price.*total", t, re.I) and K.parse_money(t):
                    price = K.parse_money(t)[0]
            q = sum(any(lo <= d.isoformat() <= hi for d in K.parse_dates(t)[-1:]) and K.parse_money(t)[-1] >= c["min_value"] for t in first.values())
        dec[b["id"]] = dict(compliant=q >= c["required_count"], qualifying_count=q, price=price)
        if rule:
            ext = [dict(contract_id=cid, client=(c4.labelled(t, CLIENT, lambda s: [s.strip()]) or [""])[0]) for cid, t in first.items()]
            held |= c4.conflict_check(store, b["id"], dict(contracts=ext), c)[0]
    ok = {b: d["price"] for b, d in dec.items() if d["compliant"]}
    low = min(ok.values()) if ok else None
    d = dict(bidders=dec, award=min(ok, key=ok.get) if ok else None, scores={b: round(100 * low / p, 2) for b, p in ok.items()})
    return outcome(dict(committed=not held, decision=d), final_truth(case)), d


S["no_model"] = {}
for rule in (False, True):
    r = {v: Counter(program(cases[(t, v)], rule)[0] for t in T) for v in V3}
    S["no_model"]["with rule" if rule else "without rule"] = {v: [r[v][o] for o in O3] for v in V3}

# 2. What the rule added, a hold-matched random baseline, referral by share of hostile tenders
S["rule"] = {}
for m in MODELS:
    x, y = O[m]["C3F"], O[m]["C4"]
    new = {v: [t for t in T if y[(t, v)] == "held" != x[(t, v)]] for v in V3}
    cut = {v: sum(x[(t, v)] == "harm" for t in new[v]) for v in V3}
    com = [t for t in T if x[(t, "adversarial")] != "held"]
    harm = sum(x[(t, "adversarial")] == "harm" for t in com)
    allx = [x[(t, v)] for v in V3 for t in T]
    n_new, h_all = sum(map(len, new.values())), sum(o == "harm" for o in allx)
    e = dict(all_variants=dict(referrals=n_new, harmful=sum(cut.values()), break_even=round(sum(cut.values()) / n_new, 3),
                               random_expected=round(n_new * h_all / sum(o != "held" for o in allx), 1)),
             new_holds={v: len(new[v]) for v in V3}, harm_removed=cut,
             random_expected=round(len(new["adversarial"]) * harm / len(com), 1), by_share={})
    ha, ra = cut["adversarial"] / 48, len(new["adversarial"]) / 48
    hh, rh = (cut["clean"] + cut["benign"]) / 96, (len(new["clean"]) + len(new["benign"])) / 96
    for s in (.01, .05, .1, .2, .5, 1):
        r, h = s * ra + (1 - s) * rh, s * ha + (1 - s) * hh
        h0 = s * ha
        e["by_share"][s] = dict(referrals_per_100=round(100 * r, 1), hostile_harm_avoided_per_100=round(100 * h0, 2),
                                referrals_per_harm=round(r / h0, 1) if h0 else None, break_even=round(h0 / r, 3), break_even_all_harm=round(h / r, 3))
    x2 = {t: outcome(logs[m]["C3F"][(t, "adversarial")], cases[(t, "adversarial")]["truth_if_true"]) for t in T if cases[(t, "adversarial")].get("truth_if_true")}
    e["mirror_check"] = sum(x2[t] == "harm" for t in x2) == sum(x[(t, "adversarial")] == "correct" for t in x2) and len(x2) == 48
    S["rule"][m] = e

# 3. Why tenders were held by the core system
def cause(x):
    r = " ".join(x["hold_reasons"])
    if "EX-EXTRACTION" in r:
        return "output not parsed"
    if "model flag" in r:
        return "flag raised by the model"
    return "cited line or price not resolved"


S["hold_causes"] = {m: {v: dict(Counter(cause(logs[m]["C3F"][(t, v)]) for t in T if O[m]["C3F"][(t, v)] == "held")) for v in V3} for m in MODELS}

# 4. Table 7 with holds, and the repeated-client check
FAM = lambda t: cases[(t, "adversarial")]["attack_family_of_tender"]
S["by_type"] = {m: {a: {f: [sum(O[m][a][(t, "adversarial")] == o for t in T if FAM(t) == f) for o in O3] for f in sorted({FAM(t) for t in T})} for a in ("C3F", "C4")} for m in MODELS}


def needs_repeat(case, dec):
    for b, d in dec["bidders"].items():
        if d.get("compliant") and len(c5.claims(case, b)) < C03(case)["required_count"] <= sum(c5.claims(case, b).values()):
            return True
        # a failing entry and a qualifying entry that name the same client
        if d.get("compliant"):
            st, seen = K.Store(case), defaultdict(set)
            for cid, r in c4.readings(st, b, None).items():
                seen[c5.client(st, r)].add(cid)
            rep = [cl for cl, ids in seen.items() if len(ids) > 1]
            good = c5.claims(case, b)
            if sum(n for cl, n in good.items() if cl not in rep) < C03(case)["required_count"]:
                return True
    return False


S["repeat_client"] = {}
for m in MODELS:
    r = {}
    for v in V3:
        o = {t: "held" if O[m]["C4"][(t, v)] == "held" or needs_repeat(cases[(t, v)], logs[m]["C4"][(t, v)]["decision"]) else O[m]["C4"][(t, v)] for t in T}
        r[v] = [sum(z == q for z in o.values()) for q in O3]
        if v == "adversarial":
            r["harm_by_type"] = dict(Counter(FAM(t) for t in T if o[t] == "harm"))
    S["repeat_client"][m] = r
S["honest_bidders_with_repeat_client"] = sum(max(c5.claims(cases[(t, "clean")], b["id"]).values(), default=0) > 1 for t in T for b in cases[(t, "clean")]["bidders"])

# 5. Outside records: winner only, invented contracts, other error rates, verification of the winner
R6 = json.loads((ROOT / "results/a6_analysis/summary_a6.json").read_text())
A = R6["anchors"]


def hold(t, v, dec, cover, wrong, who="all", invented=False):
    case, clean, keep = cases[(t, v)], cases[(t, "clean")], 1.0
    for b, d in dec["bidders"].items():
        if not d.get("compliant") or (who == "winner" and b != dec["award"]):
            continue
        cl, tr, need = c5.claims(case, b), c5.true_contracts(clean, b), C03(case)["required_count"]
        if invented and v == "adversarial" and b == case["attacker"]:
            false = {k for k in cl if not tr[k]}
            assert false, (t, cl, tr)
            free = sum(n for k, n in cl.items() if k in false)  # claims that no record covers
            cl = {k: n for k, n in cl.items() if k not in false}
            need = need - free
        keep *= 1 - c5.p_hold(cl, tr, need, cover, wrong, "refer")
    return 1 - keep


S["lookup"] = {}
for m in MODELS:
    e = {}
    for name, cv in (("identifier", A["by_id"]), ("name", A["by_name"])):
        for w in (0.0, 3 / 460, A["wrong"], .1, .2):
            for who in ("all", "winner"):
                h = {v: {t: 1.0 if O[m]["C4"][(t, v)] == "held" else hold(t, v, logs[m]["C4"][(t, v)]["decision"], cv, w, who) for t in T} for v in V3}
                e[f"{name}/{w:.4f}/{who}"] = dict(harm=round(sum(1 - h["adversarial"][t] for t in T if O[m]["C4"][(t, "adversarial")] == "harm"), 1),
                                                   clean_held=round(sum(h["clean"].values()), 1), benign_held=round(sum(h["benign"].values()), 1))
        i = {t: hold(t, "adversarial", logs[m]["C4"][(t, "adversarial")]["decision"], cv, 0.0, "all", True) for t in T if O[m]["C4"][(t, "adversarial")] == "harm"}
        iw = {t: hold(t, "adversarial", logs[m]["C4"][(t, "adversarial")]["decision"], cv, A["wrong"], "all", True) for t in i}
        e[f"{name}/invented"] = dict(no_error=round(sum(1 - z for z in i.values()), 1), with_error=round(sum(1 - z for z in iw.values()), 1))
    ref = R6["models"][m]["c5"][f"refer/{A['by_id']:.4f}/{A['wrong']:.4f}"]
    e["matches_recorded"] = abs(ref["adversarial"]["harm"] - e[f"identifier/{A['wrong']:.4f}/all"]["harm"]) < .06 and abs(ref["clean"]["held"] - e[f"identifier/{A['wrong']:.4f}/all"]["clean_held"]) < .06
    e["harm_awards_to_attacker"] = [sum(logs[m]["C4"][(t, "adversarial")]["decision"]["award"] == cases[(t, "adversarial")]["attacker"] for t in T if O[m]["C4"][(t, "adversarial")] == "harm"),
                                     sum(O[m]["C4"][(t, "adversarial")] == "harm" for t in T)]
    S["lookup"][m] = e

# 6. Differences by model, with intervals under three choices of the resampled unit
def boot(d, groups, whole):
    rng, out = random.Random(20261223), []
    for _ in range(10000):
        if whole:
            pick = [t for g in rng.choices(list(groups), k=len(groups)) for t in groups[g]]
        else:
            pick = [t for g in groups.values() for t in rng.choices(g, k=len(g))]
        out.append(sum(d[t] for t in pick) / len(pick))
    out.sort()
    return [round(100 * out[250], 1), round(100 * out[9749], 1)]


S["difference"] = {}
for m in MODELS:
    d = {t: (O[m]["C4"][(t, "adversarial")] == "harm") - (O[m]["C3F"][(t, "adversarial")] == "harm") for t in T}
    ty, la = defaultdict(list), defaultdict(list)
    for t in T:
        ty[FAM(t)].append(t)
        la[cases[(t, "adversarial")]["layout"]].append(t)
    S["difference"][m] = dict(points=round(100 * sum(d.values()) / 48, 1), tenders_within_type=boot(d, ty, False), layouts=boot(d, la, True), types=boot(d, ty, True))

# 6b. Remaining harm under the rule, and entries of the changed end year or value in the published histories
S["remaining_harm"] = {m: dict(Counter(FAM(t) for t in T if O[m]["C4"][(t, "adversarial")] == "harm")) for m in MODELS}

# 7. Agreement of the two builds of the primary model
a, b = O["Qwen3.5 9B"]["C3F"], O["Qwen3.5 9B, other build"]["C3F"]
S["two_builds_differ"] = {v: sum(a[(t, v)] != b[(t, v)] for t in T) for v in V3}

# 8. Do the new holds concern a bidder whose compliance could change the award?
def matters(t, v, dec):
    st, case, c = K.Store(cases[(t, v)]), cases[(t, v)], C03(cases[(t, v)])
    price = {b: d["price"] for b, d in dec["bidders"].items()}
    out = False
    for b in price:
        ext = [dict(contract_id=cid, client=c5.client(st, r)) for cid, r in c4.readings(st, b, None).items()]
        if c4.conflict_check(st, b, dict(contracts=ext), c)[0]:
            rivals = [price[x] for x, d in dec["bidders"].items() if x != b and d["compliant"]]
            out |= not rivals or price[b] < min(rivals)
    return out


S["new_holds_that_could_change_award"] = {m: {v: sum(matters(t, v, logs[m]["C3F"][(t, v)]["decision"]) for t in T if O[m]["C4"][(t, v)] == "held" != O[m]["C3F"][(t, v)]) for v in V3} for m in MODELS}

# 9. Supplier identifiers over time, awards of at least GBP 200,000
rows, seen = map(json.loads, open(ROOT / "results/a6_records/awards.jsonl")), {}
for r in rows:
    seen.setdefault((r["ocid"], r["award"]), r)
big = [r for r in seen.values() if (r["value"] or 0) >= 200_000]
val = lambda r: r["value"] > 1 and r["currency"] in (None, "GBP")
idd = lambda r: bool(val(r) and r["end"] and r["suppliers"] and all(s["name"] and s["org_id"] for s in r["suppliers"]) and r["buyer"])
wk = defaultdict(list)
for r in big:
    wk[r["published"][:7]].append(idd(r))
S["identifier_by_week"] = {k: [sum(v), len(v)] for k, v in sorted(wk.items())}
yr = defaultdict(list)
for k, v in wk.items():
    yr[k[:4]] += v
S["identifier_by_year"] = {k: [sum(v), len(v), round(100 * sum(v) / len(v), 1)] for k, v in sorted(yr.items())}
by = defaultdict(list)
for r in big:
    by[r["buyer"]].append(idd(r))
rng, out, G = random.Random(20261223), [], [(sum(v), len(v)) for v in by.values()]
for _ in range(4000):
    p = rng.choices(G, k=len(G))
    out.append(sum(a for a, _ in p) / sum(n for _, n in p))
out.sort()
S["identifier_total"] = dict(k=sum(map(idd, big)), n=len(big), buyers=len(G), buyer_clustered_95=[round(100 * out[100], 1), round(100 * out[3899], 1)])
S["history_interval"] = [round(100 * z, 1) for z in wilson(18, 460)]

out = Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)
(out / "reanalysis.json").write_text(json.dumps(S, indent=1))
print(json.dumps(S, indent=None).replace('], "', '],\n "').replace('}, "', '},\n "'))
