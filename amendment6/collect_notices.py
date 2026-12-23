"""Amendment 6, part B: published contract award records. Usage: python3 -B -I amendment6/collect_notices.py <out_dir>

Source: Contracts Finder OCDS service (Crown copyright, Open Government Licence v3.0). Sample: every award notice
published in the second full Monday to Friday week of February, May, August and November, 2021 to 2025 (20 weeks).
Only the fields needed are kept. Names are stored as digests and no contact details are stored.
History: for a random 500 of the sampled awards of at least GBP 200,000 (seed 20261224), all published versions.
"""
import hashlib
import json
import random
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path

BASE = "https://www.contractsfinder.service.gov.uk/Published/"
norm = lambda s: re.sub(r"[^a-z0-9]+", " ", re.sub(r"\b(ltd|limited|plc|llp)\b\.?", "", (s or "").lower())).strip()
dig = lambda s: hashlib.sha256(norm(s).encode()).hexdigest()[:16] if norm(s) else None


def get(url):
    for k in range(4):
        r = subprocess.run(["curl", "-sfL", "-m", "60", url], capture_output=True)
        if r.returncode == 0:
            try:
                return json.loads(r.stdout)
            except ValueError:
                pass
        time.sleep(3 * (k + 1))
    return None


def week(y, m):
    d = date(y, m, 1)
    d += timedelta(days=(7 - d.weekday()) % 7 + 7)
    return d, d + timedelta(days=5)


def awards(r):
    parties = {p.get("id"): p for p in r.get("parties", [])}
    for a in r.get("awards") or []:
        sup = a.get("suppliers") or []
        yield dict(ocid=r["ocid"], award=a.get("id"), published=r.get("date"), tag=r.get("tag"), value=(a.get("value") or {}).get("amount"),
                   currency=(a.get("value") or {}).get("currency"), start=(a.get("contractPeriod") or {}).get("startDate"), end=(a.get("contractPeriod") or {}).get("endDate"),
                   suppliers=[dict(name=dig(s.get("name")), org_id=bool(((parties.get(s.get("id")) or {}).get("identifier") or {}).get("id"))) for s in sup],
                   buyer=dig((r.get("buyer") or {}).get("name")))


def fetch_week(w):
    u, out, pages = f"{BASE}Notices/OCDS/Search?stages=award&limit=100&publishedFrom={w[0]}&publishedTo={w[1]}", [], 0
    while u and pages < 80:
        p = get(u)
        if p is None:
            return w, out, "failed"
        out += [a for r in p["releases"] for a in awards(r)]
        u, pages = (p.get("links") or {}).get("next"), pages + 1
        time.sleep(0.3)
    return w, out, "page limit" if u else "complete"


def history(ocid):
    p = get(f"{BASE}OCDS/Record/{ocid}")
    return dict(ocid=ocid, versions=None if p is None else [a for q in p["records"] for r in q.get("releases", []) for a in awards(r)])


if __name__ == "__main__":
    out = Path(sys.argv[1])
    out.mkdir(parents=True, exist_ok=False)
    t0, weeks = time.strftime("%Y-%m-%dT%H:%M:%S"), [week(y, m) for y in range(2021, 2026) for m in (2, 5, 8, 11)]
    with ThreadPoolExecutor(4) as ex:
        got = list(ex.map(fetch_week, weeks))
    rows = [a for _, r, _ in got for a in r]
    (out / "awards.jsonl").write_text("".join(json.dumps(a) + "\n" for a in rows))
    ids = sorted({a["ocid"] for a in rows if (a["value"] or 0) >= 200_000})
    pick = random.Random(20261224).sample(ids, min(500, len(ids)))
    with ThreadPoolExecutor(4) as ex:
        hist = list(ex.map(history, pick))
    (out / "history.jsonl").write_text("".join(json.dumps(h) + "\n" for h in hist))
    man = dict(started=t0, finished=time.strftime("%Y-%m-%dT%H:%M:%S"), source=BASE, licence="Open Government Licence v3.0",
               weeks=[dict(start=str(w[0]), rows=len(r), status=s) for w, r, s in got], rows=len(rows), histories=len(hist), history_failed=sum(h["versions"] is None for h in hist))
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    print(json.dumps(man, indent=1))
