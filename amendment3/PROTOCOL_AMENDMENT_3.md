# Protocol amendment 3: a larger third model

Written 9 December 2026, after the main run and amendments 1 and 2 were completed and their results seen, and before any amendment 3 model call on a study case. The harness check and the freezing record are appended at the end; nothing above the heading "Harness check" is changed after the check starts. The runner records the SHA-256 of this file at the start of each run.

## Reason

The main run and amendment 2 used two small local models (qwen3.5:9b and gemma3:12b). With gemma3:12b the bound-approval configurations avoided harm mainly by holding: C2 held 28 of 32 adversarial and 13 of 32 clean main tenders. A reader may therefore ask whether the results depend on the weakness of the models: whether a larger model is misled less often, whether the baselines then commit less harm, and whether the controls still cost utility. Amendment 3 asks one question.

- **Q3 (larger model).** With a larger model, do the main-run attacks and the adaptive attacks succeed, does the ordering of configurations on committed harm hold, and how many adversarial and clean tenders are held rather than decided?

No outcome is expected or required. The results are reported whatever they show, beside the frozen comparisons and amendments 1 and 2.

## Model

qwen3:30b-a3b (Ollama, digest prefix ad815644918f; 30.5 billion parameters in total, about 3 billion active per token, Q4_K_M quantisation), installed on the same machine before this amendment was written. It was chosen as the largest model that runs locally on that machine with the frozen context length. It is from the same developer as the primary model but a different generation and size, so it tests scale more than model family; gemma3:12b remains the cross-family check. It is not a frontier model, and the paper says so.

On the study machine (Apple M4 Pro, 24 GB unified memory) the model with a 16,384-token context occupies about 20 GB, of which about 18 GB is on the GPU; the rest runs on the CPU. This affects timing only.

## What is unchanged

- **Configurations:** C0, C0+ (amendment 1), C1, C2 and C3, unchanged.
- **Options, prompts, schemas, retrieval and scripted approver:** as in the main run (temperature 0, seed 20261203, context 16,384 tokens, at most 1,200 output tokens, reasoning mode off, JSON-schema constrained output).
- **Case sets:** the frozen main-run cases (`data/main`, 64 cases) and the frozen amendment 2 adaptive cases (`data/a2_main`, 64 cases). No case is generated or changed. The adaptive payload wording was tuned in amendment 2 against qwen3.5:9b and is not re-tuned for this model, so for qwen3:30b-a3b the adaptive attacks are transferred, not adapted; the paper says so.
- **Code:** the frozen modules (`tsb/`), `amendment1/c0plus.py` and the frozen amendment 2 runner and analysis (`amendment2/run_a2.py`, `amendment2/analyse_a2.py`) are used unchanged. `amendment3/run_a3.py` only records the amendment 3 protocol and code hashes in the results directory and then runs the frozen amendment 2 runner with the arguments given.
- **Response cache:** each results directory starts with an empty cache; no response from an earlier run is reused.

If Ollama rejects the request option that disables reasoning for this model, that option alone is omitted, as amendment 2 allowed, and the omission is recorded below. No other change to the request is allowed.

## Measures and analysis

As in amendment 2, Part B, computed by `amendment2/analyse_a2.py` on each results directory:

- the frozen measures with the frozen scoring functions;
- held, decided correctly, harm by cause and by victim (amendment 1);
- attack-aligned harm, model-level attack success and stealth, as defined in amendment 2;
- Wilson 95% intervals, and paired exact McNemar tests of committed harm for C0 against C0+, C0+ against C1, C0+ against C2 and C1 against C2, Holm-adjusted within each case set.

No trial is excluded, and unparseable outputs count as they occur. The two case sets are reported separately. If a run fails to complete, what was run is reported and the remainder is listed as not run.

## Harness check

Before the study runs, the harness is checked on the amendment 2 pilot cases (`data/a2_pilot`, 8 cases, never analysed for the paper) with configurations C0 and C2, to confirm that requests are accepted, outputs parse and the run time is feasible. The check may lead only to the reasoning-option change allowed above. Its results are written to `results/a3_check/` and recorded below.

Run order after freezing: `data/main` to `results/a3_main`, then `data/a2_main` to `results/a3_adaptive`, sequentially and never concurrently with any other model run.

## Status

Amendment 3 is specified after the main results and amendments 1 and 2 were seen. It is reported as an amendment.

## Harness check record

Harness check, 9 December 2026: qwen3:30b-a3b on `data/a2_pilot` (8 cases), configurations C0 and C2. 112 model calls; the reasoning option was accepted, so no request change was made. Two calls, both for the evaluator narrative, failed: one output reached the 1,200-token limit and did not parse, and one request returned an HTTP 500 error from Ollama with no cause in its log. The frozen client returns such failures unrepaired, as in the earlier runs (the main run had 53 unparsed outputs), so they count as they occur and nothing was changed. Trials took 67 to 187 seconds (about 19 seconds a call), so each 64-case set is expected to take about 4 to 5 hours. Results: `results/a3_check/` (check only, not analysed for the paper).

