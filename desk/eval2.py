"""Reproducible evaluation. Conditions: no memory, isolated lexical memory per team, shared lexical memory, shared Meko memory.
Metrics per condition: tokens, solved-from-memory, reuse precision (a reviewer check against ground truth, simulated), wrong reuse,
cumulative token curve. Token costs are modelled constants; retrieval hits for the Meko condition are real Meko searches.
Usage: python3 desk/eval2.py [--n 200] [--meko 100]   (--meko N runs the real Meko condition on the first N incidents)"""
import sys, json, math, re, argparse; sys.path[:0] = ["desk", "tools", "."]
from collections import Counter
from seed2 import incidents
INVESTIGATE, RECALL = 4200, 600
TOK = lambda s: re.findall(r"[a-z0-9]+", s.lower())

class Lexical:
    """TF-IDF cosine over 'service symptom'. Deterministic, offline."""
    def __init__(self, thr=0.34): self.items, self.thr, self.last_score = [], thr, 0.0
    def add(self, key, text): self.items.append((key, text))
    def search(self, q):
        if not self.items: return None
        n = len(self.items); df = Counter(w for k, _ in self.items for w in set(TOK(k)))
        idf = lambda w: math.log((n + 1) / (df.get(w, 0) + 0.5)) + 1
        def vec(s): c = Counter(TOK(s)); return {w: v * idf(w) for w, v in c.items()}
        qv = vec(q); qn = math.sqrt(sum(v * v for v in qv.values())) or 1
        best, bs = None, 0
        for k, t in self.items:
            kv = vec(k); kn = math.sqrt(sum(v * v for v in kv.values())) or 1
            s = sum(qv[w] * kv.get(w, 0) for w in qv) / (qn * kn)
            if s > bs: best, bs = t, s
        self.last_score = bs
        return best if bs >= self.thr else None

MEKO_LOG = []

class Consolidated(Lexical):
    """Same retrieval, but memory is consolidated: a repeated key merges into one entry that counts its confirmations.
    Stops the store filling with near-duplicates and gives the reviewer a 'seen N times' signal."""
    def __init__(self, thr=0.34, bonus=0.02):
        super().__init__(thr); self.bonus, self.counts = bonus, {}
    def add(self, key, text):
        if key in self.counts:
            self.counts[key] += 1; return
        self.counts[key] = 1; self.items.append((key, text))
    def search(self, q):
        if not self.items: return None
        n = len(self.items); df = Counter(w for k, _ in self.items for w in set(TOK(k)))
        idf = lambda w: math.log((n + 1) / (df.get(w, 0) + 0.5)) + 1
        def vec(s): c = Counter(TOK(s)); return {w: v * idf(w) for w, v in c.items()}
        qv = vec(q); qn = math.sqrt(sum(v * v for v in qv.values())) or 1
        best, bs = None, 0
        for k, t in self.items:
            kv = vec(k); kn = math.sqrt(sum(v * v for v in kv.values())) or 1
            s = sum(qv[w] * kv.get(w, 0) for w in qv) / (qn * kn) + self.bonus * min(self.counts.get(k, 1), 10)
            if s > bs: best, bs = t, s
        return best if bs >= self.thr else None

class MekoMem:
    def __init__(self, tag):
        from mekoclient import Meko
        self.m = Meko(); self.cid = self.m.call("conversation_create", agent_id="eval", title=f"memory-desk eval {tag}")["id"]
        self.log = []; MEKO_LOG.append(self)
    def add(self, key, text): self.m.call("memory_add", text=f"{key}: {text}", conversation_id=self.cid, agent_id="eval")
    def search(self, q):
        r = self.m.call("memory_search", query=q, conversation_id=self.cid, agent_id="eval")
        res = (r or {}).get("results", []) if isinstance(r, dict) else []
        top = res[0] if res else {}
        self.log.append({"q": q, "text": top.get("memory"), "score": top.get("score", 0)})
        return top["memory"] if res and res[0].get("score", 0) > 0.45 else None

def run(name, incs, mem_for):
    tokens, hits, correct, wrong, curve, recs = 0, 0, 0, 0, [], []
    store, memlog = {}, []
    for i in incs:
        mem = mem_for(i["agent"]); key = f"{i['service']} {i['symptom']}"
        hit = mem.search(key); rec = {"id": i["id"], "agent": i["agent"], "service": i["service"], "symptom": i["symptom"], "truth": i["root_cause"]}
        if hit and i["root_cause"] in hit:
            hits += 1; correct += 1; tokens += RECALL; rec.update(action="reuse", evidence=hit, tokens=RECALL)
            for m in memlog:
                if m["text"] == hit: m["reused_by"].append(i["id"])
        elif hit:
            hits += 1; wrong += 1; tokens += RECALL + INVESTIGATE; rec.update(action="reuse_rejected", evidence=hit, tokens=RECALL + INVESTIGATE)
        else:
            tokens += INVESTIGATE; rec.update(action="investigate", tokens=INVESTIGATE)
        if name != "no memory":
            text = f"root cause {i['root_cause']}; fix: {i['fix']}"
            mem.add(key, text)
            memlog.append({"key": key, "cause": i["root_cause"], "text": text, "agent": i["agent"], "reused_by": []})
        curve.append(tokens); recs.append(rec)
    n = len(incs)
    return {"condition": name, "incidents": n, "tokens": tokens, "solved_from_memory": correct, "wrong_reuse": wrong,
            "precision": round(correct / hits, 3) if hits else None, "solved_pct": round(100 * correct / n, 1),
            "tokens_per_incident": round(tokens / n), "curve": curve, "records": recs, "memory": memlog}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=200); ap.add_argument("--meko", type=int, default=0)
    a = ap.parse_args(); incs = incidents(a.n); out = []
    out.append(run("no memory", incs, lambda ag: Lexical()))
    teams = {}
    out.append(run("isolated memory per team (lexical)", incs, lambda ag: teams.setdefault(ag, Lexical())))
    shared = Lexical(); out.append(run("shared memory (lexical)", incs, lambda ag: shared))
    cons = Consolidated(); out.append(run("shared memory, consolidated (lexical)", incs, lambda ag: cons))
    if a.meko:
        sub = incs[:a.meko]; m = MekoMem("eval"); out.append(run(f"shared Meko memory (real, first {a.meko})", sub, lambda ag: m))
    if a.meko and MEKO_LOG:
        json.dump({"incidents": [i["id"] for i in incs[:a.meko]], "pairs": MEKO_LOG[0].log}, open("data/meko_pairs.json", "w"), indent=1)
    base = out[0]["tokens"] / out[0]["incidents"]
    for r in out: r["saved_pct_vs_none"] = round(100 * (1 - r["tokens_per_incident"] / base), 1)
    json.dump({"n": a.n, "model": {"investigate": INVESTIGATE, "recall": RECALL, "note": "token costs are modelled constants; reviewer check vs ground truth is simulated"}, "runs": out}, open("data/eval2.json", "w"))
    for r in out: print(f"{r['condition']:46} n={r['incidents']:4} solved={r['solved_pct']:5}% prec={r['precision']} wrong={r['wrong_reuse']:3} tok/inc={r['tokens_per_incident']:5} saved={r['saved_pct_vs_none']}%")
if __name__ == "__main__": main()
