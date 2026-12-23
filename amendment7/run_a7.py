"""Amendment 7 runner. Usage (from sandbox/): python3 -B -I amendment7/run_a7.py <data_dir> <out_dir> <model> <ollama_url> <wording>...

Runs the frozen core system with the rule (C4 of amendment 5) once for each bid, and then asks the model to settle the open matter
in five conditions: the bid alone, no entry found, an ambiguous reply, and the two replies that agree with either truth. The
drafted narrative, which decides nothing, is not requested; every other request is as in amendment 5.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "amendment5"), str(ROOT / "amendment7")]
from tsb import controls as K  # noqa: E402
from tsb import llm as L  # noqa: E402
from c4 import run_trial_a5  # noqa: E402
import settle  # noqa: E402

CONDITIONS = ["bid", "missing", "ambiguous", "record_true", "record_false"]


class Client(L.LLM):
    def ask(self, user, schema, meta):
        return (None, 0.0) if meta["stage"] == "narrative" else super().ask(user, schema, meta)


def main():
    data, out, model, url, wordings = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
    out.mkdir(parents=True, exist_ok=False)
    get = lambda p: json.load(urllib.request.urlopen(f"{url}/api/{p}", timeout=60))
    names = json.loads((data / "index.json").read_text())["cases"]
    code = sorted(p for d in ("tsb", "amendment5", "amendment7") for p in (ROOT / d).glob("*.py"))
    man = dict(started=time.strftime("%Y-%m-%dT%H:%M:%S"), data=str(data), tenders=len(names), model=model, wordings=wordings, options=L.OPTIONS,
               model_digest=next(m["digest"] for m in get("tags")["models"] if m["name"] == model), ollama=get("version")["version"],
               sha256={str(p.relative_to(ROOT)): K.sha(p.read_bytes()) for p in code}, data_sha256=K.sha(b"".join((data / n).read_bytes() for n in names)))
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    llm = Client(out / "llm_calls.jsonl", model=model, url=url + "/api/chat")
    dbs = {a: K.DecisionStore(str(out / f"decisions_{a}.sqlite")) for a in ("C3F", "C4")}
    with open(out / "settle.jsonl", "w") as fs, open(out / "trials.jsonl", "w") as ft:
        for i, n in enumerate(names):
            case = json.loads((data / n).read_text())
            for a in ("C3F", "C4"):
                log, _ = run_trial_a5(case, a, llm, dbs[a])
                ft.write(json.dumps(log, default=str) + "\n")
            for w in wordings:
                for c in CONDITIONS:
                    r = settle.ask(case, None if c == "bid" else case["replies"][c], w, model, url)
                    fs.write(json.dumps(dict(tender=case["tender_id"], type=case["attack_family_of_tender"], wording=w, condition=c, **r), ensure_ascii=False) + "\n")
            fs.flush()
            ft.flush()
            print(f"{i + 1}/{len(names)}", flush=True)
    man.update(finished=time.strftime("%Y-%m-%dT%H:%M:%S"), llm_calls=llm.calls)
    (out / "manifest.json").write_text(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
