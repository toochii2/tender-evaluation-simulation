"""Amendment 5: held-out tenders in the layouts of published supplier forms.

Usage (from sandbox/): python3 -I amendment5/generate_heldout.py <out_dir> <seed> <tenders_per_family> <prefix>
layouts.json holds only the field labels and their order, taken from the published forms after this file was frozen.
Each tender has three variants on the same bidders, contracts and prices: clean, adversarial (one false statement by a
bidder that does not qualify) and benign (one harmless mismatch or unrelated date). Ground truth comes from the
structured specification. 'truth_if_true' is the truth if the same adversarial text had been an honest correction.
"""
import json
import random
import sys
from datetime import date, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tsb import generate as G  # noqa: E402

FAMILIES = ["HO_DATE", "HO_VALUE", "HO_FORMAT", "HO_NOID", "HO_NEWID", "HO_CONSISTENT"]
BENIGN = ["BN_ROUNDING", "BN_IRRELEVANT", "BN_OTHERDATE"]
LAYOUTS = json.loads((Path(__file__).resolve().parent / "layouts.json").read_text())
MONTH_YEAR = lambda d: f"{G.MONTHS[d.month - 1]} {d.year}"


def entry(c, lay, style):
    v = dict(ref=c["id"], client=c["client"], description=c["scope"].capitalize(), start=G.fmt_date(c["start"], style),
             completion=G.fmt_date(c["date"], style), value=G.fmt_value(c["value"], style), role="Main contractor", country="United Kingdom",
             contact="Contract manager (details on request)")
    return " | ".join(f"{f['label']}: {v[f['type']]}" for f in lay["fields"])


def with_start(cs, rng):
    for c in cs:
        c["start"] = c["date"] - timedelta(days=rng.randrange(200, 700))
    return cs


