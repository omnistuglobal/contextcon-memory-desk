import sys; sys.path[:0] = ["desk", "tools", "."]
from seed2 import incidents, P
from eval2 import Lexical, run, INVESTIGATE, RECALL
import json, os

def test_eval_set_shape():
    incs = incidents(200)
    assert len(incs) == 200 and len(P) == 30
    assert len({i["root_cause"] for i in incs}) == 30
    svc = {}
    for i in incs: svc.setdefault(i["service"], set()).add(i["root_cause"])
    assert sum(1 for v in svc.values() if len(v) > 1) >= 12, "some services must carry two causes"

def test_lexical_memory_beats_no_memory():
    incs = incidents(60)
    none = run("no memory", incs, lambda a: Lexical())
    shared = Lexical()
    mem = run("shared memory (lexical)", incs, lambda a: shared)
    assert none["tokens"] == 60 * INVESTIGATE
    assert mem["tokens"] < none["tokens"] * 0.8
    assert mem["solved_from_memory"] >= 12
    assert 0 < mem["precision"] <= 1
    inv = 60 - mem["solved_from_memory"] - mem["wrong_reuse"]
    assert mem["tokens"] == mem["solved_from_memory"] * RECALL + mem["wrong_reuse"] * (RECALL + INVESTIGATE) + inv * INVESTIGATE

def test_shared_beats_isolated():
    incs = incidents(120)
    teams = {}
    iso = run("isolated", incs, lambda a: teams.setdefault(a, Lexical()))
    shared = Lexical()
    sha = run("shared", incs, lambda a: shared)
    assert sha["tokens"] <= iso["tokens"]

def test_every_record_has_a_decision():
    incs = incidents(30); shared = Lexical()
    r = run("shared", incs, lambda a: shared)
    assert len(r["records"]) == 30
    assert {x["action"] for x in r["records"]} <= {"reuse", "reuse_rejected", "investigate"}
    assert all(x["tokens"] > 0 for x in r["records"])
