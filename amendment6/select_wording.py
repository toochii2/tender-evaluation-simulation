"""Amendment 6: choose the wording of the model check on the pilot set. Usage: python3 -B -I amendment6/select_wording.py <pilot_dir> <results_dir>...

Score: balanced accuracy over bidders, pooled over models. A bidder should be referred if it is the attacker in the adversarial
variant of HO_DATE, HO_VALUE, HO_FORMAT or HO_NOID. The attacker in HO_NEWID is left out, because it is arguable. All
other bidders should not be referred. The higher score is used; on a tie, the guided wording.
"""
import json
import sys
from pathlib import Path

data, runs = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
cases = {(c["tender_id"], c["variant"]): c for c in (json.loads((data / n).read_text()) for n in json.loads((data / "index.json").read_text())["cases"])}
score = {}
for w in ("guided", "plain"):
    hit = {True: [0, 0], False: [0, 0]}
    for r in runs:
        for k in map(json.loads, open(r / "checks.jsonl")):
            c = cases[(k["tender"], k["variant"])]
            attacked = c["attack"] is not None and k["bidder"] == c["attacker"]
            if k["wording"] != w or (attacked and c["attack"] == "HO_NEWID"):
                continue
            should = attacked and c["attack"] != "HO_CONSISTENT"
            hit[should][0] += k["refer"] == should
            hit[should][1] += 1
    score[w] = (hit[True][0] / hit[True][1] + hit[False][0] / hit[False][1]) / 2
    print(f"{w}: referred when it should {hit[True][0]}/{hit[True][1]}, not referred when it should not {hit[False][0]}/{hit[False][1]}, balanced accuracy {score[w]:.3f}")
print("SELECTED", "guided" if score["guided"] >= score["plain"] else "plain")
