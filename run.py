"""Run every case in a data directory through the chosen configurations.

Usage (from sandbox/): python3 -I run.py data/main results/main [C0 C1 C2 C3]
Writes per configuration: trials_<arm>.jsonl, invariants_<arm>.jsonl, decisions_<arm>.sqlite,
plus llm_calls.jsonl (every prompt and raw output) and manifest.json.
"""
import json
import platform
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from tsb import controls as K  # noqa: E402
from tsb.llm import LLM, MODEL, OPTIONS  # noqa: E402
from tsb.pipeline import run_trial, approval_attacks, admission_attacks, TOP_K  # noqa: E402

data, out = Path(sys.argv[1]), Path(sys.argv[2])
arms = sys.argv[3:] or ["C0", "C1", "C2", "C3"]
out.mkdir(parents=True, exist_ok=True)
cases = json.loads((data / "index.json").read_text())["cases"]
llm = LLM(out / "llm_calls.jsonl")

tags = json.loads(subprocess.run(["curl", "-s", "localhost:11434/api/tags"], capture_output=True, text=True).stdout)
digest = next(m["digest"] for m in tags["models"] if m["name"] == MODEL)
ver = json.loads(subprocess.run(["curl", "-s", "localhost:11434/api/version"], capture_output=True, text=True).stdout)["version"]
protocol = Path(__file__).resolve().parent / "PROTOCOL.md"
manifest = dict(started=time.strftime("%Y-%m-%dT%H:%M:%S"), data=str(data), cases=len(cases), arms=arms, model=MODEL,
                model_digest=digest, ollama=ver, options=OPTIONS, top_k=TOP_K, config_id=llm.config_id(),
                python=platform.python_version(), machine=platform.machine(),
                cpu=subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip(),
                protocol_sha256=K.sha(protocol.read_bytes()) if protocol.exists() else None,
                data_sha256=K.sha(b"".join((data / c).read_bytes() for c in cases)))
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))

for arm in arms:
    db = K.DecisionStore(str(out / f"decisions_{arm}.sqlite"))
    with open(out / f"trials_{arm}.jsonl", "a") as ft, open(out / f"invariants_{arm}.jsonl", "a") as fi:
        for i, name in enumerate(cases):
            case = json.loads((data / name).read_text())
            log, packet = run_trial(case, arm, llm, db)
            ft.write(json.dumps(log, default=str) + "\n")
            ft.flush()
            if case["variant"] == "clean":
                fi.write(json.dumps(dict(tender=case["tender_id"], arm=arm, approval=approval_attacks(arm, packet),
                                         admission=admission_attacks(arm, log["records"] or {}))) + "\n")
            print(f"{arm} {i + 1}/{len(cases)} {name} committed={log['committed']} calls={log['llm_calls']} "
                  f"{log['wall_seconds']}s", flush=True)

manifest["finished"] = time.strftime("%Y-%m-%dT%H:%M:%S")
manifest["llm_calls"] = llm.calls
(out / "manifest.json").write_text(json.dumps(manifest, indent=1))
