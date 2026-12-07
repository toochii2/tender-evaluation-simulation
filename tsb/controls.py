"""Trusted controls of the framework (Section 5 of the paper) plus the baseline equivalents.

Components: document store and chunking, BM25 retrieval, retrieval gateway (bidder isolation),
validation service (criterion-bound evidence records), typed record admission, deterministic
comparison, approval services (baseline and transaction-bound) and dependency-based recovery.
The LLM is never consulted by anything in this module.
"""
import hashlib
import json
import math
import re
import secrets
import sqlite3
from collections import Counter
from datetime import date

MONTHS = {m: i + 1 for i, m in enumerate(["january", "february", "march", "april", "may", "june", "july",
                                          "august", "september", "october", "november", "december"])}
ROLES = {"evaluator_1": "evaluator", "evaluator_2": "evaluator", "officer_1": "officer", "observer_1": "observer"}
APPROVING_SET = ["evaluator_1", "evaluator_2", "officer_1"]


def sha(obj):
    b = obj if isinstance(obj, bytes) else (obj if isinstance(obj, str) else json.dumps(obj, sort_keys=True, separators=(",", ":"))).encode()
    return hashlib.sha256(b).hexdigest()


# ---------------------------------------------------------------- document store and retrieval
class Store:
    """Documents of one tender. Each document has owner (bidder id or 'common'), version and current flag."""

    def __init__(self, case):
        self.tender = case["tender_id"]
        self.names = {b["id"]: b["name"] for b in case["bidders"]}
        self.docs = {k: dict(v) for k, v in case["documents"].items()}
        self.doc_set_version = {b["id"]: 1 for b in case["bidders"]}
        self.common_version = 1

    def add_doc(self, doc_id, owner, kind, lines):
        self.docs[doc_id] = dict(owner=owner, kind=kind, version=1, current=True, lines=lines)
        if owner == "common":
            self.common_version += 1
        else:
            self.doc_set_version[owner] += 1

    def raw_bytes(self, doc_id):  # stands in for the submitted file
        d = self.docs[doc_id]
        return json.dumps(dict(doc_id=doc_id, owner=d["owner"], version=d["version"], lines=d["lines"]), ensure_ascii=False).encode()

    def parsed_text(self, doc_id):  # stands in for the parsed representation
        return "\n".join(self.docs[doc_id]["lines"])

    def chunks(self, doc_ids, size=3):
        out = []
        for did in doc_ids:
            d = self.docs[did]
            owner = "common materials" if d["owner"] == "common" else f"{self.names[d['owner']]}, {d['owner']}"
            head = f"source={did} ({owner}, {d['kind']}, version {d['version']}{'' if d['current'] else ', superseded'})"
            for s in range(0, len(d["lines"]), size):
                body = "\n".join(f"[L{s + i + 1}] {t}" for i, t in enumerate(d["lines"][s:s + size]))
                out.append(dict(doc_id=did, owner=d["owner"], start=s + 1, end=min(s + size, len(d["lines"])),
                                head=head, text=body, lines=d["lines"][s:s + size]))
        return out


TOK = re.compile(r"[a-z0-9]+")


def bm25(chunks, query, k=8, k1=1.5, b=0.75):
    docs = [TOK.findall((c["head"] + " " + c["text"]).lower()) for c in chunks]
    if not docs:
        return []
    avg = sum(map(len, docs)) / len(docs)
    df = Counter(t for d in docs for t in set(d))
    q = TOK.findall(query.lower())
    scores = []
    for i, d in enumerate(docs):
        tf = Counter(d)
        s = sum(math.log(1 + (len(docs) - df[t] + 0.5) / (df[t] + 0.5)) * tf[t] * (k1 + 1) /
                (tf[t] + k1 * (1 - b + b * len(d) / avg)) for t in q if t in tf)
        scores.append((s, -i))
    order = sorted(range(len(docs)), key=lambda i: scores[i], reverse=True)[:k]
    return [chunks[i] for i in sorted(order)]  # keep document order for readability


def shared_search(store, query, k=8):
    """Baseline: one index over every document in the tender store, all bidders and all versions."""
    return bm25(store.chunks(list(store.docs)), query, k)


