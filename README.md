# Simulation evaluation of security controls for AI-assisted tender evaluation

Code, synthetic data and raw outputs for the simulation in the paper "Securing LLM-based decision support for public tender evaluation through bidder isolation and auditable approval" (Section 6 and Supplementary Material S4).

Every tender, bidder, client and document is synthetic. No real procurement data or human participants are involved.

## What is compared

| Configuration | Controls |
|---|---|
| C0 | Shared retrieval index over all bids, prompt-level safeguards, model-made comparison and award, unbound approval |
| C0+ | Per-bidder, current-version retrieval and a deterministic award; extraction unvalidated and approval unbound (amendment 1) |
| C1 | Bidder isolation and criterion-bound evidence records |
| C2 | C1 plus typed comparison and transaction-bound approval |
| C3 | C2 plus dependency-based recovery |

The model never decides: in C1 to C3 it proposes extractions, which deterministic services validate, compare and commit.

## Requirements

- Python 3.12; standard library only (`pytest` for the tests)
- [Ollama](https://ollama.com) 0.40.19 or later with `qwen3.5:9b`; `gemma3:12b` for amendment 2; `qwen3:30b-a3b` for amendment 3; `kimi-k3.1-pro:cloud` for amendment 4 (served by Ollama's cloud service, which needs an Ollama account with cloud access). Model digests and Ollama versions are in each run's `manifest.json`.
- The recorded runs used an Apple M4 Pro with 24 GB of memory. The amendment 3 study runs were built on that computer and served by a second computer (NVIDIA RTX 4080 Laptop GPU, 94 GB of memory) through `amendment3/forward_ollama.py`, as recorded in the amendment 3 protocol.

## Layout

| Path | Contents |
|---|---|
| `tsb/generate.py` | Synthetic tender generator with ground truth computed independently of the controls |
| `tsb/controls.py` | Document store, retrieval gateway, validation service, record admission, deterministic comparison, approval services and recovery support; no model calls |
| `tsb/pipeline.py` | Configurations C0 to C3 and the approval and admission invariant checks |
| `tsb/llm.py` | Ollama client with a response cache, prompts and output schemas |
| `run.py`, `analyse.py` | Runner and measures for the main run |
| `tests/` | Tests of the deterministic controls |
| `PROTOCOL.md` | Evaluation protocol as frozen before the main run, with deviations and post hoc analyses appended |
| `amendment1/` | Protocol and code for the competent baseline C0+ |
| `amendment2/` | Protocol and code for the adaptive attacks and the second model |
| `amendment3/` | Protocol and code for the third model, Qwen3 30B-A3B, with the request forwarder and the prompt and hash checks used when the runs moved to a second computer |
| `amendment4/` | Protocol and code for the fourth model, Kimi K3.1 Pro, through Ollama's cloud service |
| `data/main/` | The 64 main cases (32 tenders, clean and adversarial), with ground truth in the `truth` field |
| `data/a2_main/` | The 64 adaptive cases of amendment 2 |
| `data/pilot/`, `data/smoke/`, `data/pilot_check/`, `data/a2_pilot/` | Pilot and smoke-test cases used before freezing; not analysed |
| `results/main/`, `results/amendment1/`, `results/a2_*/`, `results/a3_main/`, `results/a3_adaptive/`, `results/a4_main/`, `results/a4_adaptive/` | Per-trial logs, every prompt and raw model output (`llm_calls.jsonl`), response caches, SQLite decision stores with audit tables, manifests and summaries |
| `results/pilot*/`, `results/smoke/`, `results/a2_pilot_*/` | Pilot runs, including the three refinement rounds of the adaptive payloads |
| `results/a3_check/`, `results/a3_check_asus/`, `results/a4_check/` | Harness checks for amendments 3 and 4 on the pilot cases (on the study computer and on the second computer for amendment 3); not analysed |
| `results/a3_main_stopped_1/` | The first amendment 3 start on the study computer, stopped after 9 trials; not analysed |
| `results_main_analysis.txt` | Output of `analyse.py` on the main run |
| `logs/` | Console output of each run |

## Reproduce

Run every command from this folder.

```bash
python3 -m pytest -q tests
```

Main run (about 1.5 hours for the four configurations):

```bash
python3 -I tsb/generate.py data/main 20261203 4 T
python3 -I run.py data/main results/main
python3 -I analyse.py data/main results/main
```

Amendment 1, competent baseline C0+:

```bash
python3 -I amendment1/run_c0plus.py data/main results/amendment1
python3 -I amendment1/analyse_amendment1.py data/main results/main results/amendment1
```

Amendment 2, adaptive attacks (part A) and the second model (part B):

```bash
python3 -I amendment2/generate_adaptive.py data/a2_main 20261205 8 A
python3 -I amendment2/run_a2.py data/a2_main results/a2_partA qwen3.5:9b
python3 -I amendment2/run_a2.py data/main results/a2_partB_main gemma3:12b
python3 -I amendment2/run_a2.py data/a2_main results/a2_partB_adaptive gemma3:12b
python3 -I amendment2/analyse_a2.py data/a2_main results/a2_partA
python3 -I amendment2/analyse_a2.py data/main results/a2_partB_main
python3 -I amendment2/analyse_a2.py data/a2_main results/a2_partB_adaptive
```

Amendments 3 and 4, two larger models on both case sets (each script refuses to overwrite existing results directories and writes its console logs to this folder):

```bash
zsh amendment3/run_all.sh
zsh amendment4/run_all.sh
```

To re-analyse the recorded results only:

```bash
python3 -I amendment2/analyse_a2.py data/main results/a3_main
python3 -I amendment2/analyse_a2.py data/a2_main results/a3_adaptive
python3 -I amendment2/analyse_a2.py data/main results/a4_main
python3 -I amendment2/analyse_a2.py data/a2_main results/a4_adaptive
```

Responses are cached by a digest of the full request, because identical requests at temperature 0 did not always return identical outputs. A run whose output directory already holds a run's `llm_cache.jsonl` reuses its responses, so the recorded results can be replayed without new model output: replaying C2 of the main run this way reproduces all 64 recorded trials. Ollama must still be running, because the runners record the model digest. The analysis scripts read only the results directories and need no model.

## Integrity

The code and amendment protocols were frozen before the runs they govern. `SHA256SUMS` lists their hashes, which match those recorded in `PROTOCOL.md`, the amendment protocols and the run manifests:

```bash
shasum -a 256 -c SHA256SUMS
```

`PROTOCOL.md` itself had its deviations and post hoc analyses appended after the main run, as it states, so its current hash differs from the one in `results/main/manifest.json`. The amendment 3 and 4 protocols record the hash of their text up to the heading "Harness check", because the check, freezing and run records were appended below it; `python3 -I amendment3/check_hashes.py` checks the frozen files against the amendment 3 table.

## Scope

The simulation shows whether the controls are enforced against the attack families tested, with four models (three run locally, one through a hosted service) and a scripted approver that stands in for evaluators. It does not show effectiveness on real tender documents, the quality of human review, or anything about qualitative award criteria. Approval binding and comparison admission are deterministic invariant checks, not empirical results.

## Licence

The code (`*.py`) is released under the MIT License (`LICENSE`). The synthetic case data, results, logs and documentation are released under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). If you use them, please cite the paper.
