"""Benchmark: tokens and reuse with vs without shared Meko memory. Writes data/bench.json and data/trace.json."""
import sys, json; sys.path[:0] = ["desk", "tools", "."]
from seed import incidents; from desk import Desk, INVESTIGATE_TOKENS
from memory import MekoMemory, DictMemory
def main(real=True):
    mem = MekoMemory("bench") if real else DictMemory()
    d = Desk(mem); incs = incidents()
    for i in incs: d.handle(i)
    base = len(incs) * INVESTIGATE_TOKENS
    out = {"incidents": len(incs), "with_memory_tokens": d.tokens, "without_memory_tokens": base,
           "saved_pct": round(100 * (1 - d.tokens / base), 1), "reuse_hits": d.hits, "backend": "meko" if real else "offline"}
    json.dump(out, open("data/bench.json", "w"), indent=1); json.dump(d.trace, open("data/trace.json", "w"), indent=1)
    print(out)
if __name__ == "__main__": main(real="--offline" not in sys.argv)
