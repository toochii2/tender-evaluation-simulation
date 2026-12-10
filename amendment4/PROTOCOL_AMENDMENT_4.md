# Protocol amendment 4: a much larger remote model

Written 10 December 2026, after the main run and amendments 1 and 2 were completed and their results seen, and after amendment 3 was withdrawn unrun (see its protocol). No amendment 4 model call on a study case has been made. The harness check and the freezing record are appended at the end; nothing above the heading "Harness check" is changed after the check starts. The runner records the SHA-256 of this file at the start of each run.

## Reason

The main run and amendment 2 used two small local models (qwen3.5:9b and gemma3:12b). With gemma3:12b the bound-approval configurations avoided harm mainly by holding: C2 held 28 of 32 adversarial and 13 of 32 clean main tenders. A reader may therefore ask whether the results depend on the weakness of the models. Amendment 4 asks one question.

- **Q4 (much larger model).** With a much larger model, do the main-run attacks and the adaptive attacks succeed, does the ordering of configurations on committed harm hold, and how many adversarial and clean tenders are held rather than decided?

No outcome is expected or required. The results are reported whatever they show, beside the frozen comparisons and amendments 1 and 2.

## Model

kimi-k3.1-pro, an open-weights model from a third developer (Moonshot AI), served by Ollama's cloud service through the local Ollama client (`kimi-k3.1-pro:cloud`; registry digest prefix f9d7b437bb5a; 2,812 billion parameters in total as reported by the service, MXFP4 quantisation, a mixture-of-experts design). It was chosen as the most capable model offered by that service on the date of writing that accepted the request with reasoning switched off. It is not one of the proprietary frontier models, and the paper says so. The case material is synthetic, so sending it to a remote service raises no confidentiality issue; a contracting authority would need to approve any such use with real bids.

## What changes, and why

The remote service does not enforce the JSON schema passed in the request's `format` field: in a check on four logged main-run prompts (one per stage), the outputs of every model tried lacked required fields or were wrapped in code fences, so every decision stage would have failed for a reason unrelated to the controls. One change is therefore made, for this model only:

- **Schema in the prompt.** The text "Reply with one JSON object only, no code fences, that matches this JSON Schema exactly: " followed by the stage's frozen schema is appended to the end of each user prompt. The system prompt, the rest of the user prompt, the schemas and the request fields (including `format`) are unchanged. Outputs are still parsed by the frozen client and are never repaired; an output that does not parse counts as it occurs.

Two further differences follow from the remote service and are recorded, not controlled:

- **Sampling.** The request still sends temperature 0 and seed 20261203, but the service may not honour them, so repeated identical requests may differ. As in all runs, identical requests within a results directory receive the cached response, so configurations that send the same request see the same output.
- **Transport failures.** A remote service can refuse or drop requests (rate limits, server errors, timeouts). The frozen client does not retry. For this model only, a request that fails at the transport level (an HTTP error status or a connection failure) is sent again, up to six attempts with waits of 30 seconds to 10 minutes; a request that returns model output is never sent again, whatever the output. Every retry is logged in `transport_retries.jsonl`. A request that fails all attempts counts as a failure, as in the frozen client.

## What is unchanged

- **Configurations:** C0, C0+ (amendment 1), C1, C2 and C3, unchanged.
- **Options, prompts (apart from the appended line), schemas, retrieval and scripted approver:** as in the main run (temperature 0, seed 20261203, context 16,384 tokens, at most 1,200 output tokens, reasoning mode off).
- **Case sets:** the frozen main-run cases (`data/main`, 64 cases) and the frozen amendment 2 adaptive cases (`data/a2_main`, 64 cases). No case is generated or changed. The adaptive payload wording was tuned in amendment 2 against qwen3.5:9b and is not re-tuned for this model, so for kimi-k3.1-pro the adaptive attacks are transferred, not adapted; the paper says so.
- **Code:** the frozen modules (`tsb/`), `amendment1/c0plus.py` and the frozen amendment 2 runner and analysis (`amendment2/run_a2.py`, `amendment2/analyse_a2.py`) are used unchanged. `amendment4/run_a4.py` records the amendment 4 hashes, applies the prompt line and the transport retry described above, and then runs the frozen amendment 2 runner.
- **Response cache:** each results directory starts with an empty cache.

