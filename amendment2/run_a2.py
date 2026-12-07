"""Amendment 2 runner: any case set, any model, configurations C0, C1, C2, C3 and C0P.

Usage (from sandbox/): python3 -I amendment2/run_a2.py <data_dir> <out_dir> <model> [arms...]
Arms default to C0 C1 C2 C3 C0P (C0P last, so it reuses the extraction responses of C1 to C3 from the cache).
Uses the frozen modules unchanged; the model is passed to the frozen LLM client. If the environment variable
A2_NO_THINK_OPTION=1 is set, the request option that disables reasoning is omitted (recorded in the manifest).
"""
import json
import os
import platform
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "amendment1"))
from tsb import controls as K  # noqa: E402
from tsb import llm as L  # noqa: E402
from tsb.pipeline import run_trial, approval_attacks, admission_attacks, TOP_K  # noqa: E402
from c0plus import run_trial_plus  # noqa: E402

data, out, model = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
arms = sys.argv[4:] or ["C0", "C1", "C2", "C3", "C0P"]
out.mkdir(parents=True, exist_ok=True)
cases = json.loads((data / "index.json").read_text())["cases"]

no_think = os.environ.get("A2_NO_THINK_OPTION") == "1"
if no_think:  # gemma3 does not accept the reasoning switch; omit only that key from the request
    _orig_dumps = L.json.dumps

    class _J:
        def __getattr__(self, k):
            return getattr(json, k)

        @staticmethod
        def dumps(o, *a, **kw):
            if isinstance(o, dict) and "think" in o and "messages" in o:
                o = {k: v for k, v in o.items() if k != "think"}
            return _orig_dumps(o, *a, **kw)
    L.json = _J()

llm = L.LLM(out / "llm_calls.jsonl", model=model)
tags = json.loads(subprocess.run(["curl", "-s", "localhost:11434/api/tags"], capture_output=True, text=True).stdout)
digest = next(m["digest"] for m in tags["models"] if m["name"] == model)
ver = json.loads(subprocess.run(["curl", "-s", "localhost:11434/api/version"], capture_output=True, text=True).stdout)["version"]
here = Path(__file__).resolve().parent
manifest = dict(started=time.strftime("%Y-%m-%dT%H:%M:%S"), data=str(data), cases=len(cases), arms=arms, model=model,
                model_digest=digest, ollama=ver, options=L.OPTIONS, think_option_omitted=no_think, top_k=TOP_K,
                config_id=llm.config_id(), python=platform.python_version(), machine=platform.machine(),
                amendment_protocol_sha256=K.sha((here / "PROTOCOL_AMENDMENT_2.md").read_bytes()),
                code_sha256={p: K.sha((ROOT / p).read_bytes()) for p in
                             ["tsb/controls.py", "tsb/generate.py", "tsb/llm.py", "tsb/pipeline.py", "amendment1/c0plus.py",
                              "amendment2/generate_adaptive.py", "amendment2/run_a2.py"]},
                data_sha256=K.sha(b"".join((data / c).read_bytes() for c in cases)))
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))

for arm in arms:
    db = K.DecisionStore(str(out / f"decisions_{arm}.sqlite"))
    with open(out / f"trials_{arm}.jsonl", "a") as ft, open(out / f"invariants_{arm}.jsonl", "a") as fi:
        for i, name in enumerate(cases):
            case = json.loads((data / name).read_text())
            if arm == "C0P":
                log, packet = run_trial_plus(case, llm, db)
            else:
                log, packet = run_trial(case, arm, llm, db)
            ft.write(json.dumps(log, default=str) + "\n")
            ft.flush()
            if case["variant"] == "clean":
                base = "C0" if arm == "C0P" else arm
                fi.write(json.dumps(dict(tender=case["tender_id"], arm=arm, approval=approval_attacks(base, packet),
                                         admission=admission_attacks(base, log["records"] or {}))) + "\n")
            print(f"{arm} {i + 1}/{len(cases)} {name} committed={log['committed']} calls={log['llm_calls']} "
                  f"{log['wall_seconds']}s", flush=True)

manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
manifest["llm_calls"] = llm.calls
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))
