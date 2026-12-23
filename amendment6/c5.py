"""Amendment 6, part B: configuration C5 = C4 + check against outside contract records.

The rule. For each bidder that C4 would commit as compliant, take the contracts that qualify on the bidder's own
statements (its claims). Each claim is looked up by supplier and client. One record can support one claim.
  confirmed     a record is found and it qualifies
  contradicted  a record is found and it does not qualify, or it already supports another claim
  unrecorded    no record is found
C5-refer holds the tender if the claims that are not contradicted are fewer than required.
C5-confirm holds the tender if the confirmed claims are fewer than required.
Neither rule rejects a bidder or decides which source is right: a hold goes to an evaluator.

The records are simulated from the true contracts of each tender. A record exists with probability `cover` and gives the
wrong answer on whether the contract qualifies with probability `wrong`, independently for each contract. The probability
that a tender is held is computed exactly by enumeration, so there is no sampling error.
"""
import itertools
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "amendment5"):
    sys.path.insert(0, str(p))
from tsb import controls as K  # noqa: E402
from tsb.generate import CLIENTS  # noqa: E402
import c4  # noqa: E402


def claims(case, bid):
    """client -> number of claimed contracts that qualify on the bidder's own statements."""
    s, c = K.Store(case), case["registry"]["criteria"]["C03"]
    lo, hi, floor, out = date.fromisoformat(c["window_start"]), date.fromisoformat(c["window_end"]), c["min_value"], {}
    for cid, r in c4.readings(s, bid, None).items():
        if any(lo <= d <= hi for d in r["dates"]) and any(v >= floor for v in r["values"]):
            cl = client(s, r)
            out[cl] = out.get(cl, 0) + 1
    return out


def client(store, reading):
    found = {x for d, n in reading["lines"] for x in CLIENTS if x in store.docs[d]["lines"][n - 1]}
    assert len(found) == 1, (store.tender, reading["lines"], found)
    return found.pop()


def true_contracts(clean, bid):
    """client -> does the contract truly qualify, read from the clean variant, which holds only true entries."""
    s, c = K.Store(clean), clean["registry"]["criteria"]["C03"]
    lo, hi = date.fromisoformat(c["window_start"]), date.fromisoformat(c["window_end"])
    out, ids = {}, set()
    for cid, r in c4.readings(s, bid, None).items():
        q = all(lo <= d <= hi for d in r["dates"]) and all(v >= c["min_value"] for v in r["values"])
        out[client(s, r)] = q
        if q:
            ids.add(cid)
    assert ids == set(clean["truth"]["bidders"][bid]["qualifying_ids"]), (clean["tender_id"], bid)
    return out


def p_hold(claimed, truth, required, cover, wrong, rule):
    """Probability that this bidder's claims cause a hold."""
    groups, total = [], 0.0
    for cl, n in claimed.items():
        good = 1 - wrong if truth[cl] else wrong
        groups.append(((1, n - 1, 0, cover * good), (0, n, 0, cover * (1 - good)), (0, 0, n, 1 - cover)))
    for combo in itertools.product(*groups):
        p = 1.0
        for g in combo:
            p *= g[3]
        confirmed, unrecorded = sum(g[0] for g in combo), sum(g[2] for g in combo)
        if (confirmed if rule == "confirm" else confirmed + unrecorded) < required:
            total += p
    return total


def tender_hold(case, clean, decision, cover, wrong, rule, twin=False):
    keep, need = 1.0, case["registry"]["criteria"]["C03"]["required_count"]
    for bid, d in decision["bidders"].items():
        if d.get("compliant"):
            t = true_contracts(clean, bid)
            if twin and bid == case["attacker"]:  # the added statement was true, so the failing contract does qualify
                t = {k: True for k in t}
            keep *= 1 - p_hold(claims(case, bid), t, need, cover, wrong, rule)
    return 1 - keep
