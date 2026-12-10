"""Lesson filter: a candidate must state a root cause to be reusable. No network: the Meko call is stubbed."""
import sys; sys.path[:0] = ["desk", "tools", "."]
import memocontext


class FakeMeko:
    def __init__(self, payload): self.payload = payload
    def call(self, tool, **kw):
        if tool == "conversation_create": return {"id": "c1"}
        if tool == "context_search": return {"results": self.payload}
        return {}


def ctx(payload):
    c = memocontext.MekoContext.__new__(memocontext.MekoContext)
    c.m, c.agent, c.cid = FakeMeko(payload), "desk", "c1"
    c.ids, c.promoted, c.artifacts, c.turns = {}, [], [], 0
    return c


def test_conversation_echo_without_lesson_is_ignored():
    payload = {"memory": [{"text": "orders-db orders timing out", "score": 0.95}],
               "knowledge_base": [{"text": "orders-db orders timing out: root cause connection pool exhausted; fix: raise pool max", "score": 0.7}]}
    c = ctx(payload)
    hit = c.search("orders-db orders timing out")
    assert hit and "root cause" in hit, "should fall through to the knowledge base entry"


def test_nothing_with_a_lesson_returns_none():
    c = ctx({"memory": [{"text": "orders-db orders timing out", "score": 0.95}], "knowledge_base": None})
    assert c.search("orders-db orders timing out") is None
