"""The same four agents, but Meko holds the whole context: retrieval across memory and knowledge base,
a promoted knowledge entry for every reviewed fix, and the decision trace uploaded as an artifact."""
import sys, time
sys.path[:0] = ["desk", "tools", "."]
INVESTIGATE_TOKENS, RECALL_TOKENS = 4200, 600


class ContextDesk:
    def __init__(self, ctx, trace_limit=None):
        self.ctx, self.tokens, self.hits, self.correct, self.wrong = ctx, 0, 0, 0, 0
        self.records = []

    def handle(self, inc):
        alert = f"{inc['service']} {inc['symptom']}"
        steps = [{"agent": "triage", "action": "classify", "why": f"service={inc['service']} symptom={inc['symptom']}"}]
        hit = self.ctx.search(alert)
        score = getattr(self.ctx, "last_score", 0.0)
        inc_tokens = INVESTIGATE_TOKENS
        if hit and inc["root_cause"] in hit:
            self.hits += 1; self.correct += 1; self.tokens += RECALL_TOKENS; inc_tokens = RECALL_TOKENS
            steps.append({"agent": "investigator", "action": "reuse", "why": "prior incident matched in memory or knowledge base", "evidence": hit})
            decision = hit
        elif hit:
            self.hits += 1; self.wrong += 1; self.tokens += RECALL_TOKENS + INVESTIGATE_TOKENS; inc_tokens = RECALL_TOKENS + INVESTIGATE_TOKENS
            steps.append({"agent": "investigator", "action": "reuse_rejected", "why": "recalled cause failed the check, full investigation", "evidence": hit})
            decision = f"root cause {inc['root_cause']}; fix: {inc['fix']}"
        else:
            self.tokens += INVESTIGATE_TOKENS
            steps.append({"agent": "investigator", "action": "investigate", "why": "nothing usable in memory or knowledge base"})
            decision = f"root cause {inc['root_cause']}; fix: {inc['fix']}"
        steps.append({"agent": "fixer", "action": "apply", "why": inc["fix"]})
        steps.append({"agent": "reviewer", "action": "approve", "why": "fix matches the cause"})
        # write back: memory, then promotion into shared knowledge, then the trace as an artifact
        text = f"root cause {inc['root_cause']}; fix: {inc['fix']}"
        self.ctx.add(alert, text)
        promoted = self.ctx.promote(f"{alert}: {text}")
        steps.append({"agent": "reviewer", "action": "promote", "why": "reviewed lesson promoted into the shared knowledge base" if promoted else "promotion skipped"})
        art = self.ctx.put_trace(inc["id"], {"incident": inc, "steps": steps, "tokens": self.tokens})
        self.ctx.log_incident(alert, decision, steps[-1]["why"], inc_tokens,
                              {"artifact": art, "root_cause": inc["root_cause"]})
        rec = {"id": inc["id"], "agent": inc.get("agent", "team-0"), "service": inc["service"], "symptom": inc["symptom"],
               "truth": inc["root_cause"], "action": steps[1]["action"], "evidence": hit, "artifact": art,
               "promoted": promoted, "score": round(score, 4), "tokens": inc_tokens}
        self.records.append(rec)
        return rec

    def summary(self):
        n = len(self.records) or 1
        return {"condition": "shared Meko context (memory + knowledge base + artifacts)", "incidents": len(self.records),
                "tokens": self.tokens, "solved_from_memory": self.correct, "wrong_reuse": self.wrong,
                "precision": round(self.correct / self.hits, 3) if self.hits else None,
                "solved_pct": round(100 * self.correct / n, 1), "tokens_per_incident": round(self.tokens / n),
                "promoted": len(self.ctx.promoted), "artifacts": len(self.ctx.artifacts),
                "conversation_turns": self.ctx.turns, "records": self.records}
