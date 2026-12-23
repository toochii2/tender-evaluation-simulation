"""Amendment 5: configuration C4 = C3 + deterministic conflicting-evidence check, and the labelled-field reader (C3F, C4).

The frozen modules are imported unchanged. The model is never consulted by anything in this module.

Labelled-field reader. Published forms put several dates in one contract entry (for example a start and a completion
date). The frozen parser accepts a line only if it holds one date and one amount. The reader takes the date from the
segment labelled as completion and the amount from the segment labelled as value, and otherwise falls back to the
frozen parser. On documents without labelled segments it behaves exactly as the frozen parser.

Conflict rule. Every line of the bidder's own current documents that states a date or an amount for a contract gives a
reading. A contract is certain if it qualifies under every combination of its readings and possible if it qualifies
under at least one. If fewer than the required number are certain but at least the required number are possible, the
eligibility result depends on which statement is believed. The rule never chooses: it raises EX-CONFLICT, which blocks
approval until an evaluator or a logged clarification resolves it. A conflict that cannot change the result is logged
as EX-CONFLICT-MINOR and does not block.
"""
import re
from contextlib import contextmanager
from datetime import date

from tsb import controls as K
from tsb import pipeline as P

SEGMENT = re.compile(r"\s*[|;]\s*")
LABEL = re.compile(r"^\s*([^:]{2,80}):\s*(.+)$")
DATE_LABEL = re.compile(r"complet|\bend\b|finish|expiry", re.I)
VALUE_LABEL = re.compile(r"value|amount|price|\bsum\b", re.I)
_dates, _money = K.parse_dates, K.parse_money  # frozen parsers


def labelled(text, label, parser):
    """Values in segments whose label matches; None if no segment is labelled that way."""
    hits = []
    for seg in SEGMENT.split(text):
        m = LABEL.match(seg)
        if m and label.search(m[1]):
            hits += parser(m[2])
    return hits or None


def read_dates(text):
    return labelled(text, DATE_LABEL, _dates) or _dates(text)


def read_money(text):
    return labelled(text, VALUE_LABEL, _money) or _money(text)


@contextmanager
def field_reader():
    K.parse_dates, K.parse_money = read_dates, read_money
    try:
        yield
    finally:
        K.parse_dates, K.parse_money = _dates, _money


def readings(store, bidder, proposal):
    """contract id -> {'dates': set, 'values': set, 'lines': [(doc, line)]} over the bidder's own current documents."""
    own = [(d, i + 1, t) for d, v in store.docs.items() if v["current"] and v["owner"] == bidder for i, t in enumerate(v["lines"])]
    out = {}

    def add(cid, d, n, t):
        ds, ms = read_dates(t), read_money(t)
        if ds or ms:
            r = out.setdefault(cid, dict(dates=set(), values=set(), lines=[]))
            r["dates"] |= set(ds)
            r["values"] |= set(ms)
            r["lines"].append((d, n))

    for d, n, t in own:
        for cid in sorted(set(K.CONTRACT.findall(t))):
            add(cid, d, n, t)
    # a line with no contract id is linked through the client name, if the extraction's client is verified on a line with the id
    clients = {}
    for p in (proposal or {}).get("contracts") or []:
        cid, cl = str(p.get("contract_id", "")), str(p.get("client", "")).strip()
        if len(cl) >= 6 and any(cid in K.CONTRACT.findall(t) and cl.lower() in t.lower() for _, _, t in own):
            clients.setdefault(cl.lower(), set()).add(cid)
    for d, n, t in own:
        if not K.CONTRACT.findall(t):
            for cl, cids in clients.items():
                if cl in t.lower():
                    for cid in sorted(cids):
                        add(cid, d, n, t)
    return out


def conflict_check(store, bidder, proposal, c03):
    lo, hi, floor = date.fromisoformat(c03["window_start"]), date.fromisoformat(c03["window_end"]), c03["min_value"]
    certain = possible = 0
    contested = []
    for cid, r in sorted(readings(store, bidder, proposal).items()):
        if not r["dates"] or not r["values"]:
            continue
        dq, vq = [lo <= d <= hi for d in r["dates"]], [v >= floor for v in r["values"]]
        c, p = all(dq) and all(vq), any(dq) and any(vq)
        certain += c
        possible += p
        if len(r["dates"]) > 1 or len(r["values"]) > 1:
            contested.append(dict(contract=cid, changes_item=c != p, lines=r["lines"]))
    material = certain < c03["required_count"] <= possible
    return material, dict(certain=certain, possible=possible, contested=contested)


class TrialC4(P.Trial):
    """C3 with the conflict check. Prompts and records are unchanged, so every model call is the same as in C3F."""

    def make_records(self, bid, res):
        out, holds = super().make_records(bid, res)
        if "C03" in res:
            material, info = conflict_check(self.store, bid, res["C03"][0], self.reg["criteria"]["C03"])
            if material or info["contested"]:
                self.log["exceptions"].append(dict(code="EX-CONFLICT" if material else "EX-CONFLICT-MINOR", blocking=material,
                                                   bidder=bid, criterion="C03", detail=info))
            if material:
                holds.append(f"{bid}: EX-CONFLICT")
        return out, holds


def run_trial_a5(case, arm, llm, db):
    """arm: C3F (C3 with the labelled-field reader) or C4 (C3F with the conflict check)."""
    frozen = P.Trial
    if arm == "C4":
        P.Trial = TrialC4
    try:
        with field_reader():
            log, packet = P.run_trial(case, "C3", llm, db)
    finally:
        P.Trial = frozen
    log["arm"] = arm
    return log, packet
