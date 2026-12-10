"""Meko as the desk's whole context, not just a memory list.

Four Meko surfaces are used for real work:
  context_search      one retrieval across memory, the knowledge base and the conversation cache
  memory_add          the lesson an agent learned
  memory_promote      a reviewed lesson becomes shared knowledge, not one agent's note
  artifact_put        the decision trace of every incident, as a file a judge can open later
  conversation_add_message / track_token_usage
                      the incident itself and what it cost, so the run is readable afterwards

Everything here is a real Meko call; only the token counts are modelled constants, and they are labelled as such.
"""
import base64, json, sys
sys.path[:0] = ["tools"]
from mekoclient import Meko


class MekoContext:
    def __init__(self, tag="desk", agent="desk"):
        self.m, self.agent = Meko(), agent
        self.cid = self.m.call("conversation_create", agent_id=agent, title=f"memory-desk {tag}")["id"]
        self.ids = {}          # memory text -> memory id, needed for promotion
        self.promoted = []     # texts promoted into the knowledge base
        self.artifacts = []    # {incident, hash, filename}
        self.turns = 0

    # --- retrieval -------------------------------------------------------
    def search(self, q, floor=0.45, require_lesson=True):
        """Best match across memory and knowledge base.

        require_lesson drops any candidate that does not actually state a root cause and a fix. Without it the
        conversation cache wins on wording alone: a logged alert looks very like the alert being triaged but carries
        no lesson, so it gets reused and then rejected. That is the single biggest source of wrong reuse we measured.
        """
        self.last_score = 0.0
        r = self.m.call("context_search", query=q, conversation_id=self.cid, agent_id=self.agent) or {}
        res = r.get("results") or {}
        best, best_score = None, 0.0
        for source in ("memory", "knowledge_base"):
            for hit in (res.get(source) or []):
                text = hit.get("memory") or hit.get("text") or hit.get("content")
                score = hit.get("score") or 0.0
                if not text:
                    continue
                if require_lesson and "root cause" not in text.lower():
                    continue
                if score > best_score:
                    best, best_score = text, score
        self.last_score = best_score
        return best if best_score >= floor else None

    # --- writing ---------------------------------------------------------
    def add(self, key, text):
        r = self.m.call("memory_add", text=f"{key}: {text}", conversation_id=self.cid, agent_id=self.agent) or {}
        rows = r.get("results") or []
        if rows and rows[0].get("id"):
            self.ids[f"{key}: {text}"] = rows[0]["id"]

    def promote(self, text):
        """A reviewed lesson becomes shared knowledge. Needs the memory id from add()."""
        mid = self.ids.get(text)
        if not mid:
            return False
        r = self.m.call("memory_promote", conversation_id=self.cid, memory_ids=[mid], agent_id=self.agent) or {}
        ok = bool(r.get("inserted_ids") or r.get("updated_ids"))
        if ok:
            self.promoted.append(text)
        return ok

    def put_trace(self, incident_id, trace):
        body = json.dumps(trace, indent=1).encode()
        r = self.m.call("artifact_put", filename=f"{incident_id}-trace.json", content_type="application/json",
                        content_base64=base64.b64encode(body).decode(), conversation_id=self.cid, agent_id=self.agent) or {}
        if r.get("content_hash"):
            self.artifacts.append({"incident": incident_id, "hash": r["content_hash"], "filename": f"{incident_id}-trace.json"})
            return r["content_hash"]
        return None

    def log_incident(self, alert, decision, why, tokens, meta=None):
        self.m.call("conversation_add_message", conversation_id=self.cid, agent_id=self.agent,
                    input=alert, output=decision, reasoning=why,
                    metadata=json.dumps(meta) if meta else None)
        self.m.call("track_token_usage", conversation_id=self.cid, name="LLM Response",
                    input_tokens=int(tokens), output_tokens=0)
        self.turns += 1

    def get_artifact(self, content_hash):
        return self.m.call("artifact_get", content_hash=content_hash, conversation_id=self.cid, agent_id=self.agent)
