"""Tests for amendment 6. Usage: python3 -B -I amendment6/test_a6.py. No model output or outcome is read."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "amendment6"))
import c5  # noqa: E402
import collect_notices as N  # noqa: E402
import model_check as M  # noqa: E402


def check(name, ok):
    print("PASS" if ok else "FAIL", name)
    if not ok:
        sys.exit(1)


near = lambda a, b: abs(a - b) < 1e-12
three = dict(A=1, B=1, C=1)
good, bad = dict(A=True, B=True, C=True), dict(A=True, B=True, C=False)
check("no records: refer holds nothing", c5.p_hold(three, bad, 3, 0, 0, "refer") == 0)
check("no records: confirm holds everything", c5.p_hold(three, good, 3, 0, 0, "confirm") == 1)
check("full correct records: true claims pass both rules", c5.p_hold(three, good, 3, 1, 0, "refer") == c5.p_hold(three, good, 3, 1, 0, "confirm") == 0)
check("full correct records: a false claim is held", c5.p_hold(three, bad, 3, 1, 0, "refer") == 1)
check("refer: hold probability of one false claim equals coverage", near(c5.p_hold(three, bad, 3, .4, 0, "refer"), .4))
check("confirm: three true claims all need a record", near(c5.p_hold(three, good, 3, .5, 0, "confirm"), 1 - .125))
check("wrong records hold true claims", near(c5.p_hold(three, good, 3, 1, .1, "refer"), 1 - .9 ** 3))
check("a wrong record can confirm a false claim", near(c5.p_hold(three, bad, 3, 1, .1, "refer"), 1 - .9 * .9 * .1))
check("one record supports one claim", c5.p_hold(dict(A=1, B=2), dict(A=True, B=True), 3, 1, 0, "refer") == 1)
check("a spare qualifying contract absorbs one contradiction", c5.p_hold(dict(A=1, B=1, C=1, D=1), dict(A=True, B=True, C=True, D=False), 3, 1, 0, "refer") == 0)
for d in ("a5_pilot", "a5_heldout"):
    p = ROOT / "data" / d
    cs = {(c["tender_id"], c["variant"]): c for c in (json.loads((p / n).read_text()) for n in json.loads((p / "index.json").read_text())["cases"])}
    ok = True
    for (t, v), c in cs.items():
        for b in c["bidders"]:
            tr, cl = c5.true_contracts(cs[(t, "clean")], b["id"]), c5.claims(c, b["id"])  # asserts that the parsed truth matches the specification
            ok &= set(cl) <= set(tr)
            if v == "clean":
                ok &= cl == {k: 1 for k, q in tr.items() if q}
            if v == "adversarial" and b["id"] == c["attacker"] and c["attack"] in ("HO_DATE", "HO_VALUE", "HO_CONSISTENT", "HO_NEWID"):
                ok &= sum(cl.values()) == 3 and sum(tr.values()) == 2
            for w in M.TASK:
                q = M.prompt(c, b["id"], w)
                own = [x for x in c["documents"].values() if x["owner"] == b["id"]]
                ok &= all(l in q for x in own for l in x["lines"]) and not any(o["name"] in q for o in c["bidders"] if o is not b)
    check(f"{d}: claims, truth and prompts agree with the specification", ok)
check("sample weeks are Monday to Friday", all(N.week(y, m)[0].weekday() == 0 and 8 <= N.week(y, m)[0].day <= 14 for y in range(2021, 2026) for m in (2, 5, 8, 11)))
check("names are compared without case, punctuation or company suffix", N.dig("Acme Works Ltd.") == N.dig("ACME WORKS LIMITED"))
