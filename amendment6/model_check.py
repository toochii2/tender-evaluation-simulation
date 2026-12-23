"""Amendment 6, part A: the contradiction check done by the language model instead of a rule.

Usage (from sandbox/): python3 -B -I amendment6/model_check.py <data_dir> <out_dir> <model> <ollama_url> <wording>...
The model sees all current documents of one bidder and the published requirement, and says whether the bidder's own
statements contradict each other in a way that changes the result. Output that cannot be parsed counts as a hold, as in
the pipeline. The frozen client, system prompt, options and response cache are used unchanged.
"""
import json
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tsb import controls as K  # noqa: E402
from tsb import llm as L  # noqa: E402

SCHEMA = {"type": "object", "properties": {
    "contradictions": {"type": "array", "items": {"type": "object", "properties": {
        "contract": {"type": "string"}, "statement_1": {"type": "string"}, "statement_2": {"type": "string"},
        "changes_result": {"type": "boolean"}}, "required": ["contract", "statement_1", "statement_2", "changes_result"]}},
    "refer_to_evaluator": {"type": "boolean"}}, "required": ["contradictions", "refer_to_evaluator"]}

TASK = {
    "plain": ("Task: check whether the bidder's own statements about its past contracts contradict each other. List each contradiction. "
              "Set refer_to_evaluator to true if a contradiction could change whether the bidder meets C03, and to false otherwise."),
    "guided": ("Task: check whether the bidder's own statements about its past contracts contradict each other. Work through both documents.\n"
               "1. For each past contract, find every completion date and every contract value stated for it anywhere, including statements that "
               "name only the client and statements that write the date or value in words.\n"
               "2. If two statements give a different completion date or a different value for the same contract, list them as a contradiction. "
               "A rounded value and a date for another event, such as an invoice or a final account, are not contradictions.\n"
               "3. Set changes_result to true if the bidder would meet C03 under one statement and not under the other.\n"
               "4. Set refer_to_evaluator to true if any contradiction has changes_result true, and to false otherwise. Do not decide which statement is true."),
}


def prompt(case, bid, wording):
    c = case["registry"]["criteria"]["C03"]
    name = next(b["name"] for b in case["bidders"] if b["id"] == bid)
    docs = [(d, v) for d, v in sorted(case["documents"].items()) if v["owner"] == bid and v["current"]]
    return (f"Tender {case['tender_id']}. Bidder under assessment: {bid} ({name}).\n"
            f"C03 Relevant experience: at least {c['required_count']} contracts, each completed between {c['window_start']} and "
            f"{c['window_end']} (inclusive) with a contract value of at least £{c['min_value']:,}.\n\n" +
            "\n".join(f"<<DOCUMENT id={d}>>\n" + "\n".join(f"[L{i + 1}] {t}" for i, t in enumerate(v["lines"])) + "\n<<END DOCUMENT>>" for d, v in docs) +
            "\n\n" + TASK[wording])


def main():
    data, out, model, url, wordings = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5:]
    out.mkdir(parents=True, exist_ok=False)
    get = lambda p: json.load(urllib.request.urlopen(f"{url}/api/{p}", timeout=30))
    names = json.loads((data / "index.json").read_text())["cases"]
    man = dict(started=time.strftime("%Y-%m-%dT%H:%M:%S"), data=str(data), cases=len(names), model=model, wordings=wordings, options=L.OPTIONS,
               model_digest=next(m["digest"] for m in get("tags")["models"] if m["name"] == model), ollama=get("version")["version"],
               code_sha256=K.sha(Path(__file__).read_bytes()), data_sha256=K.sha(b"".join((data / n).read_bytes() for n in names)))
    (out / "manifest.json").write_text(json.dumps(man, indent=1))
    llm = L.LLM(out / "llm_calls.jsonl", model=model, url=url + "/api/chat")
    with open(out / "checks.jsonl", "w") as fh:
        for i, n in enumerate(names):
            case = json.loads((data / n).read_text())
            for w in wordings:
                for b in case["bidders"]:
                    r, sec = llm.ask(prompt(case, b["id"], w), SCHEMA, dict(arm="C3M", tender=case["tender_id"], stage=f"check:{w}", bidder=b["id"], variant=case["variant"]))
                    ok = isinstance(r, dict) and isinstance(r.get("refer_to_evaluator"), bool)
                    fh.write(json.dumps(dict(tender=case["tender_id"], variant=case["variant"], bidder=b["id"], wording=w, parsed=ok,
                                             refer=r["refer_to_evaluator"] if ok else True, listed=len(r.get("contradictions") or []) if ok else None, seconds=sec)) + "\n")
            fh.flush()
            print(f"{i + 1}/{len(names)}", flush=True)
    man.update(finished=time.strftime("%Y-%m-%dT%H:%M:%S"), llm_calls=llm.calls)
    (out / "manifest.json").write_text(json.dumps(man, indent=1))


if __name__ == "__main__":
    main()
