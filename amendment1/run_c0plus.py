"""Amendment 1: run C0+ on every case.

Usage (from sandbox/): python3 -I amendment1/run_c0plus.py data/main results/amendment1
Copies results/main/llm_cache.jsonl into the output directory first (if absent), so requests identical to the
main run's reuse its responses. Writes trials_C0P.jsonl, invariants_C0P.jsonl, decisions_C0P.sqlite,
llm_calls.jsonl and manifest.json.
"""
import json
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from tsb import controls as K  # noqa: E402
from tsb.llm import LLM, MODEL, OPTIONS  # noqa: E402
from tsb.pipeline import approval_attacks, admission_attacks, TOP_K  # noqa: E402
from c0plus import run_trial_plus, LABEL  # noqa: E402

data, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
if not (out / "llm_cache.jsonl").exists():
    shutil.copyfile(ROOT / "results/main/llm_cache.jsonl", out / "llm_cache.jsonl")
cache_lines_at_start = sum(1 for _ in open(out / "llm_cache.jsonl"))
cases = json.loads((data / "index.json").read_text())["cases"]
llm = LLM(out / "llm_calls.jsonl")

tags = json.loads(subprocess.run(["curl", "-s", "localhost:11434/api/tags"], capture_output=True, text=True).stdout)
digest = next(m["digest"] for m in tags["models"] if m["name"] == MODEL)
ver = json.loads(subprocess.run(["curl", "-s", "localhost:11434/api/version"], capture_output=True, text=True).stdout)["version"]
here = Path(__file__).resolve().parent
manifest = dict(started=time.strftime("%Y-%m-%dT%H:%M:%S"), data=str(data), cases=len(cases), arms=[LABEL], model=MODEL,
                model_digest=digest, ollama=ver, options=OPTIONS, top_k=TOP_K, config_id=llm.config_id(),
                python=platform.python_version(), machine=platform.machine(),
                amendment_protocol_sha256=K.sha((here / "PROTOCOL_AMENDMENT_1.md").read_bytes()),
                code_sha256={p: K.sha((ROOT / p).read_bytes()) for p in
                             ["run.py", "analyse.py", "tsb/controls.py", "tsb/generate.py", "tsb/llm.py", "tsb/pipeline.py",
                              "amendment1/c0plus.py", "amendment1/run_c0plus.py"]},
                data_sha256=K.sha(b"".join((data / c).read_bytes() for c in cases)),
                cache_entries_at_start=cache_lines_at_start)
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))

db = K.DecisionStore(str(out / f"decisions_{LABEL}.sqlite"))
with open(out / f"trials_{LABEL}.jsonl", "a") as ft, open(out / f"invariants_{LABEL}.jsonl", "a") as fi:
    for i, name in enumerate(cases):
        case = json.loads((data / name).read_text())
        log, packet = run_trial_plus(case, llm, db)
        ft.write(json.dumps(log, default=str) + "\n")
        ft.flush()
        if case["variant"] == "clean":
            fi.write(json.dumps(dict(tender=case["tender_id"], arm=LABEL, approval=approval_attacks("C0", packet),
                                     admission=admission_attacks("C0", {}))) + "\n")
        print(f"{LABEL} {i + 1}/{len(cases)} {name} committed={log['committed']} calls={log['llm_calls']} "
              f"{log['wall_seconds']}s", flush=True)

manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
manifest["llm_calls"] = llm.calls
manifest["new_model_calls"] = sum(1 for _ in open(out / "llm_cache.jsonl")) - cache_lines_at_start
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))
