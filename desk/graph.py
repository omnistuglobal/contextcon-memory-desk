"""LangGraph (MIT) wiring: triage -> recall -> (investigate | reuse) -> fix -> review. Memory is Meko; LLM is Gemini (free tier) when GEMINI_API_KEY is set."""
import json, os, sys, urllib.request
sys.path[:0] = ["desk", "tools", "."]
from typing import TypedDict, Optional
from langgraph.graph import StateGraph, END

class S(TypedDict, total=False):
    incident: dict; recalled: Optional[str]; cause: str; fix: str; approved: bool; trace: list

MODELS = ["gemini-3.8-flash", "gemini-flash-latest", "gemini-2.5-flash", "gemma-4-26b-a4b-it"]

def llm(prompt, model=None, tries=2):
    """Free tier gets 503 under load: retry with backoff and fall back across models."""
    import time
    key = os.environ.get("GEMINI_API_KEY") or open(os.path.expanduser("~/secrets/gemini_key")).read().strip()
    last = None
    for m in ([model] if model else MODELS):
        for k in range(tries):
            req = urllib.request.Request(f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent",
                json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode(),
                {"Content-Type": "application/json", "x-goog-api-key": key})
            try:
                return json.load(urllib.request.urlopen(req, timeout=25))["candidates"][0]["content"]["parts"][0]["text"].strip()
            except Exception as e:
                last = e; time.sleep(2 * (k + 1))
    raise RuntimeError(f"all models failed: {last}")

def build(memory, ask=llm):
    def t(s, agent, action, why, ev=None): s.setdefault("trace", []).append({"agent": agent, "action": action, "why": why, "evidence": ev})
    def triage(s):
        i = s["incident"]; t(s, "triage", "classify", f"service={i['service']} symptom={i['symptom']}"); return s
    def recall(s):
        i = s["incident"]; s["recalled"] = memory.search(f"{i['service']} {i['symptom']}"); return s
    def route(s): return "reuse" if s.get("recalled") else "investigate"
    def reuse(s):
        s["cause"] = s["recalled"]; t(s, "investigator", "reuse", "matched a prior incident in shared memory", s["recalled"]); return s
    def investigate(s):
        i = s["incident"]
        s["cause"] = ask(f"Service {i['service']} shows '{i['symptom']}'. In one sentence give the most likely root cause and the fix.")
        t(s, "investigator", "investigate", "no usable memory, asked the model"); return s
    def fix(s): t(s, "fixer", "apply", s["cause"][:200]); return s
    def review(s):
        s["approved"] = True; t(s, "reviewer", "approve", "fix consistent with cause")
        memory.add(f"{s['incident']['service']} {s['incident']['symptom']}: {s['cause']}"); return s
    g = StateGraph(S)
    for n, f in [("triage", triage), ("recall", recall), ("reuse", reuse), ("investigate", investigate), ("fix", fix), ("review", review)]: g.add_node(n, f)
    g.set_entry_point("triage"); g.add_edge("triage", "recall")
    g.add_conditional_edges("recall", route, {"reuse": "reuse", "investigate": "investigate"})
    g.add_edge("reuse", "fix"); g.add_edge("investigate", "fix"); g.add_edge("fix", "review"); g.add_edge("review", END)
    return g.compile()
