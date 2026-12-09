"""Minimal Meko MCP client (streamable HTTP). Key is read from MEKO_API_KEY or ~/secrets/meko_key."""
import json, os, urllib.request

URL = os.environ.get("MEKO_URL", "https://mcp.mekodata.ai/mcp")

def _key():
    k = os.environ.get("MEKO_API_KEY")
    return k or open(os.path.expanduser("~/secrets/meko_key")).read().strip()

class Meko:
    def __init__(self):
        self.sid, self.n = None, 0
        self._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "memory-desk", "version": "0.1"}})

    def _rpc(self, method, params=None):
        self.n += 1
        body = json.dumps({"jsonrpc": "2.0", "id": self.n, "method": method, "params": params or {}}).encode()
        h = {"Authorization": "Bearer " + _key(), "Content-Type": "application/json", "Accept": "application/json, text/event-stream"}
        if self.sid: h["Mcp-Session-Id"] = self.sid
        with urllib.request.urlopen(urllib.request.Request(URL, body, h), timeout=60) as r:
            self.sid = r.headers.get("Mcp-Session-Id") or self.sid
            txt = r.read().decode()
        for line in txt.splitlines():
            if line.startswith("data:"):
                return json.loads(line[5:]).get("result")
        return None

    def tools(self):
        return self._rpc("tools/list")["tools"]

    def call(self, _tool, **args):
        res = self._rpc("tools/call", {"name": _tool, "arguments": args})
        out = res["content"][0]["text"] if res.get("content") else ""
        try: return json.loads(out)
        except Exception: return out
