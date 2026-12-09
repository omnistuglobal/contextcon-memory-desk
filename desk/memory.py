from mekoclient import Meko
class MekoMemory:
    def __init__(self, tag="bench"):
        self.m = Meko(); c = self.m.call("conversation_create", agent_id="desk", title=f"memory-desk {tag}")
        self.cid = c["id"]
    def search(self, q):
        r = self.m.call("memory_search", query=q, conversation_id=self.cid, agent_id="desk")
        res = (r or {}).get("results", []) if isinstance(r, dict) else []
        return res[0]["memory"] if res and res[0].get("score", 0) > 0.45 else None
    def add(self, text):
        self.m.call("memory_add", text=text, conversation_id=self.cid, agent_id="desk")
class DictMemory:
    """Offline stand-in for tests: keyword overlap."""
    def __init__(self): self.items = []
    def add(self, t): self.items.append(t)
    def search(self, q):
        qs = set(q.lower().split()); best = max(self.items, key=lambda t: len(qs & set(t.lower().replace(":", " ").split())), default=None)
        return best if best and len(qs & set(best.lower().split())) >= 2 else None
