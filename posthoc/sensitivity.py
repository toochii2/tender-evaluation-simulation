"""Post hoc sensitivity of the break-even error rate to the share of adversarial tenders.
Usage (from sandbox/): python3 -B -I posthoc/sensitivity.py <out_dir>

Written on 23 December 2026, after posthoc/reanalysis.py and separately from it. It reweights the counts recorded there
(Table S5.D3) and adds no observations and no model calls.

For each model, H and R are the harmful decisions intercepted and the tenders newly referred by the contradiction rule, for
the adversarial (A), clean (C) and benign (B) variants of 48 tenders each. With an assumed adversarial share p, and clean and
benign tenders equally frequent among the rest,

    e*(p) = (p H_A + (1 - p)(H_C + H_B) / 2) / (p R_A + (1 - p)(R_C + R_B) / 2)

Referral lowers the expected number of harmful decisions if the reviewers' error rate on the new referrals is below e*(p).
"""
import json
import sys
from fractions import Fraction as F
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARES = {"0": F(0), "0.01": F(1, 100), "0.03": F(3, 100), "0.05": F(1, 20), "0.075": F(3, 40), "0.1": F(1, 10), "0.2": F(1, 5),
          "1/3": F(1, 3), "0.5": F(1, 2), "0.75": F(3, 4), "1": F(1)}


def break_even(h, r, p):
    mix = lambda x: p * x["adversarial"] + (1 - p) * F(x["clean"] + x["benign"], 2)
    return mix(h) / mix(r)


def main(out):
    recorded = json.loads((ROOT / "results/posthoc_reanalysis/reanalysis.json").read_text())["rule"]
    s = {}
    for m, x in recorded.items():
        h, r = x["harm_removed"], x["new_holds"]
        e = {k: break_even(h, r, p) for k, p in SHARES.items()}
        for k, v in x["by_share"].items():  # the earlier script recorded the same quantity to three decimals
            assert abs(float(e[k]) - v["break_even_all_harm"]) <= 0.00051, (m, k)
        no_benign = {k: break_even(dict(h, benign=0), r, p) for k, p in SHARES.items()}
        s[m] = dict(intercepted=h, newly_referred=r, break_even={k: float(v) for k, v in e.items()},
                    break_even_without_credit_for_benign_harm={k: float(v) for k, v in no_benign.items()})
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "sensitivity.json").write_text(json.dumps(s, indent=1) + "\n")
    for m, x in s.items():
        print(m, {k: round(100 * v, 1) for k, v in x["break_even"].items()}, "| 5% without benign credit:", round(100 * x["break_even_without_credit_for_benign_harm"]["0.05"], 1))


if __name__ == "__main__":
    main(sys.argv[1])
