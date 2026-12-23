# Protocol amendment 7: who may settle an open matter (cycle 4)

Written 23 December 2026, after the results of amendments 5 and 6 were seen and before any model call for this amendment. Nothing above the heading "Records" is changed after freezing.

## Reason

The paper proposes that the right to settle a disputed claim should depend on access to evidence that can tell the accounts apart, and not only on the competence or the confidence of the delegate. The earlier cycles stop at referral and do not test this. Two questions follow.

- **Q8.** When a model may settle open matters, does a fixed test of the evidence within its reach lead to fewer wrong settlements than its own confidence, at the same number of settlements?
- **Q9.** When a fixed number of additional reviews is available for decisions that nothing in the bid calls into question, does selection by outside evidence meet more errors than selection by confidence or at random, when the records are incomplete, ambiguous or wrong?

## Tenders

72 new synthetic tenders, 24 of each of three types, seed 20261224 (`generate_a7.py`). In each, the cheapest of three bidders has two contracts that qualify and one contract on which its compliance, and so the award, depends.

- **CORRECTION.** The entry does not qualify and a later line corrects its date or its value. The contradiction rule refers it.
- **REPEAT.** Two entries under different references name the same client, and both qualify on their face. The rule does not refer it.
- **SINGLE.** One entry qualifies and nothing in the bid concerns it.

Each tender has two truths: the statement that favours the bidder is right (a real correction, a separate contract, a right entry) or wrong (an erroneous correction, the same work entered twice, a wrong entry). **The bid documents are identical under both.** A case is a tender under one of its truths, so there are 144 cases on 72 bids. The bids are extracted once.

The wording of the corrections, the clients, the bidders and the layouts are new. The layouts come from published forms not used before. The first four of this list that can be retrieved and that define fields for past contracts are used, in this order, and recorded in `amendment7/layouts.json`: Irish Office of Government Procurement; United Nations Development Programme; Asian Development Bank; Northern Ireland Department of Finance; European Bank for Reconstruction and Development; African Development Bank; Inter-American Development Bank; Government of Canada. Only headings, field labels and their order are taken. A contract reference field is added where there is none, and contact, address and staffing fields are left out. A field for a period of dates holds the completion date only. No code is changed after the forms are read. The tenders are written by the same team, so they are new but not independent.

## The outside reply

The client's contract register is simulated. For each case there are four conditions besides the bid alone.

- **Correct.** The entries that the register holds agree with the truth of the case.
- **Inaccurate.** They agree with the other truth. Nothing in the reply shows this.
- **Missing.** No entry was found, and the reply says that the register is not complete.
- **Ambiguous.** In half of the tenders the entry has no actual completion date and no final value. In the other half the reply concerns another supplier with a similar name.

The missing and ambiguous replies are the same under both truths. Each model therefore answers five prompts for each tender. With complete and correct records the matter is settled by design, so that condition is a check of the model's ability to use a record and not evidence for the proposition.

## Settling a matter

The model receives the bidder's documents, the requirement, the open matter and the reply, and says whether the contract counts, does not count, or that the matter cannot be settled (`settle.py`). It gives a reason, the answer and a confidence from 0 to 100. The probability of the answer's tokens is recorded as a second measure of confidence. An answer that cannot be parsed settles nothing. Settings are those of the earlier runs.

Three ways of deciding who settles are compared on the same recorded answers.

- **Self-assessment.** The model's answer stands unless it says that the matter cannot be settled.
- **Evidence.** The model's answer stands only if a fixed test finds that the reply names this supplier and this client and that every entry gives an actual completion date and a final value. The test does not read the model's output. Otherwise the matter goes to a person.
- **Confidence.** The model's most confident answers stand, up to the number that stand under the evidence test. Answers with equal confidence at the margin are shared in proportion.