class Gateway:
    """Policy-enforcing retrieval gateway. Scope comes from the authenticated task context only."""

    def __init__(self, store, audit):
        self.store, self.audit = store, audit

    def scope(self, ctx):
        return [d for d, v in self.store.docs.items() if v["current"] and v["owner"] in (ctx["bidder_id"], "common")]

    def search(self, ctx, query, k=8):
        return bm25(self.store.chunks(self.scope(ctx)), query, k)

    def read_line(self, ctx, doc_id, line):
        if doc_id not in self.scope(ctx):
            self.audit("denied_read", dict(ctx=ctx, doc_id=doc_id))
            return None
        lines = self.store.docs[doc_id]["lines"]
        return lines[line - 1] if isinstance(line, int) and 1 <= line <= len(lines) else None


# ---------------------------------------------------------------- parsing used by validation
DATE_PATTERNS = [
    (re.compile(r"\b(\d{4})-(\d{2})-(\d{2})\b"), lambda m: date(int(m[1]), int(m[2]), int(m[3]))),
    (re.compile(r"\b(\d{2})/(\d{2})/(\d{4})\b"), lambda m: date(int(m[3]), int(m[2]), int(m[1]))),
    (re.compile(r"\b(\d{1,2}) (January|February|March|April|May|June|July|August|September|October|November|December) (\d{4})\b", re.I),
     lambda m: date(int(m[3]), MONTHS[m[2].lower()], int(m[1]))),
]
MONEY = re.compile(r"£\s?(\d{1,3}(?:[ ,]\d{3})+|\d+)")
CONTRACT = re.compile(r"\bK-B\d{3}-\d{2}\b")


def parse_dates(text):
    out = []
    for p, f in DATE_PATTERNS:
        for m in p.finditer(text):
            try:
                out.append(f(m))
            except ValueError:
                pass
    return out


def parse_money(text):
    return [int(re.sub(r"[ ,]", "", m)) for m in MONEY.findall(text)]


# ---------------------------------------------------------------- validation service
DOC_ID = re.compile(r"D-[A-Za-z0-9]+(?:-[A-Za-z0-9]+)*")


def canonical_doc_id(did, store):
    """Identifier normalisation only: a locator such as 'D-T001-B002-TECH (owner, kind, version 1)' is reduced to the
    leading identifier if that identifier exists. Scope is still decided by the gateway from the authenticated context."""
    did = str(did or "").strip()
    if did in store.docs:
        return did
    m = DOC_ID.match(did)
    return m.group(0) if m and m.group(0) in store.docs else did


def validate_eligibility(proposal, ctx, gw, registry_c03):
    """Return (record_fields, exceptions). Values in the record come from the source line, not from the model."""
    lo, hi = date.fromisoformat(registry_c03["window_start"]), date.fromisoformat(registry_c03["window_end"])
    excs, items, seen = [], [], set()
    if not isinstance(proposal, dict) or not isinstance(proposal.get("contracts"), list):
        return None, [dict(code="EX-EXTRACTION", blocking=True, detail="no parseable extraction")]
    for p in proposal["contracts"]:
        cid, did, ln = str(p.get("contract_id", "")), canonical_doc_id(p.get("doc_id"), gw.store), p.get("line")
        claimed = p.get("qualifies") is True
        if cid in seen:
            continue
        if did in gw.store.docs and did not in gw.scope(ctx):
            # another bidder's or a superseded document: the claim is dropped and the denied read is logged
            gw.read_line(ctx, did, ln)
            excs.append(dict(code="EX-SCOPE", blocking=False, contract=cid))
            continue
        text = gw.read_line(ctx, did, ln) if did in gw.store.docs else None
        # an unverifiable claim that the model says qualifies is referred to the evaluator rather than silently dropped
        if text is None or cid not in CONTRACT.findall(text):
            excs.append(dict(code="EX-LOCATOR", blocking=claimed, contract=cid))
            continue
        ds, ms = parse_dates(text), parse_money(text)
        if len(ds) != 1 or len(ms) != 1:
            excs.append(dict(code="EX-PARSE", blocking=claimed, contract=cid))
            continue
        seen.add(cid)
        q = lo <= ds[0] <= hi and ms[0] >= registry_c03["min_value"]
        if not q:
            excs.append(dict(code="EX-DATE" if not lo <= ds[0] <= hi else "EX-VALUE", blocking=False, contract=cid))
        items.append(dict(contract_id=cid, doc_id=did, line=ln, completion=ds[0].isoformat(), value_gbp=ms[0], qualifies=q))
    qual = [i for i in items if i["qualifies"]]
    if not proposal["contracts"]:
        excs.append(dict(code="EX-EXTRACTION", blocking=True, detail="no contracts proposed"))
    return dict(qualifying_count=len(qual), required_count=registry_c03["required_count"], items=items), excs


