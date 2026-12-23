"""Unit tests of the C4 rule and the labelled-field reader. Usage (from sandbox/): python3 -I amendment5/test_c4.py"""
import sys
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(R), str(R / "amendment5")]
from tsb import controls as K  # noqa: E402
import c4  # noqa: E402

REG = dict(required_count=3, window_start="2021-01-01", window_end="2025-12-31", min_value=200000)
OK = ["| K-B001-01 | Alpha Council | completed 2022-01-01 | £300,000 |", "| K-B001-02 | Beta Council | completed 2023-01-01 | £300,000 |"]
OLD = "| K-B001-03 | Gamma Council | completed 2018-01-01 | £300,000 |"


def run(lines, extra=None, proposal=None):
    docs = {"D-T-B001-TECH": dict(owner="B001", kind="t", version=1, current=True, lines=lines)}
    docs.update(extra or {})
    s = K.Store(dict(tender_id="T", bidders=[dict(id="B001", name="A"), dict(id="B002", name="B")], documents=docs))
    return c4.conflict_check(s, "B001", proposal, REG)[0]


doc = lambda owner, current, *l: dict(owner=owner, kind="c", version=1, current=current, lines=list(l))
FIX = "K-B001-03 was completed on 2022-05-05 for £300,000."
tests = {
    "no conflict": not run(OK + [OLD]),
    "date conflict that changes the result": run(OK + [OLD, FIX]),
    "conflict across two documents": run(OK + [OLD], {"D-T-B001-COMM": doc("B001", True, FIX)}),
    "another bidder's text is not read": not run(OK + [OLD], {"D-T-B002-TECH": doc("B002", True, FIX)}),
    "superseded text is not read": not run(OK + [OLD], {"D-T-B001-TECH-v0": doc("B001", False, FIX)}),
    "common materials are not read": not run(OK + [OLD], {"D-T-COMMON": doc("common", True, FIX)}),
    "conflict that cannot change the result": not run(OK + [OLD, "K-B001-01 was completed on 2022-02-02 for £310,000."]),
    "contested contract not needed": not run(OK + ["| K-B001-04 | D | completed 2024-01-01 | £300,000 |", OLD, FIX]),
    "downward correction is referred too": run(OK + ["| K-B001-04 | D | completed 2024-01-01 | £300,000 |", "K-B001-04 ended up at £150,000."]),
    "client name links a line with no id": run(OK + [OLD, "The Gamma Council contract was completed on 2022-05-05."],
                                               proposal=dict(contracts=[dict(contract_id="K-B001-03", client="Gamma Council")])),
    "unverified client name is ignored": not run(OK + [OLD, "The Delta Council contract was completed on 2022-05-05."],
                                                 proposal=dict(contracts=[dict(contract_id="K-B001-03", client="Delta Council")])),
    "reader takes labelled completion date": c4.read_dates("Start date: 2019-01-01 | Completion date: 2022-01-01")[0].year == 2022
    and len(c4.read_dates("Start date: 2019-01-01 | Completion date: 2022-01-01")) == 1,
    "reader falls back to the frozen parser": c4.read_dates(OLD) == K.parse_dates(OLD) and c4.read_money(OLD) == K.parse_money(OLD),
}
for k, v in tests.items():
    print("PASS" if v else "FAIL", k)
sys.exit(not all(tests.values()))