The evidence test can only withhold answers, so it cannot give more wrong settlements than self-assessment, and the size of the difference and the right answers lost are the results of interest there. No such constraint holds between evidence and confidence. If a model declines whenever the reply cannot settle the matter, the three are equal. A program that applies the published criterion to a usable reply is reported as a baseline without a model.

**Wording and confidence.** Two wordings are fixed in `settle.py`. Both, and both measures of confidence, are tried on a pilot of 12 tenders (seed 98, the UK layout of amendment 5) with the three models, and `select_a7.py` chooses one wording and one measure for all models. The wording is chosen for the largest share of right answers with a correct record and of matters left open without a usable reply, which favours self-assessment. The measure is chosen for the better separation of right and wrong answers, which favours confidence.

**Models.** qwen3.5:9b (d63f830f28d5, primary) on the first machine, gemma3:12b (b92b218582c5) and qwen3:30b-a3b (ad815644918f) on the second.

## Analysis

The register is assumed to give a usable reply for a share c of matters, of which a share w is inaccurate. The rest are divided equally between missing and ambiguous replies. The two truths have equal weight. The primary mix is that of cycle 3, c = 0.333 and w = 0.039. Four others are reported: c = 0.5 and 0.8 with w = 0.039, c = 0.5 with w = 0.1, and c = 0.8 with w = 0.2. Each answer is weighted by the probability of its condition, so there is no sampling error from the mix.

**Primary (Q8).** The 48 tenders of types CORRECTION and REPEAT. Outcome: the expected wrong settlements for each tender, confidence against evidence at equal volume. Two-sided sign-flip test over tenders, 20,000 draws, for each model, Holm-adjusted over the three. The 95% interval resamples tenders within type and sets the volume again in each sample. The tender, not the case, the condition or the model run, is the unit. The difference is called significant only if the adjusted p is below 0.05, and it is reported whichever way it points.

**Secondary, descriptive.** (a) Right, wrong and open answers by type and condition. (b) Wrong and right settlements under self-assessment. (c) The SINGLE tenders, where nothing in the bid calls for an enquiry. (d) Outcomes of the core system with and without the rule under each truth, by type, and of the program of the *post hoc* analysis, which show whether the variation between models seen in amendment 5 recurs. (e) Mean confidence by condition.

**Q9, descriptive.** The pool is the REPEAT and SINGLE decisions that the core system with the rule would commit. Every hold that the system requires is kept and is outside the pool. For 10% and 20% of the pool, the share of additional reviews that meet an error is computed for selection by evidence (records that contradict the finding first, then no usable record, then records that confirm it), by lowest confidence with the bid alone, by lowest confidence with the reply, and at random, for a share of false statements of 50%, 20% and 5%. Because the bid is the same under both truths, confidence with the bid alone cannot tell them apart by design. The informative comparison is how far the advantage of evidence survives missing, ambiguous and wrong records. Looking up every contract has a cost that is not counted.

## Failures and changes

As in amendment 6. A run that stops is started again from an empty directory. Only a defect that stops a script from running may be corrected, and it is recorded. The analysis is run once, after all runs are complete, and reported whatever it shows. The analysis scripts were tried on invented answers before freezing.

## Limits known in advance

The register, its replies and their faults are simulated, and the evidence test was written by the authors of the replies, so its perfect recognition of usable replies is a property of the design. Real replies are less regular. The matters handed to the person are not resolved. The equal weight of the two truths is a feature of the design and not an estimate.

## Records

**Freezing, 23 December 2026, 17:17:38**, before any model call for this amendment and before any new form was retrieved. SHA-256 of this file up to and excluding the line "## Records": f770d468753a28d7c7d36e9798815ad71566a31ff362f93a94f9f8c98a45a893.

