"""Threshold calibration for the real Meko condition: replay recorded (query, top memory, score) pairs offline
at different confidence gates, so the gate is chosen from data instead of guessed. Writes data/sweep.json."""
import sys, json; sys.path[:0] = ["desk"]
from seed2 import incidents
INVESTIGATE, RECALL = 4200, 600
def replay(pairs, incs, thr):
    tok = correct = wrong = 0
    for p, i in zip(pairs, incs):
        if p["score"] >= thr and p["text"] and i["root_cause"] in p["text"]:
            correct += 1; tok += RECALL
        elif p["score"] >= thr and p["text"]:
            wrong += 1; tok += RECALL + INVESTIGATE
        else:
            tok += INVESTIGATE
    n = len(incs); hits = correct + wrong
    return {"threshold": round(thr, 2), "solved_pct": round(100 * correct / n, 1),
            "precision": round(correct / hits, 3) if hits else None, "wrong": wrong,
            "tokens_per_incident": round(tok / n), "saved_pct": round(100 * (1 - tok / n / INVESTIGATE), 1)}
STOP = {"on","from","only","with","not","and","the","to","for","of","in","a","after","by","per","no","at","is","up"}
def toks(t): return {w for w in __import__("re").findall(r"[a-z0-9]+", t.lower()) if w not in STOP}
def replay_verified(pairs, incs, thr, min_overlap=1):
    """Reuse only when the top memory clears the score gate AND shares a distinctive symptom token with the alert.
    That second condition is the reviewer check the desk already runs, made explicit and cheap."""
    tok = correct = wrong = 0
    for p, i in zip(pairs, incs):
        svc = set(i["service"].replace("-", " ").split())
        q = toks(p["q"]) - svc
        ok = p["score"] >= thr and p["text"] and len(q & toks(p["text"])) >= min_overlap
        if not ok: tok += INVESTIGATE; continue
        if i["root_cause"] in p["text"]: correct += 1; tok += RECALL
        else: wrong += 1; tok += RECALL + INVESTIGATE
    n = len(incs); hits = correct + wrong
    return {"threshold": round(thr, 2), "gate": "score+overlap", "solved_pct": round(100 * correct / n, 1),
            "precision": round(correct / hits, 3) if hits else None, "wrong": wrong,
            "tokens_per_incident": round(tok / n), "saved_pct": round(100 * (1 - tok / n / INVESTIGATE), 1)}
def main():
    d = json.load(open("data/meko_pairs.json")); incs = incidents(200)[:len(d["pairs"])]
    rows = [replay(d["pairs"], incs, t / 100) for t in range(30, 91, 5)]
    ver = [replay_verified(d["pairs"], incs, t / 100) for t in (40, 45, 50, 55)]
    json.dump({"n": len(incs), "rows": rows, "verified": ver}, open("data/sweep.json", "w"), indent=1)
    for r in ver: print(f"VERIFIED thr={r['threshold']:.2f} solved={r['solved_pct']:5}% prec={r['precision']} wrong={r['wrong']:3} tok/inc={r['tokens_per_incident']:5} saved={r['saved_pct']}%")
    for r in rows: print(f"thr={r['threshold']:.2f} solved={r['solved_pct']:5}% prec={r['precision']} wrong={r['wrong']:3} tok/inc={r['tokens_per_incident']:5} saved={r['saved_pct']}%")
if __name__ == "__main__": main()
