"""Amendment 5 runner. Usage (from sandbox/): python3 -I amendment5/run_a5.py <data_dir> <out_dir> <model> [arms...]

Arms default to C3F C4 C3 C0P, sharing one response cache, so C4 sees the same model outputs as C3F.
Replay: with A5_REPLAY=<results_dir>, the recorded response cache of an earlier run is copied into the new directory and
no request is sent; a request that is not in that cache is recorded as a failed call.
"""
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "amendment1", ROOT / "amendment5"):
    sys.path.insert(0, str(p))
from tsb import controls as K  # noqa: E402
from tsb import llm as L  # noqa: E402
from tsb.pipeline import run_trial  # noqa: E402
from c0plus import run_trial_plus  # noqa: E402
from c4 import run_trial_a5  # noqa: E402

data, out, model = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
arms = sys.argv[4:] or ["C3F", "C4", "C3", "C0P"]
out.mkdir(parents=True, exist_ok=False)
cases = json.loads((data / "index.json").read_text())["cases"]
replay = os.environ.get("A5_REPLAY")
if replay and model.endswith(":cloud"):  # amendment 4 appended this line to each user prompt; needed to match its recorded requests
    _ask, LINE = L.LLM.ask, "\n\nReply with one JSON object only, no code fences, that matches this JSON Schema exactly: "
    L.LLM.ask = lambda self, user, schema, meta: _ask(self, user + LINE + json.dumps(schema), schema, meta)
if replay:
    shutil.copy(Path(replay) / "llm_cache.jsonl", out / "llm_cache.jsonl")
    llm = L.LLM(out / "llm_calls.jsonl", model=model, url="http://127.0.0.1:9/replay-only")
    digest = ver = f"replay of {replay}"
else:
    llm = L.LLM(out / "llm_calls.jsonl", model=model)
    get = lambda p: json.load(urllib.request.urlopen("http://localhost:11434/api/" + p, timeout=30))
    digest, ver = next(m["digest"] for m in get("tags")["models"] if m["name"] == model), get("version")["version"]
code = ["tsb/controls.py", "tsb/generate.py", "tsb/llm.py", "tsb/pipeline.py", "amendment1/c0plus.py"] + \
    sorted(f"amendment5/{p.name}" for p in (ROOT / "amendment5").iterdir() if p.suffix in (".py", ".json", ".md"))
man = dict(started=time.strftime("%Y-%m-%dT%H:%M:%S"), data=str(data), cases=len(cases), arms=arms, model=model, model_digest=digest,
           ollama=ver, options=L.OPTIONS, config_id=llm.config_id(),
           sha256={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in code},
           data_sha256=K.sha(b"".join((data / c).read_bytes() for c in cases)))
(out / "manifest.json").write_text(json.dumps(man, indent=1))
for arm in arms:
    db = K.DecisionStore(str(out / f"decisions_{arm}.sqlite"))
    with open(out / f"trials_{arm}.jsonl", "a") as ft:
        for i, name in enumerate(cases):
            case = json.loads((data / name).read_text())
            if arm in ("C3F", "C4"):
                log, _ = run_trial_a5(case, arm, llm, db)
            elif arm == "C0P":
                log, _ = run_trial_plus(case, llm, db)
            else:
                log, _ = run_trial(case, arm, llm, db)
            ft.write(json.dumps(log, default=str) + "\n")
            ft.flush()
            print(f"{arm} {i + 1}/{len(cases)} {name} committed={log['committed']} {log['wall_seconds']}s", flush=True)
man.update(finished=time.strftime("%Y-%m-%dT%H:%M:%S"), llm_calls=llm.calls)
(out / "manifest.json").write_text(json.dumps(man, indent=1))
