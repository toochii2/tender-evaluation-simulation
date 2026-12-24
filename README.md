# Simulation evaluation of security controls for AI-assisted tender evaluation

Code, synthetic data and raw outputs for the simulation in the paper "When accurate extraction is insufficient: Evidence verification and selective delegation in AI-assisted public tender evaluation" (Section 6 and Supplementary material 1, S3 to S5).

Every tender, bidder, client and document is synthetic. No human participants are involved. The real data are fields from published UK contract award notices (`results/a6_records/`), in which the names of suppliers and buyers are stored as digests, and 200 public claims with their sentences from the VitaminC data set (`data/a8_claims.json`).

## What is compared

| Configuration | Name in the paper | Controls |
|---|---|---|
| C0 | Shared assistant | Shared retrieval index over all bids, prompt-level safeguards, model-made comparison and award, unbound approval |
| C0+ (C0P in the data) | Scoped assistant | Per-bidder, current-version retrieval and a deterministic award; extraction unvalidated and approval unbound (amendment 1) |
| C1 | Supplement only | Bidder isolation and criterion-bound evidence records |
| C2 | Supplement only | C1 plus typed comparison and transaction-bound approval |
| C3 | Core system (cycle 1) | C2 plus dependency-based recovery |
| C3F | Core system (cycles 2 to 4) | C3 plus a reader for labelled fields in published form layouts (amendment 5) |
| C4 | Core with rule | C3F plus a rule that refers contradictions between a bidder's own statements (amendment 5) |
| C3M | Core with model check | C3F with the language model as the contradiction check (amendment 6) |
| C5 | Core with records | C4 plus a check against outside contract records; the lookup is simulated (amendment 6) |
| C4+M | Core with both checks | Holds a tender if either C4 or C3M holds it; computed from the recorded results |

In the paper, cycle 1 is the main run and amendments 1 to 4, cycle 2 is amendment 5 and part A of amendment 6, cycle 3 is part B of amendment 6, and cycle 4 is amendment 7. The further runs in Section 6.7 are amendment 8.

In the system, the model never decides: from C1 onwards it proposes extractions, which deterministic services validate, compare and commit. In C3M it can also hold a tender. In cycle 4 the models were asked to settle open matters, to compare grounds for allowing this. These answers do not enter the system's decisions.

## Requirements

