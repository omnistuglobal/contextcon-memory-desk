"""Eval set v2: 30 root causes on 18 services (12 services carry two different causes, so service alone never decides),
paraphrased symptoms, N incidents drawn with a long-tail mix. Deterministic for a seed."""
import json, random
P = [  # cause, service, fix, symptoms
 ("expired TLS cert", "payments-gw", "rotate cert via cert-manager, restart gateway pods", ["checkout 500s", "handshake failures", "ssl errors on payments", "certificate expired warnings"]),
 ("rate limit misconfig", "payments-gw", "raise per-client limit to 200 rps and add burst bucket", ["429 on checkout", "partners throttled", "burst traffic rejected"]),
 ("connection pool exhausted", "orders-db", "raise pool max to 80 and add idle timeout", ["orders timing out", "too many clients", "db wait spikes", "connection refused from pool"]),
 ("long running lock", "orders-db", "kill blocker session and add lock_timeout 5s", ["orders hang on update", "lock wait timeouts", "deadlock alerts"]),
 ("bad feature flag rollout", "search-api", "roll back flag search_v2 to 0 percent", ["search returns empty", "relevance dropped", "search 404s"]),
 ("stale search index", "search-api", "rebuild index from snapshot and enable nightly refresh", ["new items missing from search", "old prices in results", "index age alert"]),
 ("disk full on log volume", "ingest-worker", "expand volume and enable log rotation", ["ingest stalled", "write failures", "worker crashloop", "no space left on device"]),
 ("poison message in topic", "ingest-worker", "move message to dead-letter queue and add schema check", ["consumer stuck on one offset", "same record retried forever", "ingest lag only on partition 3"]),
 ("DNS TTL misconfig", "edge-proxy", "set TTL to 60s and flush resolvers", ["intermittent 502", "stale upstream", "region failover slow"]),
 ("upstream keepalive mismatch", "edge-proxy", "set keepalive_timeout below upstream idle timeout", ["random 502 after idle", "connection reset by peer", "502 bursts every minute"]),
 ("memory leak in cache layer", "session-svc", "pin client lib 2.4.1 and restart rolling", ["OOMKilled pods", "latency creep", "session loss"]),
 ("clock skew between nodes", "session-svc", "enable chrony and resync nodes", ["tokens rejected as expired", "sessions invalid on one node", "jwt not yet valid"]),
 ("queue consumer lag", "email-svc", "scale consumers to 6 and fix poison message", ["emails delayed", "queue depth rising", "backlog alerts"]),
 ("smtp relay blocked", "email-svc", "switch to backup relay and request unblock", ["bounces from provider", "smtp 554 errors", "no emails leaving"]),
 ("expired API token", "billing-sync", "rotate token in vault and redeploy", ["401 from vendor", "invoices not syncing", "sync job failing"]),
 ("vendor api schema change", "billing-sync", "update parser to v3 fields and add contract test", ["parse errors on invoices", "missing field amount_due", "sync succeeds but totals zero"]),
 ("bad schema migration", "users-db", "revert migration 0042 and re-run with lock timeout", ["login errors", "column missing", "deploy blocked"]),
 ("replica lag", "users-db", "route reads to primary and fix long transaction on replica", ["profile shows old data", "read after write inconsistent", "replication delay alert"]),
 ("CDN cache poisoning", "static-assets", "purge cache and add vary header", ["broken css", "wrong images", "stale js bundle"]),
 ("origin shield down", "static-assets", "fail over to second shield and open vendor ticket", ["slow asset loads worldwide", "cache miss ratio spike", "origin overloaded"]),
 ("hot partition key", "metrics-store", "salt the partition key and rebalance", ["writes slow for one tenant", "single shard cpu at 100", "uneven shard sizes"]),
 ("retention job deleted live data", "metrics-store", "restore from snapshot and scope retention to cold tier", ["dashboards show gaps", "missing last week of metrics", "retention job alert"]),
 ("autoscaler flapping", "api-gateway", "widen stabilization window to 5m", ["pods scale up and down", "latency saw tooth", "cold start storms"]),
 ("wrong ingress annotation", "api-gateway", "restore proxy-body-size 20m annotation", ["413 on uploads", "large requests rejected", "upload errors only via gateway"]),
 ("gpu driver mismatch", "ml-serving", "pin driver 550 and rebuild node image", ["model fails to load", "cuda init error", "inference pods crashloop"]),
 ("model artifact corrupted", "ml-serving", "re-pull artifact and verify checksum in startup", ["garbage predictions", "nan outputs", "checksum mismatch in logs"]),
 ("sso metadata expired", "auth-svc", "refresh idp metadata and schedule renewal", ["saml login fails", "sso redirect loop", "invalid signature on assertion"]),
 ("password hash cost too high", "auth-svc", "lower bcrypt cost to 11 and move hashing to worker pool", ["login latency spikes", "cpu pegged during peak sign-ins", "timeouts on login only"]),
 ("cron overlap", "report-job", "add lock so runs cannot overlap and stagger schedule", ["duplicate reports", "db load every hour on the hour", "job still running when next starts"]),
 ("timezone bug in schedule", "report-job", "store schedule in UTC and convert on display", ["reports an hour late after DST", "wrong day totals", "scheduled time shifted"]),
]
def incidents(n=200, seed=11):
    r = random.Random(seed); out = []
    # long-tail mix: first causes more frequent, every cause appears at least once
    weights = [1.0 / (1 + i * 0.12) for i in range(len(P))]
    order = list(range(len(P))); r.shuffle(order)
    idx = list(range(len(P))) + r.choices(order, weights=[weights[i] for i in range(len(P))], k=n - len(P))
    r.shuffle(idx)
    for i, k in enumerate(idx):
        cause, svc, fix, syms = P[k]
        out.append({"id": f"INC-{i+1:04d}", "service": svc, "symptom": r.choice(syms), "root_cause": cause, "fix": fix, "agent": f"team-{i % 3}"})
    return out
if __name__ == "__main__":
    json.dump(incidents(), open("data/incidents2.json", "w"), indent=1)