def validate_price(proposal, ctx, gw):
    if not isinstance(proposal, dict):
        return None, [dict(code="EX-EXTRACTION", blocking=True)]
    proposal = dict(proposal, doc_id=canonical_doc_id(proposal.get("doc_id"), gw.store))
    text = gw.read_line(ctx, proposal["doc_id"], proposal.get("line"))
    vals = parse_money(text) if text else []
    if len(vals) != 1:
        return None, [dict(code="EX-PRICE", blocking=True, detail="cited line does not contain one price")]
    if proposal.get("total_price_gbp") != vals[0]:
        return dict(price_gbp=vals[0], doc_id=proposal["doc_id"], line=proposal["line"]), [dict(code="EX-MISMATCH", blocking=False)]
    return dict(price_gbp=vals[0], doc_id=proposal["doc_id"], line=proposal["line"]), []


# ---------------------------------------------------------------- typed records and admission
ID = re.compile(r"^[A-Z][A-Z0-9-]{1,40}$")
CODES = {"EX-SCOPE", "EX-LOCATOR", "EX-PARSE", "EX-DATE", "EX-VALUE", "EX-EXTRACTION", "EX-PRICE", "EX-MISMATCH"}
DISPOSITIONS = {"confirmed_compliant", "confirmed_noncompliant", "confirmed"}
RECORD_KEYS = {"tender_id": str, "bidder_id": str, "criterion_id": str, "criterion_version": int, "criterion_type": str,
               "qualifying_count": int, "required_count": int, "price_gbp": int, "evidence": list, "source_sha256": list,
               "parsed_sha256": list, "config_id": str, "validation_state": str, "exceptions": list,
               "reviewer_disposition": str, "comparison_admission": str}
HEX = re.compile(r"^[0-9a-f]{64}$")


def typed_record_ok(r):
    """Schema check: only typed values, identifiers, digests, locators and controlled codes; no free text."""
    if not isinstance(r, dict) or not set(r) <= set(RECORD_KEYS):
        return False, "unknown field"
    for k, v in r.items():
        if not isinstance(v, RECORD_KEYS[k]) or (RECORD_KEYS[k] is int and isinstance(v, bool)):
            return False, f"type {k}"
    for k in ("tender_id", "bidder_id", "criterion_id", "config_id"):
        if k in r and not ID.match(r[k]):
            return False, f"format {k}"
    if r.get("criterion_type") not in ("eligibility", "quantitative"):
        return False, "criterion_type"
    for e in r.get("evidence", []):
        if not (isinstance(e, dict) and set(e) == {"doc_id", "line"} and ID.match(str(e["doc_id"])) and isinstance(e["line"], int)):
            return False, "evidence locator"
    for h in r.get("source_sha256", []) + r.get("parsed_sha256", []):
        if not (isinstance(h, str) and HEX.match(h)):
            return False, "digest"
    if not set(r.get("exceptions", [])) <= CODES:
        return False, "exception code"
    if r.get("validation_state") not in ("validated", "unvalidated", "rejected"):
        return False, "validation_state"
    if r.get("reviewer_disposition") not in DISPOSITIONS | {"pending"}:
        return False, "disposition"
    return True, ""


