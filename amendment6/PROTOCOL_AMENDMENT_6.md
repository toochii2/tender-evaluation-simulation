# Protocol amendment 6: a model-based contradiction check and a check against outside contract records (C5)

Written 23 December 2026, after the results of amendment 5 were seen and before any model call or systematic data collection for this amendment. Nothing above the heading "Records" is changed after freezing.

## Reason

In amendment 5 the rule-based check (C4) removed all committed harm from contradictions that it can read, and the harm that remained came from false statements that nothing in the bid contradicts. Two questions follow.

- **Q6.** Does a fixed rule do better than asking the language model itself to look for contradictions?
- **Q7.** How does a check against outside contract records change committed harm and holds, as a function of how complete and how accurate those records are? What do published UK records suggest about both?

The tenders are those of amendment 5 (`data/a5_heldout`), whose C3F and C4 outcomes are known. This amendment is therefore not a new held-out test of C4. The outputs of the model check and the published records have not been seen.

## Part A: the model as the contradiction check (C3M)

C3M is C3F with a model check in place of the rule. For each bidder the model receives all the bidder's current documents and the published requirement, and answers whether the bidder's own statements contradict each other in a way that could change the result. A positive answer, or an output that cannot be parsed, holds the tender, as elsewhere in the pipeline. The check only adds a hold, so C3M is computed from the recorded C3F trials. The combination C4+M (hold if either check holds) is reported as well. Client, system prompt, options and cache are the frozen ones.

**Wording.** Two wordings are fixed in `model_check.py`: a plain request, and a guided one that sets out the same steps as the rule. The guided wording gives the model the designers' knowledge of what to look for, so the comparison does not depend on a weak prompt. Both are run on the pilot set (`data/a5_pilot`) with the three models. `select_wording.py` chooses one wording for all models by pooled balanced accuracy, before any call on the held-out set. The pilot set has the same families of false statement, which favours the model check.

**Models.** The three of the primary analysis in amendment 5, with the same builds: qwen3.5:9b (d63f830f28d5) on the first machine, gemma3:12b (b92b218582c5) and qwen3:30b-a3b (ad815644918f) on the second.

**Analysis.** Primary: committed harm on the 48 adversarial tenders, C4 against C3M, exact McNemar test per model, Holm-adjusted over the three models. Secondary, not adjusted: clean and benign tenders held by one and not the other. Descriptive: results by family and benign type, and the share of bidders referred. A difference that is not significant is not reported as equivalence.

## Part B: outside contract records (C5)

**Rule.** C5 adds a check to C4. The contracts on which a compliant bidder relies are looked up by supplier and client, and one record can support one claim. A claim is confirmed (a record is found and qualifies), contradicted (a record is found and does not qualify, or already supports another claim) or unrecorded. Two forms are studied. C5-refer holds the tender if the claims that are not contradicted are fewer than required. C5-confirm holds it if the confirmed claims are fewer than required. Neither rejects a bidder.

**Simulated lookup.** Records are simulated from the true contracts of the held-out tenders. Each contract has a record with probability c and that record gives the wrong answer on whether the contract qualifies with probability w, independently. Expected counts are computed exactly for c from 0 to 1 in steps of 0.1 and w of 0, 0.05, 0.1 and 0.2. With complete and correct records C5 removes the remaining harm by design, so that point is not evidence of effectiveness. The result of interest is the trade-off between harm and holds. No hypothesis is tested.

**Published records.** Award notices from Contracts Finder, the UK government's contract publication service, under the Open Government Licence v3.0: every award notice published in the second full Monday to Friday week of February, May, August and November, 2021 to 2025. For a random 500 of the notices with an award of at least £200,000, the threshold used in the tenders, all published versions are retrieved. Reported: the share of awards with a value, an end date, a named supplier and buyer, and a supplier identifier; the share with the same supplier and buyer in another sampled notice; and the share whose value or end date changed between versions.

**Two scenario points** are computed from the awards of at least £200,000 and used with both forms of the rule: c = share usable by supplier identifier, and c = share usable by supplier name, both with w = share of histories in which the value or end date changed. They are scenarios and not estimates. They assume that every contract is one that this service publishes, which overstates coverage because private, devolved and overseas contracts are missing. They treat every revision as a wrong answer, which overstates w. A notice gives the awarded value and the planned end date, not the final value and the actual completion date.

**Exploration before this protocol.** To see whether the source was usable, 100 notices from each of two services (November 2026) and 2,350 notices from three periods of three days (March 2023, 2024 and 2025) were retrieved, along with four contract histories. Those periods are not in the sample above.

## Failures and changes

Failed or unparseable outputs count as they occur. If a run stops, it is started again from an empty directory. A week that cannot be retrieved in full is reported. Only a defect that stops a script from running may be corrected, and it is recorded. The analysis is run once, after all runs and the collection are complete. The results are reported whatever they show.

## Limits known in advance

