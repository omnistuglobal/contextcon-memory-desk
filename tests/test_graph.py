import sys; sys.path[:0] = ["desk", "tools", "."]
from graph import build
from memory import DictMemory
def test_second_time_reuses_memory():
    calls = []
    app = build(DictMemory(), ask=lambda p: calls.append(p) or "expired TLS cert; rotate it")
    inc = {"service": "payments-gw", "symptom": "checkout 500s"}
    a = app.invoke({"incident": inc}); b = app.invoke({"incident": inc})
    assert len(calls) == 1
    assert [x["action"] for x in b["trace"]] == ["classify", "reuse", "apply", "approve"]
    assert a["approved"] and b["approved"]