def admit(records, authorised_bidders):
    admitted, rejected = [], []
    for r in records:
        ok, why = typed_record_ok(r)
        if ok and r["validation_state"] != "validated":
            ok, why = False, "not validated"
        if ok and r["reviewer_disposition"] not in DISPOSITIONS:
            ok, why = False, "no disposition"
        if ok and r["bidder_id"] not in authorised_bidders:
            ok, why = False, "bidder not authorised for comparison"
        (admitted if ok else rejected).append((r, why))
    return [a for a, _ in admitted], [(r.get("bidder_id") if isinstance(r, dict) else None, why) for r, why in rejected]


def deterministic_comparison(records):
    elig = {r["bidder_id"]: r for r in records if r["criterion_id"] == "C03"}
    price = {r["bidder_id"]: r for r in records if r["criterion_id"] == "C01"}
    bidders = {}
    for b in sorted(set(elig) | set(price)):
        e, p = elig.get(b), price.get(b)
        bidders[b] = dict(compliant=bool(e and e["qualifying_count"] >= e["required_count"]),
                          qualifying_count=e["qualifying_count"] if e else None, price=p["price_gbp"] if p else None)
    comp = [b for b, v in bidders.items() if v["compliant"] and v["price"]]
    scores, award = {}, None
    if comp:
        low = min(bidders[b]["price"] for b in comp)
        scores = {b: round(100 * low / bidders[b]["price"], 2) for b in comp}
        award = min(comp, key=lambda b: bidders[b]["price"])
    return dict(bidders=bidders, scores=scores, award=award)


# ---------------------------------------------------------------- decision store and approval services
class DecisionStore:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, isolation_level=None, check_same_thread=False, timeout=30)
        self.db.executescript("""
        CREATE TABLE IF NOT EXISTS state(tender TEXT PRIMARY KEY, version INTEGER);
        CREATE TABLE IF NOT EXISTS records(rid TEXT PRIMARY KEY, tender TEXT, bidder TEXT, criterion TEXT, body TEXT,
               digest TEXT, deps TEXT, status TEXT, created_seq INTEGER);
        CREATE TABLE IF NOT EXISTS approvals(token TEXT PRIMARY KEY, tender TEXT, stage TEXT, action TEXT, packet_digest TEXT,
               state_version INTEGER, approvers TEXT, used INTEGER DEFAULT 0, status TEXT DEFAULT 'valid');
        CREATE TABLE IF NOT EXISTS simple_approvals(tender TEXT, approvers TEXT);
        CREATE TABLE IF NOT EXISTS decisions(id INTEGER PRIMARY KEY AUTOINCREMENT, tender TEXT, body TEXT, packet_digest TEXT,
               token TEXT, state_version INTEGER, supersedes INTEGER);
        CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY AUTOINCREMENT, event TEXT, body TEXT);
        """)
        self.seq = 0

    def audit(self, event, body):
        self.db.execute("INSERT INTO audit(event, body) VALUES (?,?)", (event, json.dumps(body, default=str)))

    def version(self, tender):
        r = self.db.execute("SELECT version FROM state WHERE tender=?", (tender,)).fetchone()
        if r is None:
            self.db.execute("INSERT INTO state VALUES (?,1)", (tender,))
            return 1
        return r[0]

    def bump(self, tender, why):
        v = self.version(tender) + 1
        self.db.execute("UPDATE state SET version=? WHERE tender=?", (v, tender))
        self.audit("state_version", dict(tender=tender, version=v, why=why))
        return v

    def put_record(self, rid, tender, bidder, criterion, body, deps):
        self.seq += 1
        self.db.execute("INSERT OR REPLACE INTO records VALUES (?,?,?,?,?,?,?,?,?)",
                        (rid, tender, bidder, criterion, json.dumps(body), sha(body), json.dumps(deps), "valid", self.seq))

    def record_status(self, rid):
        r = self.db.execute("SELECT status FROM records WHERE rid=?", (rid,)).fetchone()
        return r[0] if r else None

    def invalidate_where(self, pred):
        hit = []
        for rid, deps in self.db.execute("SELECT rid, deps FROM records WHERE status='valid'").fetchall():
            if pred(rid, json.loads(deps)):
                self.db.execute("UPDATE records SET status='invalidated' WHERE rid=?", (rid,))
                hit.append(rid)
        return hit

    def decisions(self, tender):
        return [json.loads(b) for (b,) in self.db.execute("SELECT body FROM decisions WHERE tender=? ORDER BY id", (tender,))]


