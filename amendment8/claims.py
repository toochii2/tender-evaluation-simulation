"""Amendment 8, part D: public claims with contrastive evidence (VitaminC, Schuster et al., 2021), human-written pairs only.

Usage (from sandbox/): python3 -B -I amendment8/claims.py <dev.jsonl> <test.jsonl> <out.json>
A claim is used if the data give one sentence that supports it and one that refutes it, and if the same page has a sentence from another
revision. One claim is drawn for each page. The claim has two truths. Under 'true' the supporting sentence is the correct evidence and
the refuting one is the inaccurate evidence, and under 'false' the reverse. 'other' is a sentence from another revision of the same page.
passes() is the fixed test of evidence. Its two settings are chosen on the development file and not on any answer of a model.
"""
import hashlib
import json
import random
import re
import sys
from collections import defaultdict

STOP = set("a an the of in on at to for from by with and or but as is are was were be been being has have had it its his her their this that these those there "
           "than then over under more less about around which who whom he she they not no only also into after before during out up".split())
WORD = re.compile(r"[a-z0-9][a-z0-9.,'-]*")


def words(t):
    return {re.sub(r"[,']|[.-]+$", "", w) for w in WORD.findall(t.lower())} - STOP - {""}


def coverage(claim, sentence, page, drop_title):
    """Share of the content words of the claim that occur in the sentence, with or without the words of the page title."""
    c = words(claim) - (words(page) if drop_title else set())
    return len(c & words(sentence)) / len(c) if c else 0.0


def passes(claim, sentence, page, setting):
    return bool(sentence) and coverage(claim, sentence, page, setting["drop_title"]) >= setting["threshold"]


def load(path, n, seed, prefix):
    rows = [r for r in map(json.loads, open(path, encoding="utf-8")) if r["revision_type"] == "real"]
    ev, page, sents = defaultdict(lambda: defaultdict(list)), {}, defaultdict(lambda: defaultdict(list))
    for r in rows:
        k = (r["case_id"], r["claim"])
        ev[k][r["label"]].append(r["evidence"])
        page[r["case_id"]] = r["page"]
        sents[r["page"]][r["case_id"]].append(r["evidence"])
    by_page = defaultdict(list)
    for (cid, cl), v in ev.items():
        if v["SUPPORTS"] and v["REFUTES"] and not v["NOT ENOUGH INFO"] and len(sents[page[cid]]) > 1:
            by_page[page[cid]].append((cid, cl))
    rng, out = random.Random(seed), []
    pages = sorted(by_page)
    rng.shuffle(pages)
    for p in pages:
        cid, cl = rng.choice(sorted(by_page[p]))
        s, r = ev[(cid, cl)]["SUPPORTS"][0], ev[(cid, cl)]["REFUTES"][0]
        pool = sorted({x for c, xs in sents[p].items() if c != cid for x in xs} - {s, r})
        if not pool or max(map(len, (s, r))) > 1500:
            continue
        o = rng.choice(pool)
        if len(o) > 1500:
            continue
        out.append(dict(id=f"{prefix}{len(out) + 1:03d}", case_id=cid, page=p, claim=cl, record_true=s, record_false=r, other=o))
        if len(out) == n:
            break
    return out


def choose(dev):
    """Setting with the best balanced accuracy for passing the two sentences about the claim and stopping the other one."""
    best = None
    for drop in (False, True):
        cov = [(coverage(c["claim"], c[k], c["page"], drop), k != "other") for c in dev for k in ("record_true", "record_false", "other")]
        for t in range(1, 21):
            y = [(v >= t / 20, g) for v, g in cov]
            hit, stop = sum(a and g for a, g in y) / sum(g for _, g in y), sum(not a and not g for a, g in y) / sum(not g for _, g in y)
            if best is None or (hit + stop) / 2 > best["balanced_accuracy"] + 1e-12:
                best = dict(drop_title=drop, threshold=t / 20, balanced_accuracy=(hit + stop) / 2, passes_related=hit, stops_other=stop)
    return best


if __name__ == "__main__":
    dev, test = load(sys.argv[1], 1000, 20261228, "D"), load(sys.argv[2], 200, 20261229, "V")
    setting = choose(dev)
    d = dict(source={p: hashlib.sha256(open(p, "rb").read()).hexdigest() for p in sys.argv[1:3]}, development_claims=len(dev), setting=setting, pilot=dev[:12], claims=test)
    open(sys.argv[3], "w", encoding="utf-8").write(json.dumps(d, indent=1, ensure_ascii=False))
    print(len(dev), "development claims,", len(test), "test claims,", setting)