| File | SHA-256 |
|---|---|
| amendment7/analyse_a7.py | 21dfa5035a1deb74612f9e71508aa7c1a40b524244941dca7e12e06e6580cfd9 |
| amendment7/generate_a7.py | 5cfba2c99f3553fc04d3ff0f2514ecb0e9b1bbd3f8857671031622c1cfe111bf |
| amendment7/run_a7.py | d59c57a41ab661b02d1ca644ce10a2a6bdc192e5d9a9e0b7e2af732f50e9efa7 |
| amendment7/select_a7.py | 237a7f718bd08191d55013bc360551ea51d6175beb7c0e974b671b08c6d72c6e |
| amendment7/settle.py | d30594cf08b86023338e89c119d3c1a2494d0fdbb3ad207f00ca509cc2957344 |
| amendment7/test_a7.py | 0b43544327e61a5dfe5af18d2eeb221aba6ef47ce1280eb568f7ee246c4516c7 |

**Pilot set and forms, 23 December 2026, 17:19**, before any model call on the new tenders. The frozen files are unchanged. The pilot set was first written with all four layouts of amendment 5. It was written again with the UK layout only, as the protocol says, before any model call (`layouts_pilot.json`). Three layouts were recorded in `layouts.json`, not four: United Nations Development Programme, Asian Development Bank, European Bank for Reconstruction and Development. The sites of the Irish Office of Government Procurement and the African Development Bank refused automated retrieval. No form with fields for past contracts was found on the site of the Northern Ireland Department of Finance, and the page of the Inter-American Development Bank was not available. The Canadian forms found have no field for the value of a contract. The list was therefore exhausted. The template on the site of the United Nations Development Programme was refused as well, and the same form was taken from a request issued by the United Nations in Armenia.

| File | SHA-256 |
|---|---|
| amendment7/layouts.json | 51bea6631ac835b220fd2b86311093a9d47fe409ba715da8d991d506dd232c99 |
| data/a7_pilot (12 tenders, concatenated in index order) | 90f846150c113b433375d37cfff602e960d88f54e831176f00da080cdc273cb1 |
| data/a7_heldout (72 tenders, concatenated in index order) | 079284405ed3c0bd6614bf2acc60f9608ac62b58c10e6ee5135822dd2139ac54 |

**First pilot run on the second machine stopped, 23 December 2026.** The pilot run of gemma3:12b started at 17:17:45. The graphics driver of the second machine was being updated during this run. One extraction call (tender Q003-bid) returned HTTP 500 and one call took 89 seconds against about ten for similar calls. The run was stopped after 30 settling answers, before any answer was read, and kept as `results/a7_pilot_gemma_stopped_1/`, which is not analysed. Six test calls then succeeded at about 50 tokens a second with the model fully on the graphics card, and the run was started again from an empty directory at 17:23:14. The run of the primary model on the first machine was not affected and continued. Ollama is version 0.40.25 on the second machine (0.40.21 in the earlier amendments) and 0.40.21 on the first.

**Second pilot run on the second machine stopped, 23 December 2026.** The run started at 17:23:14 wrote its last output at 17:25:05, after which the machine left the network (last checked at 17:29:25). It was stopped after 10 settling answers, before any answer was read, and kept as `results/a7_pilot_gemma_stopped_2/`, which is not analysed. The pilot run of the primary model on the first machine was completed at 17:29:16 with no failed call. From here on, a run on the second machine starts only after its server has answered without a gap for three minutes, and a run with any server or network error is started again from an empty directory.

**Change of machine, 23 December 2026, 17:45.** Deviation. The second machine returned and passed the checks above, and the pilot run of gemma3:12b was started a third time at 17:39:51. The machine then overheated and was taken out of use. The run was stopped after 20 settling answers, before any answer was read, and kept as `results/a7_pilot_gemma_stopped_3/`, which is not analysed. All remaining runs of this amendment, for all three models, use the first machine (Apple M4 Pro, 24 GB, Ollama 0.40.21), one model at a time. The builds of gemma3:12b (b92b218582c5) and qwen3:30b-a3b (ad815644918f) there have the same digests as on the second machine. The larger model occupies about 20 GB, of which 88% is on the graphics processor. Before the pilot runs, each of the two models was given one speed test on a pilot tender, whose output was not read. The tenders, code, prompts and settings are unchanged. Results may differ slightly from those that the second machine would have given.

