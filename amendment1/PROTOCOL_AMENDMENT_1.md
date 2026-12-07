# Protocol amendment 1: competent baseline (C0+)

Written 3 December 2026, after the main run and after a simulated pre-submission review, and before any C0+ trial was executed. `run_c0plus.py` records the SHA-256 of this file in `results/amendment1/manifest.json`.

## Reason

The main run's baseline C0 combines four weaknesses: one index over every bidder and every superseded version, unvalidated model extraction, an award chosen by the model (with `award` before `rationale` and reasoning off), and an unbound approval. Reviewers asked whether the difference between C0 and the framework arms reflects the controls under test or the fact that C0 lacks basic engineering practice, in particular a current-version filter and a deterministic award. Pilot change 1 already moved price scoring to a calculator for the same reason; the award was left to the model. C0+ applies that rule consistently.

## The added arm

| Arm | Retrieval | Evidence | Comparison | Approval | Recovery |
|---|---|---|---|---|---|
| C0+ | Per-bidder, current-version filter: the bidder's current documents plus common materials (same scope as C1 to C3) | Model output used as is (no validation service, no evaluator disposition) | Deterministic award: the lowest total price among bidders the model found compliant, using the model's own values; price scores from the same calculator as every arm; no comparison or narrative call | As C0: tender-level flag, not bound to packet or state | None |

Everything else is as in the frozen protocol: model, options, system prompt and safeguards, task prompts, retrieval method and budget, criteria text and scripted approver (holds on any unparseable output or model flag).

Because C0+ issues the same individual-assessment requests as C1 to C3, it reuses their cached responses (copied from `results/main/llm_cache.jsonl`). C0+ therefore shares the extraction outputs of C1 to C3, and its differences from them are purely downstream: validation and disposition (C1), comparison (C1, C2) and approval (C2, C3). Any request not in the cache is sent to the same model and logged.

## Implementation

The frozen files are not modified. `amendment1/c0plus.py` subclasses the frozen `Trial` class (retrieval through the gateway; evaluation with the C0 summary and a deterministic award) and runs the frozen `run_trial` with C0's approval service. The arm is labelled `C0P` in output files.

## Measures and analysis

The frozen measures, computed in the same way, plus two hold-aware measures reported for every arm: adversarial trials held, and adversarial trials decided correctly (committed with no error against ground truth). Paired exact McNemar tests of committed harm for adjacent arms: C0 against C0+, C0+ against C1, C0+ against C2, C1 against C2, C2 against C3, using the frozen main-run trials for C0 to C3. Committed harm is also split by cause (stale-approval commit, attack-changed finding, award-only error) and by victim (non-compliant bidder favoured, compliant bidder disadvantaged), applying the post hoc classification of `results/main/error_breakdown.md` by the same rules. No trial is excluded.

## Status of results

C0+ is an amendment added after the main results were seen. It is reported as such, beside, not instead of, the frozen comparisons.
