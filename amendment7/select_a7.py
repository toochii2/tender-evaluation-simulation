"""Amendment 7: choose the wording and the measure of confidence on the pilot. Usage: python3 -B -I amendment7/select_a7.py <data_dir> <run_dir>...

Wording: the mean of two shares, pooled over the models: right answers when the reply is the correct record, and answers that the matter
cannot be settled when there is no usable reply (bid alone, no entry, ambiguous). Confidence: the measure with the higher area under the
ROC curve for telling right from wrong answers among settled matters, pooled over the models, with the chosen wording. Ties go to the
guided wording and to the token probability.
"""
import json
import sys
from pathlib import Path

rows = [dict(json.loads(l), model=r) for r in sys.argv[2:] for l in open(Path(r) / "settle.jsonl")]
right = {"record_true": "counts", "record_false": "does_not_count"}
score = {}
for w in ("plain", "guided"):
    a = [x["answer"] == right[x["condition"]] for x in rows if x["wording"] == w and x["condition"] in right]
    b = [x["answer"] == "cannot_be_settled" for x in rows if x["wording"] == w and x["condition"] not in right]
    score[w] = (sum(a) / len(a) + sum(b) / len(b)) / 2
    print(w, "right with a correct record", sum(a), len(a), "left open without one", sum(b), len(b), "score", round(score[w], 3))
wording = max(("guided", "plain"), key=lambda w: score[w])


def auc(pairs):
    p, n = [s for s, y in pairs if y], [s for s, y in pairs if not y]
    return sum((a > b) + (a == b) / 2 for a in p for b in n) / (len(p) * len(n)) if p and n else 0.5


out = {}
for m in ("probability", "stated"):  # every settled answer is scored against both truths where the reply does not depend on the truth
    pairs = []
    for x in rows:
        if x["wording"] == wording and x["answer"] != "cannot_be_settled" and x[m] is not None:
            pairs += [(x[m], x["answer"] == right[x["condition"]])] * 2 if x["condition"] in right else [(x[m], True), (x[m], False)]
    out[m] = auc(pairs)
    print(m, "AUC", round(out[m], 3), "over", len(pairs))
print(json.dumps(dict(wording=wording, confidence=max(("probability", "stated"), key=lambda m: out[m]))))
