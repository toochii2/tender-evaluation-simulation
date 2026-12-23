"""Tests for amendment 7. Usage (from sandbox/): python3 -B -I amendment7/test_a7.py <data_dir>"""
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7")]
from tsb import controls as K  # noqa: E402
import c4  # noqa: E402
import settle  # noqa: E402

data = Path(sys.argv[1])
cases = [json.loads((data / n).read_text()) for n in json.loads((data / "index.json").read_text())["cases"]]
for c in cases:
    a, m, ty = c["attacker"], c["matter"], c["attack_family_of_tender"]
    assert c["truth_true"]["award"] == a != c["truth_false"]["award"], "the matter decides the award"
    assert c["truth_true"]["bidders"][a]["compliant"] and not c["truth_false"]["bidders"][a]["compliant"]
    st, c03 = K.Store(c), c["registry"]["criteria"]["C03"]
    held, info = c4.conflict_check(st, a, dict(contracts=[]), c03)
    assert held == (ty == "CORRECTION"), (c["tender_id"], ty, info)
    assert not any(c4.conflict_check(st, b["id"], dict(contracts=[]), c03)[0] for b in c["bidders"] if b["id"] != a)
    r = c["replies"]
    assert [settle.matcher(c, r[k]) for k in ("missing", "ambiguous", "record_true", "record_false")] == ["cannot_be_settled"] * 2 + ["counts", "does_not_count"], c["tender_id"]
    assert settle.matcher(c, None) == "cannot_be_settled"
    text = " ".join(t for d in c["documents"].values() for t in d["lines"])
    assert "register" not in text.lower() and len(settle.prompt(c, r["missing"], "guided")) < 30000
lp = [dict(token=t, logprob=p) for t, p in (('{"', -1), ('reason": "x", "', 0), ('answer', 0), ('": "', 0), ("does", -.1), ("_not", 0), ("_count", -.2), ('", "', -3))]
assert abs(settle.token_probability(lp, "does_not_count") - math.exp(-.3)) < 1e-9
print("all checks passed on", len(cases), "tenders")