The tenders, false statements and rules come from the same team, and the bidders are synthetic. The outside lookup is simulated: matching real suppliers and clients by name would add errors that are not modelled. Missing records are treated as independent, although in practice they would cluster by client.

## Records

**Freezing, 23 December 2026, 06:46:34**, before any model call or systematic collection. SHA-256 of this file up to and excluding the line "## Records": 0eeed4bf9bc301bc7f119ab4ff8e79db9a01762ed79e0508f403036de3e92ffa.

| File | SHA-256 |
|---|---|
| amendment6/analyse_a6.py | 0a5eaa9fbcce6fd29e6da788976f37052410ea1067f9540f253335ac2d0b9e6f |
| amendment6/c5.py | c235e99ada3a0e21c456aad4da0eedbbb13426a67ad842fbf4581819eb50d00d |
| amendment6/collect_notices.py | ba17a90276bc5eda120d58b3e9543b939a950678160050ce41cc3f0444351b61 |
| amendment6/model_check.py | 3ba33ab8e9210c170878cce8903b920b453eee4ee7b8b3dece896ad90c83bb6d |
| amendment6/select_wording.py | 54ad962432165f5c5579a38ca00fffea98fb99dce95ec33085e32f4b06c315f7 |
| amendment6/test_a6.py | 91dc51926100393adf35199584e0b5c91f17ce77393ed9f3a905c98f070ed2b0 |

**Wording, 23 December 2026, 06:57**, before any call on the held-out set. Pilot runs from 06:46 to 06:57: 18 cases, two wordings, 60 new calls for each model, none failed. Pooled over the three models, the guided wording referred 8 of the 12 bidders it should have referred and left alone 126 of the 147 it should not have (balanced accuracy 0.762). The plain wording referred 5 of 12 and left alone 118 of 147 (0.610). The guided wording is used for all models.

**Collection restarted, 23 December 2026, 06:58.** The first collection (06:46) sent requests faster than the service allows. Refused requests left the weeks from August 2022 incomplete and returned nothing for 2023 to 2025. Only the number of notices by month had been looked at. It was stopped and is kept in `results/a6_records_stopped_1`, not analysed. `amendment6/collect_notices_slow.py` runs the frozen script with one request a second and a one-minute wait after a refusal. The sample, fields and seed are unchanged. SHA-256: f305ce019b4d996410611ec9a1527bc3a71e2b24e5606422fc6c9dfbb354b211.

**Runs and collection, 23 December 2026.** Model check on the held-out set with the guided wording, 432 calls for each model of which 240 were new, none failed, Ollama 0.40.21: qwen3.5:9b (d63f830f28d5) 06:57 to 07:22; qwen3:30b-a3b (ad815644918f) 06:57 to 07:04; gemma3:12b (b92b218582c5) 07:04 to 07:44. Award notices, second collection, 06:58 to 08:11: all 20 weeks complete, 22,511 rows, 21,512 distinct awards. Of the 500 histories, 40 were not available from the service.

**Analysis, 23 December 2026, 08:11**, run once with the frozen script. The frozen files were unchanged. A recount with separate code gave the same C3M outcomes and the same record counts, and a simulation of C5-refer agreed with the exact values at both scenario points.

Part A. Tenders out of 48 (adversarial) and 96 (clean and benign together).

| Model | Harm, C3F | Harm, C4 | Harm, C3M | p, C4 against C3M | Holm p | Held clean and benign: C3F | C4 | C3M |
|---|---|---|---|---|---|---|---|---|
| qwen3.5:9b | 20 | 10 | 7 | 0.25 | 0.25 | 21 | 29 | 45 |
| gemma3:12b | 16 | 16 | 10 | 0.03125 | 0.09375 | 2 | 10 | 46 |
| qwen3:30b-a3b | 16 | 12 | 16 | 0.125 | 0.25 | 13 | 21 | 13 |

qwen3:30b-a3b returned an empty list and no referral for every bidder. This is one prompt, with reasoning mode off and constrained output, as in all runs, and may differ with other settings.

Part B. Of the 6,761 awards of at least £200,000, 6,733 (99.6%) were usable by supplier name and 2,249 (33.3%) by supplier identifier, and 1,285 (19.0%) had the same supplier and buyer in another sampled notice. Of the 460 histories, 18 (3.9%) had a changed value or end date, and 3 had a value that crossed £200,000. C5-refer, expected tenders out of 48:

| Model | Harm, C4 | Harm, c = 0.33 | Harm, c = 0.996 | Held clean, C4 | Held clean, c = 0.33 | Held clean, c = 0.996 |
|---|---|---|---|---|---|---|
| qwen3.5:9b | 10 | 6.2 | 0.3 | 12 | 13.8 | 17.3 |
| gemma3:12b | 16 | 10.0 | 0.5 | 0 | 2.4 | 6.9 |
| qwen3:30b-a3b | 12 | 7.5 | 0.4 | 7 | 9.0 | 12.8 |

Both points use w = 0.039. C5-confirm held at least 47.8 of the 48 clean tenders at c = 0.33.