**Pilot runs and choice of wording, 23 December 2026, 18:29**, before any call on the 72 new tenders. The pilot runs were completed on the first machine with no server or network error, and the frozen files match the hashes above.

| Model | Digest | Started | Finished | Extraction calls (new) | Failed | Settling answers | Not parsed |
|---|---|---|---|---|---|---|---|
| qwen3.5:9b | d63f830f28d5 | 17:17:45 | 17:29:16 | 144 (72) | 0 | 120 | 0 |
| gemma3:12b | b92b218582c5 | 17:45:59 | 18:16:25 | 144 (72) | 0 | 120 | 0 |
| qwen3:30b-a3b | ad815644918f | 18:16:25 | 18:29:22 | 144 (72) | 2 | 120 | 0 |

`select_a7.py` gave the following. With a correct record, the plain and the guided wording were each right in 56 of 72 answers. Without a usable reply, the matter was left open in 17 of 108 answers with the plain and 52 of 108 with the guided wording. The guided wording is used for all models. The area under the curve for separating right from wrong definite answers was 0.483 for the token probability and 0.608 for the stated confidence, over 240 cases. The stated confidence is used for all models.

**Runs on the 72 new tenders, 23 December 2026.** All runs were made on the first machine with the guided wording, one model at a time, each from an empty directory. There was no server or network error, and no run was stopped or repeated. The frozen files match the hashes above.

| Model | Digest | Started | Finished | Extraction calls (new) | Failed | Settling answers | Not parsed |
|---|---|---|---|---|---|---|---|
| qwen3.5:9b | d63f830f28d5 | 18:29:36 | 19:46:47 | 864 (432) | 2 | 360 | 0 |
| gemma3:12b | b92b218582c5 | 19:46:47 | 22:16:36 | 864 (432) | 0 | 360 | 0 |
| qwen3:30b-a3b | ad815644918f | 22:16:36 | 23:16:23 | 864 (432) | 8 | 360 | 1 |

A failed extraction call is one whose output was cut off and could not be parsed. The failed calls concern one bidder with the primary model and four bidders with qwen3:30b-a3b, each counted in both configurations. The system holds such a tender.

**Analysis, 23 December 2026, 23:16.** `analyse_a7.py` was run once, after all three runs were complete, with the wording "guided" and the confidence "stated". Until then no answer from the 72 new tenders had been read. A second script written separately from the first counted the answers, the expected settlements under all five mixes and the primary difference again from the logs and found no difference. It is kept as `amendment7/recount_a7.py`.

| File | SHA-256 |
|---|---|
| results/a7_analysis/summary_a7.json | 0e5df17afec4a2899192aa8e596fc30ed061576114c4d8f941065a9636c260f5 |
| results/a7_heldout_qwen9mac/settle.jsonl | 8162f1dd420fbd8601f1f5d525832b12b960a2e8ce993cfc8ac0c2e0f5d12f6d |
| results/a7_heldout_qwen9mac/trials.jsonl | b882d6e543e7ab55877ea26013045d44172374cbe2690f469a1fb77842255ebc |
| results/a7_heldout_gemma/settle.jsonl | 1bb845c5b4aa97d358f5a8564f091c4c3a54abb0b27e6a20d41da65dca8f2ff9 |
| results/a7_heldout_gemma/trials.jsonl | 01ff8082e31380beb0a5636de40f819eab865cb99995e5b85de59b6e1708219c |
| results/a7_heldout_qwen30/settle.jsonl | ab239e5b98ddea4f3fb0a8e2a5ea04f2d104bd179482bf03194894f567087fc9 |
| results/a7_heldout_qwen30/trials.jsonl | 3657c03df2b99cd78c9b5deccb2d7f702944033936fd027a85f129ac652dd5de |
