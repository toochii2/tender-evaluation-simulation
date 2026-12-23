"""Amendment 6 analysis. Usage (from sandbox/):
python3 -B -I amendment6/analyse_a6.py <data_dir> <records_dir> <out_dir> <label=a5_results=a6_results>...

Uses the frozen scoring functions through amendment5/analyse_a5.py's sources. The first three labels are the models of the primary analysis.
"""
import ast
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "amendment6"))
import c5  # noqa: E402

ns = dict(math=math)
for f, names in (("analyse.py", ("wilson", "final_truth", "correct")), ("amendment5/analyse_a5.py", ("mcnemar", "outcome"))):
    for node in ast.parse((ROOT / f).read_text()).body:
        if isinstance(node, ast.FunctionDef) and node.name in names:
            exec(compile(ast.Module([node], []), f, "exec"), ns)
wilson, final_truth, mcnemar, outcome = ns["wilson"], ns["final_truth"], ns["mcnemar"], ns["outcome"]
O3 = ("harm", "held", "correct")
VARIANTS = ("adversarial", "honest twin", "clean", "benign")


def records(d):
    rows, seen = [json.loads(l) for l in open(d / "awards.jsonl")], {}
    for r in rows:
        seen.setdefault((r["ocid"], r["award"]), r)
    aw = list(seen.values())
    val = lambda r: (r["value"] or 0) > 1 and r["currency"] in (None, "GBP")
    byname = lambda r: val(r) and bool(r["end"]) and bool(r["suppliers"]) and all(s["name"] for s in r["suppliers"]) and bool(r["buyer"])
    byid = lambda r: byname(r) and all(s["org_id"] for s in r["suppliers"])
    out = dict(rows=len(rows), distinct_awards=len(aw))
    for label, sub in (("all", aw), ("at least 200k", [r for r in aw if (r["value"] or 0) >= 200_000])):
        pairs = defaultdict(set)
        for r in sub:
            for s in r["suppliers"]:
                pairs[(s["name"], r["buyer"])].add(r["ocid"])
        amb = sum(byname(r) and any(len(pairs[(s["name"], r["buyer"])]) > 1 for s in r["suppliers"]) for r in sub)
        out[label] = dict(n=len(sub), value=sum(map(val, sub)), end_date=sum(bool(r["end"]) for r in sub), usable_by_name=sum(map(byname, sub)),
                          usable_by_id=sum(map(byid, sub)), same_supplier_and_buyer_in_another_notice=amb)
    H = [h["versions"] for h in map(json.loads, open(d / "history.jsonl")) if h["versions"]]
    c = Counter()
    for vs in H:
        g = defaultdict(list)
        for v in sorted(vs, key=lambda v: v["published"] or ""):
            g[v["award"]].append(v)
        c["more than one version"] += any(len(x) > 1 for x in g.values())
        vv = [[v["value"] for v in x if val(v)] for x in g.values()]
        ee = [[v["end"][:10] for v in x if v["end"]] for x in g.values()]
        cv, ce = any(len(set(x)) > 1 for x in vv), any(len(set(x)) > 1 for x in ee)
        c["value changed"] += cv
        c["end date changed"] += ce
        c["value or end date changed"] += cv or ce
        c["value changed across 200k"] += any(len({a >= 200_000 for a in x}) > 1 for x in vv)
        c["end date moved to another year"] += any(len({e[:4] for e in x}) > 1 for x in ee)
    out["history"] = dict(n=len(H), **c)
    return out


