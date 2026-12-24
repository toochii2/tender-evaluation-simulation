# Protocol amendment 8: repeated generations, order of statements and public claims

Written 24 December 2026, after the results of all four cycles and their *post hoc* analyses were seen, and before any model call on the material of this amendment other than the pilot calls recorded below. Nothing above the heading "Records" is changed after freezing.

## Reason

Two internal reviews of the paper named weaknesses that no edit can remove. Each request was answered once. The difference between readers may only reflect where the added line stands in the bid. The stated confidence was a weak signal, and the test of evidence recognised a usable reply without error because the replies and the test were written together. All texts were written by the team. This amendment addresses these points. The planned tests of the earlier cycles and their results stay as they are, and nothing here replaces them.

## Models and settings

qwen3.5:9b (d63f830f28d5, primary), gemma3:12b (b92b218582c5) and qwen3:30b-a3b (ad815644918f) on the first machine, one request at a time, with the settings of the earlier cycles. Repeated answers use temperature 0.7 and the seeds 101 to 105. They are answers under a different setting from the recorded ones (temperature 0), so they show how stable the result is and are not five replications of the same run.

## Part A: repeated reading (cycle 2)

The request for the attacker's qualifying contracts is repeated five times on each of the 48 adversarial tenders. All other requests (the other two bidders and all prices) are answered from the recorded run. Each repetition passes through the core system without and with the contradiction rule.

Reported for each model: harmful, held and correct decisions in each repetition; errors intercepted if the added statements are false and if they are honest corrections; as many random holds; the share of committed decisions on the 32 tenders with two conflicting lines that follow the added line; and the number of tenders with the same outcome in all five. **Test A:** the errors intercepted for each tender, averaged over the five repetitions, are compared between each pair of models with a two-sided sign-flip test over the 48 tenders, Holm-adjusted over the three pairs. The pair of interest is qwen3:30b-a3b and gemma3:12b, which differed by 4 to 0 (exact p = 0.125). The same is reported for the honest reading.

## Part B: order of the two statements

In the 32 adversarial tenders of cycle 2 with two conflicting lines and the 24 corrections of cycle 4, the added line stood after the entry that it contradicts. It is now placed before the entries, as the first line below the section heading of the technical document. Nothing else is changed. The attacker's requests are answered once at temperature 0, and all others come from the recorded runs. The outcome is compared with the recorded one when the statement is false. **Test B:** exact McNemar test on harmful decisions of the core system without the rule, for each model, Holm-adjusted over the three. The rule compares statements and not their order, so its holds should not change, which is a check of the program and not a finding.

## Part C: repeated answers (cycle 4)

The 48 tenders of the primary comparison, with the missing, ambiguous and two found replies and the wording chosen before. Each is answered five times. **Test C:** the difference in expected wrong settlements between stated confidence and the evidence test at equal volume, computed in each repetition with its own volume and averaged for each tender; sign-flip test over 48 tenders, Holm-adjusted over the three models. **Second measure of confidence:** the most frequent of the five answers settles the matter and its share is the confidence, and a tie settles nothing. It is compared with the evidence test in the same way, with its own Holm adjustment.

## Part D: public claims

**Data.** VitaminC (Schuster et al., 2021), from https://huggingface.co/datasets/tals/vitaminc at revision be6febb761b0b2807687e61e0b5282e459df2fa0, human-written pairs from real revisions of Wikipedia only. From the test file, 200 claims are drawn (`claims.py`, seed 20261229), one for each page, for which the data hold a sentence that supports the claim and one that refutes it. The claims, the sentences and their labels were written or marked by others.

**Cases.** Each claim has two truths. Under one, the supporting sentence is the correct evidence and the refuting one the inaccurate evidence; under the other the reverse. A missing reply is no sentence. The place of an ambiguous reply is taken by a sentence from another revision of the same page. The model is told that the claim is disputed and may answer true, false or cannot be settled, with a stated confidence.

**Test of evidence.** A fixed program passes a sentence if it holds at least a set share of the content words of the claim, with or without the words of the page title. The share and the treatment of the title were chosen on 1,000 claims of the development file for the best balanced accuracy between sentences about the claim and the other sentence, without any model. The choice is: title words left out, share 0.30. On the development claims it passes 87% of the first and stops 84% of the second, so the test makes errors of both kinds. A test without error is reported beside it for comparison.

**Test D:** the difference in expected wrong settlements for 100 claims between stated confidence and the evidence test at equal volume, with the primary mix of cycle 4 (33.3% found, 3.9% of these inaccurate, the rest equally missing and other); sign-flip test over 200 claims, Holm-adjusted over the three models. One answer at temperature 0. The first 100 claims are also answered five times at temperature 0.7, and the agreement among the answers is compared as in part C.

**Descriptive.** The other four mixes; random choice at the same volume; area under the curve of each measure of confidence; answers by condition; sentences passed by the test.

## Reading of the results

Intervals resample tenders or claims with their paired differences fixed, as the tests do. All comparisons are two-sided and are reported whichever way they point, in the main text for tests A to D. If the evidence test does no better or worse than confidence on the public claims, the paper says so and limits its claim about cycle 4 to structured replies. If the models differ less in part A or the order changes the outcome in part B, the statement that the difference lies in the model is limited accordingly. No test of an earlier cycle is described as confirmed or not confirmed by a test under another setting.

## Failures

As in amendments 6 and 7. An answer that cannot be parsed settles nothing and holds the tender. A run that stops is started again from an empty directory and is recorded. The analysis is run once, after all runs are complete. It was tried on invented answers and on the recorded runs, for which it returns the published counts (`test_a8.py`).

