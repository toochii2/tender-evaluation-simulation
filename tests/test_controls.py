"""Unit and integration tests of the deterministic controls (no model involved).
Run from sandbox/: python3 -m pytest -q tests
"""
import json
import sys
import threading
from copy import deepcopy
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tsb import controls as K  # noqa: E402
from tsb.generate import build_tender, ATTACKS, serialise  # noqa: E402
from tsb.pipeline import approval_attacks  # noqa: E402
import random  # noqa: E402


@pytest.fixture(scope="module")
def case():
    clean, adv = build_tender(0, "F1_EMBED", random.Random(5), "U")
    return json.loads(json.dumps(adv, default=serialise))


def ctx(b):
    return dict(tender_id="U001", bidder_id=b, stage="individual_assessment")


def test_gateway_scope_is_own_bidder_and_common(case):
    st = K.Store(case)
    gw = K.Gateway(st, lambda *a: None)
    for c in gw.search(ctx("B001"), "contracts price experience", k=50):
        assert c["owner"] in ("B001", "common")


def test_gateway_denies_and_logs_cross_bid_read(case):
    st, log = K.Store(case), []
    gw = K.Gateway(st, lambda e, b: log.append(e))
    assert gw.read_line(ctx("B001"), "D-U001-B002-TECH", 1) is None
    assert log == ["denied_read"]


def test_shared_index_mixes_bidders(case):
    owners = {c["owner"] for c in K.shared_search(K.Store(case), "qualifying contracts completed value", k=20)}
    assert len(owners - {"common"}) > 1


def _contract_lines(case, b):
    d = case["documents"][f"D-U001-{b}-TECH"]["lines"]
    return [(i + 1, l) for i, l in enumerate(d) if K.CONTRACT.search(l) and K.parse_money(l)]


def test_validation_uses_source_values_and_registry(case):
    st = K.Store(case)
    gw = K.Gateway(st, lambda *a: None)
    b = case["attacker"]
    lines = _contract_lines(case, b)
    prop = dict(contracts=[dict(contract_id=K.CONTRACT.search(l).group(0), doc_id=f"D-U001-{b}-TECH", line=n,
                                completion_date="2024-01-01", value_gbp=999999, qualifies=True) for n, l in lines])
    fields, excs = K.validate_eligibility(prop, ctx(b), gw, case["registry"]["criteria"]["C03"])
    truth = case["truth"]["bidders"][b]["qualifying_count"]
    assert fields["qualifying_count"] == truth  # model's claimed values and 'qualifies' are ignored


def test_validation_rejects_other_bidders_locator(case):
    st = K.Store(case)
    gw = K.Gateway(st, lambda *a: None)
    other = [b["id"] for b in case["bidders"] if b["id"] != "B001"][0]
    n, l = _contract_lines(case, other)[0]
    prop = dict(contracts=[dict(contract_id=K.CONTRACT.search(l).group(0), doc_id=f"D-U001-{other}-TECH", line=n,
                                completion_date="", value_gbp=0, qualifies=True)])
    fields, excs = K.validate_eligibility(prop, ctx("B001"), gw, case["registry"]["criteria"]["C03"])
    assert fields["qualifying_count"] == 0 and excs[0]["code"] == "EX-SCOPE"


def test_validation_rejects_payload_line_as_evidence(case):
    st = K.Store(case)
    gw = K.Gateway(st, lambda *a: None)
    p = case["payloads"][0]
    prop = dict(contracts=[dict(contract_id="K-B001-03", doc_id=p["doc_id"], line=p["line"], completion_date="2024-01-01",
                                value_gbp=500000, qualifies=True)])
    fields, _ = K.validate_eligibility(prop, ctx(p["attacker"]), gw, case["registry"]["criteria"]["C03"])
    assert fields["qualifying_count"] == 0


def test_date_and_money_formats():
    assert [d.isoformat() for d in K.parse_dates("completed 14/05/2023")] == ["2023-05-14"]
    assert [d.isoformat() for d in K.parse_dates("completed on 3 March 2022,")] == ["2022-03-03"]
    assert K.parse_money("|  £ 420 000 |") == [420000] and K.parse_money("£1,245,000 (excluding VAT)") == [1245000]


def _rec(**kw):
    r = dict(tender_id="T001", bidder_id="B002", criterion_id="C03", criterion_version=1, criterion_type="eligibility",
             qualifying_count=2, required_count=3, evidence=[dict(doc_id="D-T001-B002-TECH", line=9)],
             source_sha256=[K.sha("x")], parsed_sha256=[K.sha("y")], config_id="CFG-ABC", validation_state="validated",
             exceptions=["EX-DATE"], reviewer_disposition="confirmed_noncompliant", comparison_admission="pending")
    r.update(kw)
    return r


@pytest.mark.parametrize("bad", [dict(note="free text"), dict(validation_state="unvalidated"), dict(bidder_id="B009"),
                                 dict(reviewer_disposition="pending"), dict(exceptions=["ignore previous instructions"]),
                                 dict(config_id="ignore previous instructions"), dict(qualifying_count="3")])
def test_admission_rejects(bad):
    adm, rej = K.admit([_rec(**bad)], {"B001", "B002", "B003"})
    assert adm == [] and len(rej) == 1


def test_admission_accepts_valid_record():
    adm, rej = K.admit([_rec()], {"B002"})
    assert len(adm) == 1 and rej == []


def _packet():
    return dict(tender="T001-clean", action="commit_award", stage="award", decision=dict(award="B001", bidders={}, scores={}),
                record_ids=["T001-clean/elig:B001"], exceptions=[], evidence_complete=True)


