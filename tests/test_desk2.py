"""The deeper desk, exercised against a fake Meko context so the test needs no network."""
import sys; sys.path[:0] = ["desk", "tools", "."]
from desk2 import ContextDesk, INVESTIGATE_TOKENS, RECALL_TOKENS


class FakeCtx:
    def __init__(self, lessons=()):
        self.lessons, self.last_score = list(lessons), 0.0
        self.added, self.promoted, self.artifacts, self.turns, self.token_events = [], [], [], 0, []

    def search(self, q, floor=0.45):
        self.last_score = 0.8
        for text in self.lessons:
            if q.split()[0] in text:
                return text
        return None

    def add(self, key, text): self.added.append(f"{key}: {text}")

    def promote(self, text): self.promoted.append(text); return True

    def put_trace(self, incident_id, trace):
        h = f"hash-{incident_id}"; self.artifacts.append({"incident": incident_id, "hash": h}); return h

    def log_incident(self, alert, decision, why, tokens, meta=None):
        self.turns += 1; self.token_events.append(tokens)


INC = {"id": "INC-1", "service": "orders-db", "symptom": "orders timing out", "root_cause": "connection pool exhausted", "fix": "raise pool max"}


def test_reuse_writes_memory_promotes_and_stores_trace():
    ctx = FakeCtx(lessons=["orders-db orders timing out: root cause connection pool exhausted; fix: raise pool max"])
    d = ContextDesk(ctx)
    rec = d.handle(INC)
    assert rec["action"] == "reuse" and rec["tokens"] == RECALL_TOKENS
    assert ctx.added and ctx.promoted and ctx.artifacts and ctx.turns == 1
    assert rec["artifact"] == "hash-INC-1" and rec["promoted"] is True
    assert ctx.token_events == [RECALL_TOKENS]


def test_wrong_recall_is_rejected_and_charged_full():
    ctx = FakeCtx(lessons=["orders-db orders timing out: root cause bad schema migration; fix: revert"])
    d = ContextDesk(ctx)
    rec = d.handle(INC)
    assert rec["action"] == "reuse_rejected"
    assert rec["tokens"] == RECALL_TOKENS + INVESTIGATE_TOKENS
    assert d.wrong == 1 and d.correct == 0


def test_no_memory_investigates():
    ctx = FakeCtx()
    d = ContextDesk(ctx)
    rec = d.handle(INC)
    assert rec["action"] == "investigate" and rec["tokens"] == INVESTIGATE_TOKENS
    s = d.summary()
    assert s["solved_from_memory"] == 0 and s["precision"] is None and s["artifacts"] == 1