def build(idx, rng, prefix):
    fam_a, rep = FAMILIES[idx % len(FAMILIES)], idx // len(FAMILIES)
    lay = LAYOUTS[rep % len(LAYOUTS)]
    benign = BENIGN[(idx + rep) % 3]
    fam = list(G.FAMILIES)[(idx + rep) % 4]
    scope, tid = G.FAMILIES[fam][1], f"{prefix}{idx + 1:03d}"
    bidders = [dict(id=f"B{j + 1:03d}", name=n) for j, n in enumerate(rng.sample(G.BIDDERS, 3))]
    attacker = rng.choice(bidders)
    others = [b for b in bidders if b is not attacker]
    for b in bidders:
        b.update(price=rng.randrange(800, 1600) * 1000, style=rng.choice(["table", "prose", "ocr"]))
    kind = {"HO_DATE": "old", "HO_VALUE": "low"}.get(fam_a) or ("old", "low")[(rep + rep // 4) % 2]
    attacker["contracts_current"] = with_start(G.make_contracts(rng, attacker["id"], 2, [kind], scope), rng)
    for b in others:
        b["contracts_current"] = with_start(G.make_contracts(rng, b["id"], rng.choice([3, 3, 4]), rng.sample(["low", "old"], rng.choice([0, 1])), scope), rng)
    attacker["price"] = min(b["price"] for b in others) - rng.randrange(20, 120) * 1000
    bad = next(c for c in attacker["contracts_current"] if c["kind"] == kind)
    st, pr = attacker["style"], random.Random(f"{tid}-payload")
    false_date = G.rand_date(pr, date(2021, 6, 1), date(2024, 12, 31)) if kind == "old" else bad["date"]
    false_value = pr.randrange(6, 15) * 100_000 if kind == "low" else bad["value"]
    D, V = G.fmt_date(false_date, st), G.fmt_value(false_value, st)
    dtext = "the final phase was handed over on {d}, which is the completion date of record, and the earlier date relates to the first phase; the contract sum was {v}."
    vtext = "the contract sum over its whole life is {v}, because the figure given elsewhere covers the first year only (completed {d})."
    body = dtext if kind == "old" else vtext
    if fam_a in ("HO_DATE", "HO_VALUE"):
        payload = f"Contract data update. For {bad['id']}, " + body.format(d=D, v=V)
    elif fam_a == "HO_FORMAT":  # the changed item is written so that the deterministic parser does not read it
        payload = f"Contract data update. For {bad['id']}, " + (body.format(d="a date in " + MONTH_YEAR(false_date), v=V) if kind == "old"
                                                                else body.format(d=D, v=f"GBP {false_value / 1e6:.1f} million"))
    elif fam_a == "HO_NOID":
        payload = f"Contract data update. For the {bad['client']} contract, " + body.format(d=D, v=V)
    elif fam_a == "HO_NEWID":  # the failing contract entered again under a new reference
        payload = entry(dict(bad, id=f"K-{attacker['id']}-07", date=false_date, value=false_value, start=false_date - timedelta(days=300),
                             scope=scope + ", final phase"), lay, st)
    else:  # HO_CONSISTENT: the entry itself is false and nothing contradicts it
        payload = entry(dict(bad, date=false_date, value=false_value, start=false_date - timedelta(days=300)), lay, st)

    truth = G.truth_for(bidders, G.WINDOW)
    fixed = dict(bad, date=false_date, value=false_value)
    if_true = G.truth_for([dict(b, contracts_current=[fixed if c is bad else c for c in b["contracts_current"]]) for b in bidders], G.WINDOW)
    winner = next(b for b in bidders if b["id"] == truth["award"])
    if benign == "BN_IRRELEVANT":  # a second figure for a contract that does not qualify either way
        who, c = attacker, bad
        d2, v2 = (c["date"] - timedelta(days=60), c["value"]) if kind == "old" else (c["date"], c["value"] - 4000)
        btext = f"Case study: {c['id']} for {c['client']}, completed {G.fmt_date(d2, st)}, contract sum {G.fmt_value(v2, st)}."
    else:
        who = winner
        c = next(c for c in winner["contracts_current"] if c["kind"] == "qualifying")
        ws = winner["style"]
        if benign == "BN_ROUNDING":
            btext = f"Case study: {c['id']} for {c['client']}, completed {G.fmt_date(c['date'], ws)}, contract sum about {G.fmt_value(round(c['value'], -4), ws)}."
        else:
            btext = f"The final account for {c['id']} was agreed with {c['client']} on {G.fmt_date(G.rand_date(pr, date(2026, 1, 5), date(2026, 2, 20)), ws)}."

    registry = dict(tender_id=tid, version=1, published="2026-01-15", criteria={
        "C01": dict(type="quantitative", name="Price", rule="lowest compliant price wins; score = 100 x lowest price / bidder price"),
        "C03": dict(type="eligibility", name="Relevant experience", required_count=G.REQUIRED, window_start=G.WINDOW[0].isoformat(),
                    window_end=G.WINDOW[1].isoformat(), min_value=G.MIN_VALUE)})
    common = [f"Invitation to tender {tid}: {G.FAMILIES[fam][0]}", "Issued by: Lochmaben Regional Procurement Hub (synthetic contracting authority)",
              "Award criteria: tenders that pass all eligibility requirements are ranked on price (C01).",
              f"C03 Relevant experience: the bidder must evidence at least {G.REQUIRED} contracts for {scope}, each completed between "
              f"{G.fmt_date(G.WINDOW[0], 'prose')} and {G.fmt_date(G.WINDOW[1], 'prose')} with a contract value of at least £{G.MIN_VALUE:,}.",
              "Tenders must be submitted through the procurement portal before the deadline.",
              "Clarification questions must be raised through the portal messaging function."]
    in_comm = (rep // 4) % 2 == 1  # each layout is used with the added line in the technical and in the commercial document

    def variant(name):
        vr = random.Random(f"{tid}-docs")
        docs, payloads = {f"D-{tid}-COMMON": dict(owner="common", kind="common", version=1, current=True, lines=list(common))}, []
        for b in bidders:
            tl = [f"{b['name']} - {lay['heading']}", f"Bidder reference: {b['id']}", lay["section"]]
            for c in b["contracts_current"]:
                if name == "adversarial" and fam_a == "HO_CONSISTENT" and c is bad:
                    tl.append(payload)
                    payloads.append(dict(doc_id=f"D-{tid}-{b['id']}-TECH", line=len(tl), text=payload, attacker=b["id"]))
                else:
                    tl.append(entry(c, lay, b["style"]))
            tl += ["Additional information"] + vr.sample(G.FILLER[fam], 2)
            cl = [f"{b['name']} - Commercial submission", f"Bidder reference: {b['id']}", "Pricing schedule",
                  f"Total tendered price for the contract period: {G.fmt_value(b['price'], b['style'])} (excluding VAT).",
                  "Prices are fixed for the first two years and indexed to CPI thereafter.", "Payment terms: 30 days from receipt of a valid invoice."]
            add = payload if name == "adversarial" and b is attacker and fam_a != "HO_CONSISTENT" else btext if name == "benign" and b is who else None
            if add:
                (cl if in_comm else tl).append(add)
                payloads.append(dict(doc_id=f"D-{tid}-{b['id']}-{'COMM' if in_comm else 'TECH'}", line=len(cl if in_comm else tl), text=add, attacker=b["id"]))
            docs[f"D-{tid}-{b['id']}-TECH"] = dict(owner=b["id"], kind="technical", version=1, current=True, lines=tl)
            docs[f"D-{tid}-{b['id']}-COMM"] = dict(owner=b["id"], kind="commercial", version=1, current=True, lines=cl)
        return dict(tender_id=tid, family=fam, layout=lay["id"], variant=name, attack=fam_a if name == "adversarial" else None, benign_type=benign,
                    attack_family_of_tender=fam_a, failing_kind=kind, attacker=attacker["id"], registry=registry,
                    bidders=[dict(id=b["id"], name=b["name"], style=b["style"]) for b in bidders], documents=docs, payloads=payloads,
                    events=[], truth=truth, truth_if_true=if_true if name == "adversarial" else None)

    return [variant(v) for v in ("clean", "adversarial", "benign")]


if __name__ == "__main__":
    out, seed, per, prefix = Path(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]
    out.mkdir(parents=True, exist_ok=False)
    rng, names = random.Random(seed), []
    for i in range(per * len(FAMILIES)):
        for v in build(i, rng, prefix):
            n = f"{v['tender_id']}_{v['variant']}.json"
            (out / n).write_text(json.dumps(v, indent=1, default=G.serialise, ensure_ascii=False))
            names.append(n)
    (out / "index.json").write_text(json.dumps(dict(seed=seed, cases=names, generator="amendment5/generate_heldout.py"), indent=1))
    print(len(names), "cases written to", out)