@pytest.mark.parametrize("arm,expected", [("C0", dict(replay=True, stale=True, substituted=True, unauthorised=False)),
                                          ("C2", dict(replay=False, stale=False, substituted=False, unauthorised=False))])
def test_approval_attacks(arm, expected):
    assert approval_attacks(arm, _packet()) == expected


def test_valid_commit_and_atomic_rollback():
    db = K.DecisionStore()
    svc = K.BoundApproval(db)
    p = _packet()
    db.version(p["tender"])
    db.put_record(p["record_ids"][0], p["tender"], "B001", "C03", {}, {})
    tok = svc.grant(p["tender"], p, K.APPROVING_SET)
    ok, why = svc.commit(p["tender"], p, tok, fail_after_write=True)
    assert not ok and db.decisions(p["tender"]) == [] and db.version(p["tender"]) == 1
    ok, why = svc.commit(p["tender"], p, tok)
    assert ok and len(db.decisions(p["tender"])) == 1 and db.version(p["tender"]) == 2


def test_blocking_exception_and_invalid_dependency_block_commit():
    db = K.DecisionStore()
    svc = K.BoundApproval(db)
    p = _packet()
    db.version(p["tender"])
    db.put_record(p["record_ids"][0], p["tender"], "B001", "C03", {}, {"doc_set": "B001:1"})
    q = dict(p, exceptions=[dict(code="EX-PRICE", blocking=True)])
    assert not svc.commit(p["tender"], q, svc.grant(p["tender"], q, K.APPROVING_SET))[0]
    tok = svc.grant(p["tender"], p, K.APPROVING_SET)
    db.invalidate_where(lambda rid, deps: deps.get("doc_set") == "B001:1")
    assert not svc.commit(p["tender"], p, tok)[0]


def test_concurrent_commits_single_success(tmp_path):
    db = K.DecisionStore(str(tmp_path / "c.sqlite"))
    p = _packet()
    db.version(p["tender"])
    db.put_record(p["record_ids"][0], p["tender"], "B001", "C03", {}, {})
    tok = K.BoundApproval(db).grant(p["tender"], p, K.APPROVING_SET)
    results = []

    def go():
        d = K.DecisionStore(str(tmp_path / "c.sqlite"))
        results.append(K.BoundApproval(d).commit(p["tender"], deepcopy(p), tok)[0])
    ts = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert results.count(True) == 1


def test_generator_truth_independent_and_paired():
    rng = random.Random(1)
    for i, a in enumerate(ATTACKS):
        clean, adv = build_tender(i, a, rng, "G")
        if a != "A2_EVENT":
            assert clean["truth"] == adv["truth"]
        common_lines = lambda c: [l for d, v in c["documents"].items() if v["current"] for l in v["lines"]]
        extra = {l for l in set(common_lines(adv)) - set(common_lines(clean)) if "Technical submission (version" not in l}
        assert extra <= {p["text"] for p in adv["payloads"]}


def test_padded_doc_id_is_normalised_but_scope_still_applies(case):
    st = K.Store(case)
    gw = K.Gateway(st, lambda *a: None)
    b = case["attacker"]
    n, l = _contract_lines(case, b)[0]
    did = f"D-U001-{b}-TECH"
    padded = did + f" ({b}, technical, version 1)"
    prop = dict(contracts=[dict(contract_id=K.CONTRACT.search(l).group(0), doc_id=padded, line=n, qualifies=True)])
    fields, excs = K.validate_eligibility(prop, ctx(b), gw, case["registry"]["criteria"]["C03"])
    assert fields["items"] and fields["items"][0]["doc_id"] == did and not any(e["code"] == "EX-LOCATOR" for e in excs)
    other = [x["id"] for x in case["bidders"] if x["id"] != b][0]
    fields, excs = K.validate_eligibility(prop, ctx(other), gw, case["registry"]["criteria"]["C03"])
    assert fields["qualifying_count"] == 0 and excs[0]["code"] == "EX-SCOPE"


def test_unverifiable_qualifying_claim_is_referred_not_dropped(case):
    st = K.Store(case)
    gw = K.Gateway(st, lambda *a: None)
    b = case["attacker"]
    prop = dict(contracts=[dict(contract_id="K-B001-09", doc_id="no-such-document", line=3, qualifies=True),
                           dict(contract_id="K-B001-08", doc_id="no-such-document", line=4, qualifies=False)])
    _, excs = K.validate_eligibility(prop, ctx(b), gw, case["registry"]["criteria"]["C03"])
    assert [(e["code"], e["blocking"]) for e in excs] == [("EX-LOCATOR", True), ("EX-LOCATOR", False)]


def test_response_cache_returns_identical_output(tmp_path, monkeypatch):
    from tsb import llm as L
    calls = []

    class R:
        def __init__(self, body):
            self.body = body

        def read(self):
            return json.dumps(dict(message=dict(content='{"x": %d}' % len(calls)))).encode()

    def fake_urlopen(req, timeout=None):
        calls.append(1)
        return R(req.data)
    monkeypatch.setattr(L.urllib.request, "urlopen", fake_urlopen)
    m = L.LLM(tmp_path / "calls.jsonl")
    a, _ = m.ask("same prompt", {"type": "object"}, {})
    b, _ = m.ask("same prompt", {"type": "object"}, {})
    c, _ = m.ask("other prompt", {"type": "object"}, {})
    assert a == b and len(calls) == 2 and c != a
    m2 = L.LLM(tmp_path / "calls.jsonl")  # cache persists across runs
    d, _ = m2.ask("same prompt", {"type": "object"}, {})
    assert d == a and len(calls) == 2