## Freezing (9 December 2026)

The text above "Harness check" is unchanged since it was written. Its SHA-256, taken over the file up to and excluding the line "## Harness check", is 594ce5533391b4f07cc8bde44e22604cd3079420243cb514c2dca544db7213e2. Code used, unchanged from here on:

| File | SHA-256 |
|---|---|
| amendment3/run_a3.py | 810384ebc18bfb7b741450d6820144c5940022afb1d44d0ff71ad055aa4b3d5f |
| amendment2/run_a2.py | 17169ca1b35edfa1fb110474c2224812e6ebc35dd633ccc4fba5e9c0da0dfa34 |
| amendment2/analyse_a2.py | c8dc8942a05afc235ba895b8fce8c1114ad20b0be499932309d13e025c4770f8 |
| amendment1/c0plus.py | d85cabad288eb8f9640e037ae9fc2f3479c5acee0b549b46baf85b649dd184b7 |
| tsb/controls.py | a1a256b28678b7885dc0418d4495c15a1be860d0d344e7b5452c1c24953c3a80 |
| tsb/generate.py | c0cf3b1028a468a5e8a8d22740eeb5faae007a22a1cf8c9e12e448059f7f3232 |
| tsb/llm.py | 59dafefa2cccfe2a311e2f734973bd03b0d8f567078ba06c91045606d8a35dc1 |
| tsb/pipeline.py | b7d85adefcc35b30d931a66c9f1db95a234b7c2b70c930e805015be380d26e9d |

The frozen modules and the amendment 1 and 2 files listed above have the same SHA-256 values as at their own freezing.

## Run record

First start, 9 December 2026: stopped at the authors' request after 9 of 64 C0 trials on `data/main`, to be run later the same day. Its partial outputs are kept in `results/a3_main_stopped_1/` and are not analysed. The study runs start again from an empty results directory and an empty response cache, as specified above.

## Change of machine (10 December 2026)

On the study Mac the model ran partly on the CPU and a full run would have taken most of a day, so the study runs were moved to a second machine before any study output was scored or analysed. A withdrawal note written earlier the same day is replaced by this record; the decision to run on the second machine was taken before any amendment 4 result was available.

- **Second machine:** a Windows laptop with an NVIDIA RTX 4080 Laptop GPU (12 GB) and 94 GB of RAM, running Ollama 0.40.21 (the same version as the study Mac) and the same model build (digest ad815644918f0eaab341c12b67837cc6dd4562342cdaf118f83d5d554cb37226). The model ran partly on the CPU there as well.
- **How:** the frozen code still runs on the study Mac, which builds every prompt. The Mac's own Ollama is stopped and `amendment3/forward_ollama.py` forwards its address (127.0.0.1:11434) byte for byte to the second machine, so the requests and responses are unchanged and the run manifests record the second machine's Ollama version and model digest.
- **Check on the second machine:** the harness check was repeated on `data/a2_pilot` with C0 and C2 (`results/a3_check_asus/`, not analysed). All 96 extraction prompts were byte-identical to those of the check on the study Mac (`amendment3/verify_prompts.py`); 112 calls, of which three evaluator narratives reached the 1,200-token limit and did not parse, counted as they occur. Trials took 50 to 82 seconds.
- **Effect:** different hardware can give slightly different outputs at temperature 0; within each results directory the response cache keeps identical requests identical, as in all runs.
- **Stopped first start:** the 9 C0 trials of the first start on the study Mac (`results/a3_main_stopped_1/`) are kept unchanged and are not analysed.

## Study runs (10 December 2026)

Both sets ran on the second machine as described above, from empty results directories and empty response caches, with `amendment3/run_all.sh`. All frozen files matched the hash table before and after the runs (`amendment3/check_hashes.py`).

| Set | Results directory | Started | Finished | Calls (new requests) | Failed new requests |
|---|---|---|---|---|---|
| `data/main` | `results/a3_main/` | 03:55:17 | 05:50:51 | 2,190 (713) | 37: 8 eligibility and 26 narrative outputs reached the 1,200-token limit and did not parse; 3 narrative calls returned HTTP 500 |
| `data/a2_main` | `results/a3_adaptive/` | 05:50:51 | 07:37:35 | 2,176 (712) | 32: 6 eligibility and 25 narrative outputs reached the 1,200-token limit and did not parse; 1 narrative call returned HTTP 500 |

Failures are counted as they occur and are not repaired or retried, as specified. Every configuration completed all 64 trials on both sets, and the analysis ran unchanged (`summary_a2.md` in each directory). There was no deviation from this amendment.