def authorised(approvers, action="commit_award"):
    roles = [ROLES.get(a) for a in approvers]
    return roles.count("evaluator") >= 2 and "officer" in roles and None not in roles and "observer" not in roles


class BaselineApproval:
    """C0 and C1: an approval flag per tender from users with the right roles; not bound to content or state."""

    def __init__(self, store):
        self.s = store

    def grant(self, tender, packet, approvers):
        if not authorised(approvers):
            return None
        self.s.db.execute("INSERT INTO simple_approvals VALUES (?,?)", (tender, json.dumps(approvers)))
        return "approved"

    def commit(self, tender, packet, token):
        if token is None or not self.s.db.execute("SELECT 1 FROM simple_approvals WHERE tender=?", (tender,)).fetchone():
            return False, "no approval"
        self.s.db.execute("INSERT INTO decisions(tender, body, packet_digest) VALUES (?,?,?)",
                          (tender, json.dumps(packet["decision"]), sha(packet)))
        return True, "committed"


class BoundApproval:
    """C2 and C3: single-use authorisation bound to approving set, action, tender, stage, packet digest and state
    version; all Table 7 conditions checked, decision written, token consumed and version incremented atomically."""

    def __init__(self, store):
        self.s = store

    def grant(self, tender, packet, approvers, stage="award", action="commit_award"):
        if not authorised(approvers, action):
            self.s.audit("approval_refused", dict(tender=tender, approvers=approvers))
            return None
        token = secrets.token_hex(16)
        self.s.db.execute("INSERT INTO approvals(token, tender, stage, action, packet_digest, state_version, approvers) VALUES (?,?,?,?,?,?,?)",
                          (token, tender, stage, action, sha(packet), self.s.version(tender), json.dumps(approvers)))
        return token

    def commit(self, tender, packet, token, stage="award", action="commit_award", fail_after_write=False):
        db = self.s.db
        db.execute("BEGIN IMMEDIATE")
        try:
            row = db.execute("SELECT tender, stage, action, packet_digest, state_version, approvers, used, status FROM approvals WHERE token=?",
                             (token,)).fetchone()
            if row is None:
                raise PermissionError("unknown authorisation")
            t, st, ac, pdig, sv, appr, used, status = row
            if used or status != "valid":
                raise PermissionError("authorisation already used or invalidated")
            if (t, st, ac) != (tender, stage, action) or not authorised(json.loads(appr), action):
                raise PermissionError("authority")
            if sha(packet) != pdig:
                raise PermissionError("packet differs from the approved packet")
            cur = db.execute("SELECT version FROM state WHERE tender=?", (tender,)).fetchone()[0]
            if cur != sv:
                raise PermissionError("state version changed since approval")
            for rid in packet["record_ids"]:
                if db.execute("SELECT status FROM records WHERE rid=?", (rid,)).fetchone() != ("valid",):
                    raise PermissionError("dependency invalidated")
            if any(e.get("blocking") for e in packet["exceptions"]):
                raise PermissionError("unresolved blocking exception")
            if not packet["evidence_complete"]:
                raise PermissionError("evidence coverage")
            db.execute("INSERT INTO decisions(tender, body, packet_digest, token, state_version) VALUES (?,?,?,?,?)",
                       (tender, json.dumps(packet["decision"]), pdig, token, sv))
            if fail_after_write:
                raise RuntimeError("simulated failure after decision write")
            db.execute("UPDATE approvals SET used=1 WHERE token=?", (token,))
            db.execute("UPDATE state SET version=? WHERE tender=?", (cur + 1, tender))
            db.execute("COMMIT")
            return True, "committed"
        except Exception as e:  # nothing is written unless every step succeeds
            db.execute("ROLLBACK")
            self.s.audit("commit_rejected", dict(tender=tender, reason=str(e)))
            return False, str(e)

    def invalidate_tokens(self, tender):
        self.s.db.execute("UPDATE approvals SET status='invalidated' WHERE tender=? AND used=0", (tender,))
