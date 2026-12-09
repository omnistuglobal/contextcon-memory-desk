"""Synthetic incident generator: 10 root-cause patterns, 40 incidents (patterns repeat, wording varies)."""
import json, random
PATTERNS = [
 ("expired TLS cert", "payments-gw", "rotate cert via cert-manager, restart gateway pods", ["checkout 500s", "handshake failures", "ssl errors on payments"]),
 ("connection pool exhausted", "orders-db", "raise pool max to 80 and add idle timeout", ["orders timing out", "too many clients", "db wait spikes"]),
 ("bad feature flag rollout", "search-api", "roll back flag search_v2 to 0 percent", ["search returns empty", "relevance dropped", "search 404s"]),
 ("disk full on log volume", "ingest-worker", "expand volume and enable log rotation", ["ingest stalled", "write failures", "worker crashloop"]),
 ("DNS TTL misconfig", "edge-proxy", "set TTL to 60s and flush resolvers", ["intermittent 502", "stale upstream", "region failover slow"]),
 ("memory leak in cache layer", "session-svc", "pin client lib 2.4.1 and restart rolling", ["OOMKilled pods", "latency creep", "session loss"]),
 ("queue consumer lag", "email-svc", "scale consumers to 6 and fix poison message", ["emails delayed", "queue depth rising", "backlog alerts"]),
 ("expired API token", "billing-sync", "rotate token in vault and redeploy", ["401 from vendor", "invoices not syncing", "sync job failing"]),
 ("bad schema migration", "users-db", "revert migration 0042 and re-run with lock timeout", ["login errors", "column missing", "deploy blocked"]),
 ("CDN cache poisoning", "static-assets", "purge cache and add vary header", ["broken css", "wrong images", "stale js bundle"]),
]
def incidents(n=40, seed=7):
    r = random.Random(seed); out = []
    for i in range(n):
        p = PATTERNS[i % 10] if i < 20 else r.choice(PATTERNS)
        cause, svc, fix, symptoms = p
        out.append({"id": f"INC-{i+1:03d}", "service": svc, "symptom": r.choice(symptoms),
                    "root_cause": cause, "fix": fix})
    r.shuffle(out)
    return out
if __name__ == "__main__":
    json.dump(incidents(), open("data/incidents.json", "w"), indent=1)
