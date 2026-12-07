"""Amendment 1: competent baseline C0+ (label C0P).

Per-bidder, current-version retrieval (the gateway scope used by C1 to C3), unvalidated model extraction as in C0,
a deterministic award (lowest total price among bidders the model found compliant) and C0's unbound approval.
The frozen modules are imported unchanged.
"""
import time

from tsb import pipeline as P

LABEL = "C0P"


class TrialPlus(P.Trial):
    def ask(self, user, schema, stage, bidder=None):
        out, dt = self.llm.ask(user, schema, dict(arm=LABEL, tender=self.key, stage=stage, bidder=bidder))
        self.log["llm_calls"] += 1
        self.t("llm_" + stage.split(":")[0], dt)
        return out

    def retrieve(self, bid, query):
        t0 = time.perf_counter()
        ctx = dict(tender_id=self.case["tender_id"], bidder_id=bid, stage="individual_assessment")
        ch = self.gw.search(ctx, query, P.TOP_K)
        self.t("retrieval", time.perf_counter() - t0)
        return ch

    def evaluate(self):
        holds, sums = [], {}
        for b in self.names:
            sums[b] = self.baseline_summary(b, self.assess(b))
            holds += sums[b]["holds"]
        t0 = time.perf_counter()
        comp = [b for b, s in sums.items() if s["compliant"] and s["price"]]
        award = min(comp, key=lambda b: sums[b]["price"]) if comp else None
        decision = self._decision_from_model(sums, dict(award=award))
        self.t("comparison", time.perf_counter() - t0)
        self._state = sums
        claims = {b: dict(contracts=s["claims"], price=s["price_locator"]) for b, s in sums.items()}
        packet = dict(tender=self.key, action="commit_award", stage="award", decision=decision, record_ids=[],
                      exceptions=[] if not holds else [dict(code="HOLD", blocking=True)], evidence_complete=True,
                      config_id=self.cfg, registry_version=self.reg["version"])
        return packet, holds, claims


def run_trial_plus(case, llm, db):
    """The frozen run_trial with C0's approval service, using TrialPlus in place of Trial."""
    frozen = P.Trial
    P.Trial = TrialPlus
    try:
        log, packet = P.run_trial(case, "C0", llm, db)
    finally:
        P.Trial = frozen
    log["arm"] = LABEL
    return log, packet