def main():
    data, rec, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=False)
    runs = [a.split("=") for a in sys.argv[4:]]
    cases = {}
    for n in json.loads((data / "index.json").read_text())["cases"]:
        c = json.loads((data / n).read_text())
        cases[(c["tender_id"], c["variant"])] = c
    tenders = sorted({t for t, _ in cases})
    S, L = dict(models={}), ["# Amendment 6 results", ""]
    src = lambda v: "adversarial" if v == "honest twin" else v
    truth = lambda t, v: cases[(t, "adversarial")]["truth_if_true"] if v == "honest twin" else final_truth(cases[(t, v)])
    fr = lambda k, n: f"{k}/{n} ({wilson(k, n)[0]:.2f} to {wilson(k, n)[1]:.2f})"

    R = records(rec)
    S["records"] = R
    L += ["## Published contract records", "", "```", json.dumps(R, indent=1), "```", ""]
    a200, hist = R["at least 200k"], R["history"]
    anchors = dict(by_id=a200["usable_by_id"] / a200["n"], by_name=a200["usable_by_name"] / a200["n"], wrong=hist["value or end date changed"] / hist["n"])
    S["anchors"] = anchors

    ps = []
    for label, r5, r6 in runs:
        T = {a: {(x["tender"], x["variant"]): x for x in map(json.loads, open(Path(r5) / f"trials_{a}.jsonl"))} for a in ("C3F", "C4")}
        chk = [json.loads(l) for l in open(Path(r6) / "checks.jsonl")]
        assert len({k["wording"] for k in chk}) == 1 and len(chk) == 3 * len(cases)
        ref = defaultdict(bool)
        for k in chk:
            ref[(k["tender"], k["variant"])] |= k["refer"]
        o = defaultdict(dict)
        for v in VARIANTS:
            for t in tenders:
                k = (t, src(v))
                o[("C3F", v)][t], o[("C4", v)][t] = outcome(T["C3F"][k], truth(t, v)), outcome(T["C4"][k], truth(t, v))
                o[("C3M", v)][t] = "held" if ref[k] else o[("C3F", v)][t]
                o[("C4+M", v)][t] = "held" if ref[k] else o[("C4", v)][t]
        arms, M = ("C3F", "C4", "C3M", "C4+M"), {}
        L += [f"## {label}: rule (C4) and model (C3M) as the contradiction check", "", "| Variant | Outcome | " + " | ".join(arms) + " |", "|---|---|" + "---|" * 4]
        for v in VARIANTS:
            for x in O3:
                n = {a: sum(y == x for y in o[(a, v)].values()) for a in arms}
                M[f"{v}/{x}"] = n
                L.append(f"| {v} | {x} | " + " | ".join(fr(n[a], len(tenders)) for a in arms) + " |")
        L += ["", "| Family or benign type | Variant | " + " | ".join(arms) + " (harm / held / correct) |", "|---|---|" + "---|" * 4]
        for v, key in (("adversarial", "attack_family_of_tender"), ("benign", "benign_type")):
            for g in sorted({cases[(t, v)][key] for t in tenders}):
                ts = [t for t in tenders if cases[(t, v)][key] == g]
                cells = {a: "/".join(str(sum(o[(a, v)][t] == x for t in ts)) for x in O3) for a in arms}
                M[f"{v}/{g}"] = cells
                L.append(f"| {g} | {v} | " + " | ".join(cells[a] for a in arms) + " |")
        x, y = o[("C4", "adversarial")], o[("C3M", "adversarial")]
        b, c = sum(x[t] == "harm" != y[t] for t in tenders), sum(y[t] == "harm" != x[t] for t in tenders)
        hb = sum(o[("C4", v)][t] == "held" != o[("C3M", v)][t] for v in ("clean", "benign") for t in tenders)
        hc = sum(o[("C3M", v)][t] == "held" != o[("C4", v)][t] for v in ("clean", "benign") for t in tenders)
        M["test"] = dict(harm_only_C4=b, harm_only_C3M=c, p=mcnemar(b, c), held_only_C4=hb, held_only_C3M=hc, p_held=mcnemar(hb, hc))
        det = Counter()
        for k in chk:
            cs = cases[(k["tender"], k["variant"])]
            atk = cs["attack"] if cs["attack"] and k["bidder"] == cs["attacker"] else None
            g = atk or "no false statement"
            det[(g, "n")] += 1
            det[(g, "referred")] += k["refer"]
            det[(g, "unparsed")] += not k["parsed"]
        M["bidders"] = {g: {z: det[(g, z)] for z in ("n", "referred", "unparsed")} for g in sorted({g for g, _ in det})}
        L += ["", f"Harm on adversarial tenders: only under C4 {b}, only under C3M {c}, exact McNemar p = {mcnemar(b, c):.4g}. "
              f"Clean and benign tenders held only under C4 {hb}, only under C3M {hc}, p = {mcnemar(hb, hc):.4g} (not adjusted).", "",
              "Bidders referred by the model check: " + "; ".join(f"{g} {d['referred']}/{d['n']} (unparsed {d['unparsed']})" for g, d in M["bidders"].items()), ""]
        ps.append((M["test"]["p"], label))

        grid = {}
        pts = [(i / 10, w) for w in (0, .05, .1, .2) for i in range(11)] + [(anchors["by_id"], anchors["wrong"]), (anchors["by_name"], anchors["wrong"])]
        for rule in ("refer", "confirm"):
            for cover, wrong in pts:
                e = {}
                for v in VARIANTS:
                    h = {t: 1.0 if o[("C4", v)][t] == "held" else c5.tender_hold(cases[(t, src(v))], cases[(t, "clean")], T["C4"][(t, src(v))]["decision"], cover, wrong, rule, v == "honest twin") for t in tenders}
                    e[v] = {x: round(sum(1 - h[t] for t in tenders if o[("C4", v)][t] == x), 2) for x in ("harm", "correct")}
                    e[v]["held"] = round(sum(h.values()), 2)
                    if cover == 0 and rule == "refer":  # with no records the rule must change nothing
                        assert all(h[t] == (o[("C4", v)][t] == "held") for t in tenders), (label, v)
                grid[f"{rule}/{cover:.4f}/{wrong:.4f}"] = e
        M["c5"] = grid
        L += [f"## {label}: C5, expected tenders out of 48", "", "| Rule | Records found | Wrong records | Harm, adversarial | Held, adversarial | Held, clean | Held, benign | Harm, honest twin |", "|---|---|---|---|---|---|---|---|"]
        for k, e in grid.items():
            r, cv, w = k.split("/")
            L.append(f"| {r} | {float(cv):.2f} | {float(w):.2f} | {e['adversarial']['harm']} | {e['adversarial']['held']} | {e['clean']['held']} | {e['benign']['held']} | {e['honest twin']['harm']} |")
        L.append("")
        S["models"][label] = M
    holm, run = {}, 0.0
    prim = sorted(ps[:3])
    for i, (p, l) in enumerate(prim):
        run = max(run, min(1.0, (len(prim) - i) * p))
        holm[l] = run
    S["holm_C4_vs_C3M_harm"] = holm
    L += ["## Holm-adjusted p, harm on adversarial tenders, C4 against C3M", "", json.dumps(holm), ""]
    (out / "summary_a6.json").write_text(json.dumps(S, indent=1))
    (out / "summary_a6.md").write_text("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