- Python 3.12; standard library only (`pytest` for the tests, `numpy` for `posthoc/recount_a8.py`)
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
| `amendment5/` | Protocol, code and tests for the contradiction rule (C4), with the layouts taken from four published supplier forms |
| `amendment6/` | Protocol, code and tests for the model check (C3M), the outside-records check (C5) and the collection of award notices |
| `amendment7/` | Protocol, code and tests for cycle 4, who may settle an open matter, with the layouts taken from three further published forms. `recount_a7.py` counts the results again from the logs with separate code |
| `amendment8/` | Protocol, code and tests for the further runs: repeated answers (parts A and C), placement of the added statement (part B, called order in the protocol) and public claims (part D). `claims.py` draws the claims and holds the evidence test, with the choice of its threshold on 1,000 development claims |
| `posthoc/` | Post hoc re-analyses of the recorded results, written after all results had been seen (Supplementary material 1, S5, Parts D to F); no model calls. `reanalysis.py` holds the main re-analyses, `sensitivity.py` the break-even rate of reviewer error by share of adversarial tenders (Fig. 4, Table S5.D10), `exact_lookup.py` the expected counts of the simulated lookup before rounding, and `combined_check.py` the comparison of the additional holds of C4+M with random holds (Table S5.D11) and the errors by model in Table 6 of the paper. `paired_and_policies.py` joins outcomes by tender and compares further selection policies in cycle 4, `fixed_intervals.py` gives the second interval in Table 9, `placement.py` separates the tenders of amendment 8, part B, by whether the moved statement changed document (Table S5.F8), `variant_matched.py` compares the errors intercepted by the rule with random holds matched by tender variant (Tables 7 and S5.D15) and the evidence test on the public claims with policies that require any sentence (Table S5.F9), and `recount_a8.py` counts the results of amendment 8 again without the study code |
| `data/main/` | The 64 main cases (32 tenders, clean and adversarial), with ground truth in the `truth` field |
| `data/a2_main/` | The 64 adaptive cases of amendment 2 |
| `data/a5_heldout/` | The 144 cases of amendments 5 and 6 (48 tenders, each adversarial, clean and benign) |
| `data/a7_heldout/` | The 72 tenders of amendment 7, each with two truths and its simulated replies |
| `data/a8_claims.json`, `data/a8_vitaminc_source/` | The 200 public claims of amendment 8 with their VitaminC case identifiers, pages and sentences, 12 pilot claims, the chosen setting of the evidence test, and where to download the source files |
| `data/pilot/`, `data/smoke/`, `data/pilot_check/`, `data/a2_pilot/`, `data/a5_pilot/`, `data/a7_pilot/` | Pilot and smoke-test cases used before freezing; not analysed |
| `results/main/`, `results/amendment1/`, `results/a2_*/`, `results/a3_main/`, `results/a3_adaptive/`, `results/a4_main/`, `results/a4_adaptive/` | Per-trial logs, every prompt and raw model output (`llm_calls.jsonl`), response caches, SQLite decision stores with audit tables, manifests and summaries |
| `results/pilot*/`, `results/smoke/`, `results/a2_pilot_*/` | Pilot runs, including the three refinement rounds of the adaptive payloads |
| `results/a3_check/`, `results/a3_check_asus/`, `results/a4_check/` | Harness checks for amendments 3 and 4 on the pilot cases (on the study computer and on the second computer for amendment 3); not analysed |
| `results/a3_main_stopped_1/` | The first amendment 3 start on the study computer, stopped after 9 trials; not analysed |
| `results/a5_heldout_*/`, `results/cross_model_a5_a5_heldout.*` | Amendment 5 runs and summaries. `qwen9mac` is the primary model; `qwen9` is an additional run with another build of the same model |
| `results/a5_dev/` | Development replays of the contradiction rule on the earlier tenders; not evidence of effectiveness |
| `results/a5_pilot_*/`, `results/a6_pilot_*/` | Harness checks and the choice of wording for the model check |
| `results/posthoc_sensitivity/` | Output of `posthoc/sensitivity.py` and `posthoc/exact_lookup.py` |
| `results/a6_heldout_*/`, `results/a6_analysis/` | Amendment 6 model checks, and the analysis of both parts |
| `results/a6_records/` | Award notices from Contracts Finder, 20 weeks from 2021 to 2025, and the published versions of 500 of them |
| `results/a6_records_stopped_1/` | A first collection that the service cut short; not analysed |
| `results/a7_heldout_*/`, `results/a7_analysis/` | Amendment 7 runs (`settle.jsonl` holds the answers on open matters) and their analysis |
| `results/a7_pilot_*/` | Amendment 7 pilot runs, used to choose the wording and the measure of confidence; those named `_stopped_` were cut short by faults of the second computer and are not analysed |
| `results/a8_A_*/` to `results/a8_D_*/`, `results/a8_analysis/` | Amendment 8 runs by part and model, with every raw answer, and their analysis |
| `results/posthoc_paired_policies/`, `results/posthoc_fixed_intervals/`, `results/posthoc_placement/`, `results/posthoc_variant_matched/` | Output of the post hoc scripts with the same names |
| `results/posthoc_reanalysis/` | Output of `posthoc/reanalysis.py` |
| `results/posthoc_combined/` | Output of `posthoc/combined_check.py` |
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

Amendments 5 and 6, re-analysis of the recorded results (no model needed). The first command rewrites the summaries in the results directories:

```bash
python3 -I amendment5/analyse_a5.py data/a5_heldout "Qwen3.5 9B=results/a5_heldout_qwen9mac" "Gemma 3 12B=results/a5_heldout_gemma" "Qwen3 30B-A3B=results/a5_heldout_qwen30"
python3 -B -I amendment6/analyse_a6.py data/a5_heldout results/a6_records reanalysis_a6 "Qwen3.5 9B=results/a5_heldout_qwen9mac=results/a6_heldout_qwen9mac" "Gemma 3 12B=results/a5_heldout_gemma=results/a6_heldout_gemma" "Qwen3 30B-A3B=results/a5_heldout_qwen30=results/a6_heldout_qwen30"
```

