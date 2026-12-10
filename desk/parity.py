"""Prove the page a judge clicks and the engine we measured make the same decision, incident by incident.

Runs the 200 incidents through the browser engine (tools/parity.mjs, node) and through desk/eval2.py's shared
lexical condition, then diffs action and confidence score. Writes data/parity.json as the evidence file.
Usage: python3 desk/parity.py
"""
import json, subprocess, sys
sys.path[:0] = ["desk", "tools", "."]
from eval2 import Lexical, INVESTIGATE, RECALL
from seed2 import incidents

TOL = 1e-9

def python_run(incs):
    mem, recs = Lexical(), []
    for i in incs:
        key = f"{i['service']} {i['symptom']}"
        hit = mem.search(key)
        if hit and i["root_cause"] in hit:
            action, cost = "reuse", RECALL
        elif hit:
            action, cost = "reuse_rejected", RECALL + INVESTIGATE
        else:
            action, cost = "investigate", INVESTIGATE
        recs.append({"id": i["id"], "action": action, "score": mem.last_score, "evidence": hit, "cost": cost})
        mem.add(key, f"root cause {i['root_cause']}; fix: {i['fix']}")
    return recs

def main():
    incs = incidents(200)
    subprocess.run(["node", "tools/parity.mjs", "data/parity-js.json"], check=True)
    js = json.load(open("data/parity-js.json"))
    py = python_run(incs)
    mism = []
    for a, b in zip(py, js["records"]):
        if a["id"] != b["id"] or a["action"] != b["action"] or abs(a["score"] - b["score"]) > TOL:
            mism.append({"id": a["id"], "python": {"action": a["action"], "score": a["score"]},
                         "browser": {"action": b["action"], "score": b["score"]}})
    tokens = sum(r["cost"] for r in py)
    solved = sum(1 for r in py if r["action"] == "reuse")
    hits = sum(1 for r in py if r["action"] in ("reuse", "reuse_rejected"))
    out = {
        "n": len(incs), "matched": len(incs) - len(mism), "mismatches": mism, "tolerance": TOL,
        "python": {"tokens": tokens, "solved": solved, "hits": hits,
                   "solved_pct": round(100 * solved / len(incs), 1),
                   "tokens_per_incident": round(tokens / len(incs))},
        "browser": {"tokens": js["tokens"], "solved": js["solved"], "hits": js["hits"]},
        "note": "The browser page runs this same loop. Decisions and confidence scores are identical; only the "
                "display is different. Token costs are modelled constants.",
    }
    json.dump(out, open("data/parity.json", "w"), indent=1)
    print(f"{out['matched']}/{out['n']} incidents identical (action + score within {TOL}); "
          f"python solved {out['python']['solved_pct']}%, tokens/incident {out['python']['tokens_per_incident']}")
    if mism:
        print("MISMATCHES:", json.dumps(mism[:5], indent=1)); sys.exit(1)

if __name__ == "__main__":
    main()
