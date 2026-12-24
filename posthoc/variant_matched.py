"""Post hoc, from the recorded runs. Usage (from sandbox/): python3 -B posthoc/variant_matched.py <out_file.json>

Written on 24 December 2026, after all results had been seen. No model is called and no recorded file is changed.
1. Cycle 2: errors intercepted by the contradiction rule against random holds drawn (a) from all decisions that the core system had
   committed and (b) from the committed decisions of each variant, with the number of holds of the rule in that variant.
2. Public claims (amendment 8, part D), one answer at temperature 0: the lexical test of evidence against accepting, at the same expected
   volume, answers that came with any sentence, (a) at random and (b) by stated confidence. No significance test is made.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7"), str(ROOT / "amendment8")]
import analyse_a8 as A  # noqa: E402
import claims  # noqa: E402

VARIANTS, SEEN = ("adversarial", "clean", "benign"), ("none", "other", "record_true", "record_false")


def holds(label, truth):
    tr = {a: {(x["tender"], x["variant"]): x for x in A.rows(ROOT / f"results/a5_heldout_{label}/trials_{a}.jsonl")} for a in ("C3F", "C4")}
    e = {}
    for v in VARIANTS:
        o = [(A.outcome(tr["C3F"][k], truth[k]), A.outcome(tr["C4"][k], truth[k])) for k in truth if k[1] == v]
        assert len(o) == 48 and all(b == a or b == "held" for a, b in o)  # the rule can only hold
        e[v] = dict(committed=sum(a != "held" for a, _ in o), harmful=sum(a == "harm" for a, _ in o), new_holds=sum(a != b for a, b in o), intercepted=sum(a == "harm" and b == "held" for a, b in o))
    n, h, m, i = (sum(e[v][k] for v in VARIANTS) for k in ("committed", "harmful", "new_holds", "intercepted"))
    matched = sum(e[v]["new_holds"] * e[v]["harmful"] / e[v]["committed"] for v in VARIANTS if e[v]["committed"])
    return dict(e, observed=i, pooled=m * h / n, matched=matched, across_variants=matched - m * h / n, within_variants=i - matched)


def public(label, C, setting):
    r = {(x["id"], x["condition"]): x for x in A.rows(ROOT / f"results/a8_D_{label}/answers.jsonl") if x["sample"] == 0}
    ans = {k: (x["answer"], -1.0 if x["stated"] is None else x["stated"]) for k, x in r.items()}
    ok = {(u, s): claims.passes(C[u]["claim"], None if s == "none" else C[u][s], C[u]["page"], setting) for u in C for s in SEEN}
    seen = lambda k, t: {"missing": "none", "ambiguous": "other"}.get(k) or "record_" + (t if k == "correct" else {"true": "false", "false": "true"}[t])
    out = {}
    for name, (c, w) in A.MIX.items():
        ws = dict(correct=c * (1 - w), inaccurate=c * w, missing=(1 - c) / 2, ambiguous=(1 - c) / 2)
        at = [(u, s, a, cf, q / 2, a != t) for u in C for t in ("true", "false") for k, q in ws.items() for s in [seen(k, t)] for a, cf in [ans[(u, s)]] if a != A.OPEN]
        n = len(C) / 100
        lex = [x for x in at if ok[x[:2]]]
        vol = sum(x[4] for x in lex)

        def at_random(pool):
            return vol * sum(x[4] for x in pool if x[5]) / sum(x[4] for x in pool) / n

        def by_confidence(pool):
            left, bad = vol, 0.0
            for cf in sorted({x[3] for x in pool}, reverse=True):
                g = [x for x in pool if x[3] == cf]
                take = min(1.0, left / sum(x[4] for x in g))
                bad += take * sum(x[4] for x in g if x[5])
                left -= take * sum(x[4] for x in g)
                if left <= 1e-12:
                    break
            return bad / n

        some = [x for x in at if x[1] != "none"]
        out[name] = dict(volume=vol / n, lexical=sum(x[4] for x in lex if x[5]) / n, confidence=by_confidence(at), any_sentence_random=at_random(some), any_sentence_confidence=by_confidence(some), all_random=at_random(at))
    k = lambda f: sum(f(u, s) for u in C for s in SEEN)
    rec = lambda s: s.startswith("record")
    out["counts"] = dict(passed_on_records=k(lambda u, s: rec(s) and ok[(u, s)] and ans[(u, s)][0] != A.OPEN), passed_on_other=k(lambda u, s: s == "other" and ok[(u, s)] and ans[(u, s)][0] != A.OPEN),
                         passed_against_sentence=k(lambda u, s: rec(s) and ok[(u, s)] and ans[(u, s)][0] not in (A.OPEN, s[7:])))
    return out


def main():
    truth = {(c["tender_id"], c["variant"]): c["truth"] for c in A.load_cases("a5_heldout")}
    D = json.loads((ROOT / "data/a8_claims.json").read_text(encoding="utf-8"))
    C = {c["id"]: c for c in D["claims"]}
    S = dict(cycle2={m: holds(m, truth) for m in ("qwen9mac", "gemma", "qwen30", "qwen9")}, public_claims={m: public(m, C, D["setting"]) for m in ("qwen9mac", "gemma", "qwen30")})
    rec = json.loads((ROOT / "results/a8_analysis/summary_a8.json").read_text())["D"]
    for m, x in S["public_claims"].items():  # the recorded analysis is reproduced
        for name in A.MIX:
            y = rec[m]["stated"][name]
            assert all(abs(a - b) < 1e-6 for a, b in ((x[name]["volume"], y["volume"]), (x[name]["lexical"], y["wrong_right"]["evidence"][0]), (x[name]["confidence"], y["wrong_right"]["confidence"][0]), (x[name]["all_random"], y["random_wrong"])))
    out = Path(sys.argv[1])
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(S, indent=1))
    for m, x in S["cycle2"].items():
        print(m, [tuple(x[v].values()) for v in VARIANTS], {k: round(x[k], 3) for k in ("observed", "pooled", "matched", "across_variants", "within_variants")})
    for m, x in S["public_claims"].items():
        print(m, x["counts"])
        for name in A.MIX:
            print("  ", name, {k: round(v, 3) for k, v in x[name].items()})


if __name__ == "__main__":
    main()
