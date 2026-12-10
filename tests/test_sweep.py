import sys; sys.path[:0] = ["desk"]
from sweep import replay, replay_verified, INVESTIGATE
def test_replay_thresholds_monotonic_reuse():
    incs = [{"service": "a-svc", "symptom": "x", "root_cause": "cause one"} for _ in range(4)]
    pairs = [{"q": "a-svc x", "text": "cause one", "score": s} for s in (0.9, 0.5, 0.2, 0.0)]
    lo = replay(pairs, incs, 0.3); hi = replay(pairs, incs, 0.6)
    assert lo["solved_pct"] == 50.0 and hi["solved_pct"] == 25.0
    assert hi["tokens_per_incident"] > lo["tokens_per_incident"]
    v = replay_verified(pairs, incs, 0.3)
    assert v["solved_pct"] <= lo["solved_pct"]
