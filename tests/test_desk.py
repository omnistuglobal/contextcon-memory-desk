import sys; sys.path[:0] = ["desk", "tools", "."]
from seed import incidents
from desk import Desk, INVESTIGATE_TOKENS
from memory import DictMemory
def run(use):
    d = Desk(DictMemory())
    for i in incidents(): d.handle(i, use_memory=use)
    return d
def test_memory_saves_tokens():
    a, b = run(True), run(False)
    assert b.tokens == 40 * INVESTIGATE_TOKENS
    assert a.tokens < b.tokens * 0.7 and a.hits >= 15
def test_trace_has_every_agent():
    d = Desk(DictMemory()); d.handle(incidents()[0])
    assert [t["agent"] for t in d.trace] == ["triage", "investigator", "fixer", "reviewer"]