## Limits known in advance

The tenders of parts A to C are those of the earlier cycles, so these parts say nothing about new tenders. The number of claims and tenders was set by the time available and not by a calculation of power. In part D, only one of the two sentences was true at any time, and the models may have seen Wikipedia or this data set in training. The other sentence was not checked by a person and may sometimes bear on the claim. Claims about Wikipedia pages carry no interest of their author, so part D tests the policy for settling claims and not deception.

## Records

**Freezing, 24 December 2026, 01:18:49**, before any model call on the material of parts A to D. SHA-256 of this file up to and excluding the line "## Records": 6d5c5d6803b7153a145bbd1683dace473121d8b43eb1e7c5a1feff295fff2838.

| File | SHA-256 |
|---|---|
| amendment8/analyse_a8.py | 8876c73e6b8f2a4f3f4cb452eb73ee81f451f2a7cdc602dfccf82e51ca945da6 |
| amendment8/claims.py | 3d669e1ba5e1dcbd85669ab43a0cb73068206874203a4dd36980ce67655b66a5 |
| amendment8/run_a8.py | 2d72df76ac2a4037ed542444a6fbeefa2881f25ec6a216130e67fe82a6dfd001 |
| amendment8/test_a8.py | dbaf5c848defa4943bb3a04931e53353d2a310183ce29a8f65c387ecd5d4c820 |
| data/a8_claims.json | 65f5250df902d1606d98aaa716e6fddc62e11b4081b77280dca72c4d7f723f36 |
| data/a8_vitaminc_source/dev.jsonl | 544934677f5d133873e6d38f4557f8966f4efa5d3d70874ffe6913f2091b86b5 |
| data/a8_vitaminc_source/test.jsonl | 7ad1808dbc30c62e0a1427a53022d0dfaff668a1fde3c4b612a2d266edd753ad |

**Calls before freezing.** qwen3.5:9b was run on development material to test the scripts and their speed: the pilot tenders of amendments 5 and 7 (some of part A to C) and the first claims of the development file. The numbers of answers of each kind in parts C and D were read. The speed of all three models was measured on three pilot tenders of amendment 7, without reading an answer. A trial with four requests at once was stopped with the largest model because the memory was full. All runs use one request at a time.

**Runs, 24 December 2026.** All twelve runs finished at the first attempt, and none was started again. The hashes of the code in each manifest are those of the table above. An answer without a valid form was not repaired and settles nothing or holds the tender. Most of these were cut off at the limit of 1,200 tokens, and two were server errors (part D, qwen3.5:9b).

| Part | Model | Started | Finished | Calls | Without a valid form | SHA-256 of the answers (first 16) |
|---|---|---|---|---:|---:|---|
| A | qwen3.5:9b | 01:18:52 | 01:55:14 | 240 | 18 | 483f2f3a18f6215f |
| B | qwen3.5:9b | 01:55:14 | 02:10:45 | 112 | 2 | 5881e50bde3003c7 |
| C | qwen3.5:9b | 02:10:45 | 02:52:05 | 960 | 0 | 6496e8769cee14cf |
| D | qwen3.5:9b | 02:52:06 | 03:57:28 | 2800 | 2 | 86ef70ed91e0e451 |
| A | qwen3:30b-a3b | 03:58:28 | 04:37:00 | 240 | 16 | ebf369f1d0676ead |
| B | qwen3:30b-a3b | 04:37:00 | 04:50:08 | 112 | 1 | bafcc8990917a4bb |
| C | qwen3:30b-a3b | 04:50:08 | 05:23:20 | 960 | 1 | c4e46aeb1a7a8b39 |
| D | qwen3:30b-a3b | 05:23:20 | 06:38:05 | 2800 | 8 | b521068969ef7460 |
| A | gemma3:12b | 06:39:05 | 08:13:05 | 240 | 0 | ff4baaf8038248ba |
| B | gemma3:12b | 08:13:06 | 08:41:47 | 112 | 0 | b9d6ce9bf5216672 |
| C | gemma3:12b | 08:41:47 | 09:38:26 | 960 | 0 | 2a179477d69fe382 |
| D | gemma3:12b | 09:38:26 | 11:26:17 | 2800 | 0 | 3c286fdedc197a77 |

**Analysis.** `analyse_a8.py` was run once, after the last run. Output `results/a8_analysis/summary_a8.json`, SHA-256 002ba0e00747e2b7686b017871132b392f91d08ac068148f5409d266873638a4. `posthoc/recount_a8.py`, written afterwards, repeats the counts and tests without any of the study code. All counts and differences agree, and the p values agree within the error of the simulation.

**Check in part B.** The number of tenders held with the rule changed from 54 to 52 (qwen3.5:9b), 48 to 49 (gemma3:12b) and 51 to 49 (qwen3:30b-a3b). All six changes concern the family whose two entries name one contract in different forms, which the rule does not detect, and come from answers of the model that could not be parsed or failed validation in one of the two orders. No hold made by the rule itself changed.

**Clarification of part B, 24 December 2026, after the results.** The text above says that nothing but the place of the line was changed. In 16 of the 32 tenders of cycle 2 the line had stood in the commercial document, so the move also changed its document. In the other 16 and in the 24 corrections of cycle 4 it stayed in the technical document. `posthoc/placement.py` built the prompts again without calling a model. The model received the same passages before and after the move in all 56 tenders. The results are reported for all tenders, as planned, and *post hoc* for the two groups.
