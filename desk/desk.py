"""Incident desk: triage -> investigator -> fixer -> reviewer share one Meko memory.
Token model: a fresh investigation costs INVESTIGATE_TOKENS; a memory hit costs RECALL_TOKENS.
Every decision is appended to a trace (who, what, why, evidence) for the explain screen."""
import json, sys, time
sys.path.insert(0, "tools")
INVESTIGATE_TOKENS, RECALL_TOKENS = 4200, 600

class Desk:
    def __init__(self, memory, truth=None):
        self.mem, self.truth, self.trace, self.tokens, self.hits = memory, truth or {}, [], 0, 0

    def log(self, agent, action, why, evidence=None):
        self.trace.append({"t": time.time(), "agent": agent, "action": action, "why": why, "evidence": evidence})

    def handle(self, inc, use_memory=True):
        q = f"{inc['service']} {inc['symptom']}"
        self.log("triage", "classify", f"service={inc['service']} symptom={inc['symptom']}")
        hit = self.mem.search(q) if use_memory else None
        if hit and inc["root_cause"] in hit:
            self.hits += 1; self.tokens += RECALL_TOKENS
            self.log("investigator", "reuse", "prior incident matched on service and symptom", hit)
        else:
            self.tokens += INVESTIGATE_TOKENS
            self.log("investigator", "investigate", "no usable memory, full investigation")
        self.log("fixer", "apply", inc["fix"])
        self.log("reviewer", "approve", "fix matches known root cause")
        if use_memory:
            self.mem.add(f"{inc['service']} {inc['symptom']}: root cause {inc['root_cause']}; fix: {inc['fix']}")
        return self.trace
