"""Eval of the deeper Meko context (context_search + knowledge promotion + trace artifacts) on the same incidents,
plus a floor calibration from the recorded scores. Writes data/eval3.json and data/floors3.json."""
import sys, json, argparse; sys.path[:0] = ["desk", "tools", "."]
from seed2 import incidents
from memocontext import MekoContext
from desk2 import ContextDesk
INVESTIGATE, RECALL = 4200, 600


def sweep(records, floor):
    tok = correct = wrong = 0
    for r in records:
        used = r["score"] >= floor and r["evidence"]
        if used and r["truth"] in (r["evidence"] or ""):
            correct += 1; tok += RECALL
        elif used:
            wrong += 1; tok += RECALL + INVESTIGATE
        else:
            tok += INVESTIGATE
    n = len(records); hits = correct + wrong
    return {"floor": round(floor, 2), "solved_pct": round(100 * correct / n, 1),
            "precision": round(correct / hits, 3) if hits else None, "wrong": wrong,
            "tokens_per_incident": round(tok / n), "saved_pct": round(100 * (1 - tok / n / INVESTIGATE), 1)}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=40); a = ap.parse_args()
    ctx = MekoContext("deep"); desk = ContextDesk(ctx)
    for i in incidents(a.n):
        desk.handle(i)
    s = desk.summary()
    json.dump(s, open("data/eval3.json", "w"), indent=1)
    floors = [sweep(s["records"], f / 100) for f in range(35, 91, 5)]
    json.dump({"n": s["incidents"], "rows": floors}, open("data/floors3.json", "w"), indent=1)
    print({k: v for k, v in s.items() if k != "records"})
    for r in floors:
        print(f"floor={r['floor']:.2f} solved={r['solved_pct']:5}% prec={r['precision']} wrong={r['wrong']:3} tok/inc={r['tokens_per_incident']:5} saved={r['saved_pct']}%")


if __name__ == "__main__":
    main()