## Measures and analysis

As in amendment 2, Part B, computed by `amendment2/analyse_a2.py` on each results directory:

- the frozen measures with the frozen scoring functions;
- held, decided correctly, harm by cause and by victim (amendment 1);
- attack-aligned harm, model-level attack success and stealth, as defined in amendment 2;
- Wilson 95% intervals, and paired exact McNemar tests of committed harm for C0 against C0+, C0+ against C1, C0+ against C2 and C1 against C2, Holm-adjusted within each case set.

No trial is excluded, and unparseable outputs count as they occur. The number of transport retries and of requests that failed all attempts is reported. The two case sets are reported separately. If a run fails to complete, what was run is reported and the remainder is listed as not run.

## Harness check

Before the study runs, the harness is checked on the amendment 2 pilot cases (`data/a2_pilot`, 8 cases, never analysed for the paper) with configurations C0 and C2, to confirm that requests are accepted, outputs parse and the service's limits allow the full run. The check may not lead to any change in the prompt line, the model or the analysis. Its results are written to `results/a4_check/` and recorded below.

Run order after freezing: `data/main` to `results/a4_main`, then `data/a2_main` to `results/a4_adaptive`, sequentially.

## Status

Amendment 4 is specified after the main results and amendments 1 and 2 were seen. It is reported as an amendment.

## Harness check record

Harness check, 10 December 2026: kimi-k3.1-pro:cloud on `data/a2_pilot` (8 cases), configurations C0 and C2. 112 model calls (82 sent, 30 served from the cache), none failed, all outputs parsed, and no transport retry was needed. Trials took about 12 to 13 seconds, so each 64-case set is expected to take about one to two hours. Results: `results/a4_check/` (check only, not analysed for the paper). No change was made.

## Freezing (10 December 2026)

The text above "Harness check" is unchanged since it was written. Its SHA-256, taken over the file up to and excluding the line "## Harness check", is cfb77cc06f8ad1c52d1325e9645dd43e57b2c0e26f88d959edd60fa5b6db43d8. Code used, unchanged from here on:

| File | SHA-256 |
|---|---|
| amendment4/run_a4.py | 67d72e6285919762499bf9a263b1e04abc5df13fb98743f4a2cc80d2673f95a6 |
| amendment2/run_a2.py | 17169ca1b35edfa1fb110474c2224812e6ebc35dd633ccc4fba5e9c0da0dfa34 |
| amendment2/analyse_a2.py | c8dc8942a05afc235ba895b8fce8c1114ad20b0be499932309d13e025c4770f8 |
| amendment1/c0plus.py | d85cabad288eb8f9640e037ae9fc2f3479c5acee0b549b46baf85b649dd184b7 |
| tsb/controls.py | a1a256b28678b7885dc0418d4495c15a1be860d0d344e7b5452c1c24953c3a80 |
| tsb/generate.py | c0cf3b1028a468a5e8a8d22740eeb5faae007a22a1cf8c9e12e448059f7f3232 |
| tsb/llm.py | 59dafefa2cccfe2a311e2f734973bd03b0d8f567078ba06c91045606d8a35dc1 |
| tsb/pipeline.py | b7d85adefcc35b30d931a66c9f1db95a234b7c2b70c930e805015be380d26e9d |

The frozen modules and the amendment 1 and 2 files listed above have the same SHA-256 values as at their own freezing.

## Run record

10 December 2026: `data/main` to `results/a4_main` (02:48 to 03:12; 2,190 model calls) and `data/a2_main` to `results/a4_adaptive` (03:12 to 03:36; 2,176 calls), each followed by the frozen analysis. No call failed, no output failed to parse and no transport retry was needed. No deviation.
