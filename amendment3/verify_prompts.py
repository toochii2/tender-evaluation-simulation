"""Check that the other machine builds byte-identical prompts to the study Mac.

Usage (from sandbox/): python -X utf8 -I amendment3/verify_prompts.py results/a3_check/llm_calls.jsonl results/a3_check_laptop2/llm_calls.jsonl
Compares the SHA-256 of every extraction prompt (stages elig and price, which depend only on the case documents).
Prompts at later stages include model outputs and may differ legitimately.
"""
import json
import sys

def hashes(path):
    out = {}
    for line in open(path, encoding="utf-8"):
        e = json.loads(line)
        if e["stage"] in ("elig", "price"):
            out.setdefault((e["arm"], e["tender"], e["stage"], e["bidder"]), set()).add(e["prompt_sha256"])
    return out

mac, other = hashes(sys.argv[1]), hashes(sys.argv[2])
keys = sorted(set(mac) & set(other))
same = sum(1 for k in keys if mac[k] == other[k])
print(f"extraction prompts compared: {len(keys)}; identical: {same}; different: {len(keys) - same}")
print("PASS: prompts are identical" if keys and same == len(keys) else "FAIL: do not start the study runs")
