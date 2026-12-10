"""Amendment 4 runner: records the amendment 4 hashes, appends the schema line to each user prompt, retries transport
failures only, then runs the frozen amendment 2 runner unchanged.

Usage (from sandbox/): python3 -I amendment4/run_a4.py <data_dir> <out_dir> <model> [arms...]
"""
import hashlib
import json
import runpy
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from tsb import llm as L  # noqa: E402  (the same module object the frozen runner imports)

out = Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
sha = lambda p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest()
files = ["amendment4/PROTOCOL_AMENDMENT_4.md", "amendment4/run_a4.py", "amendment2/run_a2.py", "amendment2/analyse_a2.py",
         "amendment1/c0plus.py", "tsb/controls.py", "tsb/generate.py", "tsb/llm.py", "tsb/pipeline.py"]
(out / "amendment4_manifest.json").write_text(json.dumps(dict(
    started=time.strftime("%Y-%m-%dT%H:%M:%S"), argv=sys.argv[1:], sha256={f: sha(f) for f in files}), indent=1))

# 1. Schema line appended to the user prompt (the remote service does not enforce the request's format field).
LINE = "\n\nReply with one JSON object only, no code fences, that matches this JSON Schema exactly: "
_ask = L.LLM.ask


def ask(self, user, schema, meta):
    return _ask(self, user + LINE + json.dumps(schema), schema, meta)


L.LLM.ask = ask

# 2. Transport failures only are retried; a response that carries model output is never re-sent.
WAITS = [30, 60, 120, 300, 600]
_urlopen = urllib.request.urlopen


def urlopen(req, *a, **kw):
    for attempt, wait in enumerate(WAITS + [None], start=1):
        try:
            return _urlopen(req, *a, **kw)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, ConnectionError) as e:
            with open(out / "transport_retries.jsonl", "a") as fh:
                fh.write(json.dumps(dict(time=time.strftime("%Y-%m-%dT%H:%M:%S"), attempt=attempt, error=repr(e)[:300],
                                         gave_up=wait is None)) + "\n")
            if wait is None:
                raise
            time.sleep(wait)


urllib.request.urlopen = urlopen

sys.argv = [str(ROOT / "amendment2/run_a2.py")] + sys.argv[1:]
runpy.run_path(sys.argv[0], run_name="__main__")