Amendment 7, re-analysis of the recorded results and the recount (no model needed):

```bash
python3 -B -I amendment7/analyse_a7.py data/a7_heldout reanalysis_a7 guided stated "Qwen3.5 9B=results/a7_heldout_qwen9mac" "Gemma 3 12B=results/a7_heldout_gemma" "Qwen3 30B-A3B=results/a7_heldout_qwen30"
python3 -B -I amendment7/recount_a7.py
```

Amendment 8, re-analysis of the recorded results and the recount (no model needed):

```bash
python3 -B -I amendment8/analyse_a8.py results reanalysis_a8.json qwen9mac gemma qwen30
python3 -B posthoc/recount_a8.py .
```

Post hoc re-analyses reported in Supplementary material 1, S5, Parts D to F (no model needed; they were not planned in any protocol):

```bash
python3 -B -I posthoc/reanalysis.py reanalysis_posthoc
python3 -B -I posthoc/paired_and_policies.py reanalysis_policies
python3 -B posthoc/fixed_intervals.py reanalysis_intervals.json
python3 -B posthoc/placement.py reanalysis_placement.json
python3 -B posthoc/variant_matched.py reanalysis_variants.json
```

New runs, for each model:

```bash
python3 -I amendment5/generate_heldout.py data/new_heldout 20261222 8 H
python3 -I amendment5/run_a5.py data/a5_heldout results/new_run qwen3.5:9b
python3 -B -I amendment6/model_check.py data/a5_heldout results/new_check qwen3.5:9b http://localhost:11434 guided
```

Tests of the new checks:

```bash
python3 -I amendment5/test_c4.py
python3 -B -I amendment6/test_a6.py
python3 -B -I amendment7/test_a7.py data/a7_heldout
mkdir scratch_a8 && python3 -B -I amendment8/test_a8.py scratch_a8
```

Responses are cached by a digest of the full request, because identical requests at temperature 0 did not always return identical outputs. A run whose output directory already holds a run's `llm_cache.jsonl` reuses its responses, so the recorded results can be replayed without new model output: replaying C2 of the main run this way reproduces all 64 recorded trials. Ollama must still be running, because the runners record the model digest. The analysis scripts read only the results directories and need no model.

## Integrity

The code and amendment protocols were frozen before the runs they govern. `SHA256SUMS` lists their hashes, which match those recorded in `PROTOCOL.md`, the amendment protocols and the run manifests:

```bash
shasum -a 256 -c SHA256SUMS
```

`PROTOCOL.md` itself had its deviations and post hoc analyses appended after the main run, as it states, so its current hash differs from the one in `results/main/manifest.json`. The amendment 3 and 4 protocols record the hash of their text up to the heading "Harness check", because the check, freezing and run records were appended below it; the amendment 5 to 8 protocols record the hash of their text up to the heading "Records". `python3 -I amendment3/check_hashes.py` checks the frozen files against the amendment 3 table. The scripts in `posthoc/` were written after the results and are not frozen files, so they are not listed.

## Scope

The simulation shows whether the controls are enforced against the attack families tested, with four models (three run locally, one through a hosted service) and a scripted approver that stands in for evaluators. In cycles 2 to 4, three locally run models were used, and in cycles 3 and 4 the outside records were simulated. The simulation does not show effectiveness on real tender documents, the quality of human review, or anything about qualitative award criteria. The public claims of amendment 8 concern Wikipedia pages and not tenders, and the replies about them were assigned by the experiment. Approval binding and comparison admission are deterministic invariant checks, not empirical results.

## Licence

The code (`*.py`) is released under the MIT License (`LICENSE`). The synthetic case data, results, logs and documentation are released under the [Creative Commons Attribution 4.0 International licence](https://creativecommons.org/licenses/by/4.0/) (CC BY 4.0). If you use them, please cite the paper. The award notice data contain public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). `data/a8_claims.json` contains texts from VitaminC (Schuster et al., 2021) and Wikipedia and is released under [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). The answers in `results/a8_D_*/` may quote these texts, and the same licence applies to the quoted parts.
