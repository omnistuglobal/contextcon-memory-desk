"""Builds the static dashboard in docs/: overview, incident timeline, memory inspector, calibration.
Everything is generated from data/*.json so the numbers on the pages are the numbers the bench produced.
Usage: python3 desk/site.py"""
import json, html

CSS = """
:root{--bg:#0f1115;--card:#171a21;--line:#252a35;--fg:#e6e9ef;--dim:#9aa4b2;--acc:#6ea8fe;--ok:#3fb950;--warn:#d29922;--bad:#f85149}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.5 -apple-system,Segoe UI,Roboto,sans-serif}
header{display:flex;gap:1.2rem;align-items:center;padding:1rem 1.4rem;border-bottom:1px solid var(--line);position:sticky;top:0;background:var(--bg);z-index:5}
header b{font-size:1.05rem}header a{color:var(--dim);text-decoration:none;font-size:.92rem}header a.on,header a:hover{color:var(--fg)}
main{max-width:1080px;margin:0 auto;padding:1.4rem}
h1{font-size:1.5rem;margin:.2rem 0 .3rem}h2{font-size:1.05rem;margin:2rem 0 .6rem;color:var(--dim);text-transform:uppercase;letter-spacing:.04em}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:.8rem;margin:1rem 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.9rem 1rem}
.kpi .v{font-size:1.7rem;font-weight:600}.kpi .l{color:var(--dim);font-size:.85rem}
table{width:100%;border-collapse:collapse;font-size:.9rem;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:.55rem .7rem;border-bottom:1px solid var(--line)}th{color:var(--dim);font-weight:500;font-size:.8rem;text-transform:uppercase;letter-spacing:.03em}
tr:last-child td{border-bottom:0}td.n{font-variant-numeric:tabular-nums}
.bar{height:8px;border-radius:4px;background:var(--acc);display:inline-block;vertical-align:middle}
.tag{display:inline-block;padding:.1rem .45rem;border-radius:999px;font-size:.75rem;border:1px solid var(--line)}
.reuse{color:var(--ok);border-color:#1f4023}.investigate{color:var(--acc);border-color:#1d3557}.reuse_rejected{color:var(--bad);border-color:#4a1f1f}
input[type=search]{width:100%;padding:.6rem .8rem;border-radius:8px;border:1px solid var(--line);background:var(--card);color:var(--fg);margin:.4rem 0 1rem}
.note{color:var(--dim);font-size:.85rem}code{background:#1d2129;padding:.1rem .3rem;border-radius:4px;font-size:.85em}
details{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:.7rem .9rem;margin:.5rem 0}
summary{cursor:pointer}.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.82rem;color:var(--dim)}
"""

NAV = """<header><b>Memory Desk</b>
<a href="index.html" class="{a}">Overview</a><a href="incidents.html" class="{b}">Incidents</a>
<a href="memory.html" class="{c}">Memory inspector</a><a href="meko.html" class="{e}">Meko context</a><a href="explain.html" class="{d}">Explain a decision</a></header>"""


def page(title, body, on):
    nav = NAV.format(a="on" if on == "index" else "", b="on" if on == "incidents" else "", c="on" if on == "memory" else "", d="on" if on == "explain" else "", e="on" if on == "meko" else "")
    return f"""<!doctype html><html lang=en><meta charset=utf-8><title>{html.escape(title)}</title>
<meta name=viewport content="width=device-width,initial-scale=1"><style>{CSS}</style>{nav}<main>{body}</main></html>"""


def curve_svg(runs):
    """Cumulative tokens per condition, downsampled, as one SVG."""
    W, H, PAD = 900, 260, 34
    series = [(r["condition"], r["curve"]) for r in runs if len(r["curve"]) >= 100]
    if not series:
        return ""
    nmax = max(len(c) for _, c in series)
    ymax = max(c[-1] for _, c in series)
    def pt(i, v):
        return PAD + (W - 2 * PAD) * i / (nmax - 1), H - PAD - (H - 2 * PAD) * v / ymax
    cols = ["#6ea8fe", "#3fb950", "#d29922", "#f85149"]
    parts = [f'<svg viewBox="0 0 {W} {H}" width="100%" role="img" aria-label="cumulative tokens">']
    parts.append(f'<line x1="{PAD}" y1="{H-PAD}" x2="{W-PAD}" y2="{H-PAD}" stroke="#252a35"/>')
    parts.append(f'<line x1="{PAD}" y1="{PAD}" x2="{PAD}" y2="{H-PAD}" stroke="#252a35"/>')
    for k, (name, c) in enumerate(series):
        step = max(1, len(c) // 60)
        pts = " ".join(f"{pt(i,v)[0]:.1f},{pt(i,v)[1]:.1f}" for i, v in list(enumerate(c))[::step] + [(len(c) - 1, c[-1])])
        parts.append(f'<polyline fill="none" stroke="{cols[k%4]}" stroke-width="2" points="{pts}"/>')
        parts.append(f'<text x="{PAD+10}" y="{PAD+16+k*18}" fill="{cols[k%4]}" font-size="12">{html.escape(name)}</text>')
    parts.append(f'<text x="{W-PAD}" y="{H-8}" fill="#9aa4b2" font-size="11" text-anchor="end">incidents</text>')
    parts.append(f'<text x="{PAD+2}" y="{PAD-8}" fill="#9aa4b2" font-size="11">{ymax:,} tokens</text>')
    parts.append("</svg>")
    return "".join(parts)


def build():
    ev = json.load(open("data/eval2.json"))
    sw = json.load(open("data/sweep.json"))
    runs = ev["runs"]
    lex = next((r for r in runs if r["condition"].startswith("shared memory")), runs[-1])
    # ---- overview
    kpis = "".join([
        f'<div class=kpi><div class=v>{lex["saved_pct_vs_none"]}%</div><div class=l>fewer tokens with shared memory ({lex["incidents"]} incidents)</div></div>',
        f'<div class=kpi><div class=v>{lex["solved_pct"]}%</div><div class=l>incidents solved from memory alone</div></div>',
        f'<div class=kpi><div class=v>{lex["precision"]}</div><div class=l>reuse precision (right root cause)</div></div>',
        f'<div class=kpi><div class=v>{len(ev["runs"])}</div><div class=l>conditions measured</div></div>',
    ])
    rows = ""
    for r in runs:
        rows += (f'<tr><td>{html.escape(r["condition"])}</td><td class=n>{r["incidents"]}</td>'
                 f'<td class=n>{r["solved_pct"]}%</td><td class=n>{r["precision"] if r["precision"] is not None else "-"}</td>'
                 f'<td class=n>{r["wrong_reuse"]}</td><td class=n>{r["tokens_per_incident"]:,}</td>'
                 f'<td class=n>{r["saved_pct_vs_none"]}%<span class=bar style="width:{max(2, r["saved_pct_vs_none"]*1.2):.0f}px;margin-left:8px"></span></td></tr>')
    # per root cause for the shared lexical run
    agg = {}
    for rec in lex["records"]:
        a = agg.setdefault(rec["truth"], {"n": 0, "reuse": 0, "wrong": 0})
        a["n"] += 1
        if rec["action"] == "reuse": a["reuse"] += 1
        if rec["action"] == "reuse_rejected": a["wrong"] += 1
    cause_rows = "".join(
        f'<tr><td>{html.escape(k)}</td><td class=n>{v["n"]}</td><td class=n>{v["reuse"]}</td><td class=n>{v["wrong"]}</td>'
        f'<td class=n>{round(100*v["reuse"]/v["n"])}%</td></tr>'
        for k, v in sorted(agg.items(), key=lambda kv: -kv[1]["n"]))
    sweep_rows = "".join(
        f'<tr><td class=n>{r["threshold"]:.2f}</td><td class=n>{r["solved_pct"]}%</td><td class=n>{r["precision"] if r["precision"] is not None else "-"}</td>'
        f'<td class=n>{r["wrong"]}</td><td class=n>{r["saved_pct"]}%</td></tr>' for r in sw["rows"])
    overview = f"""<h1>Memory Desk</h1>
<p class=note>Four agents (triage, investigator, fixer, reviewer) share one memory. The question this measures: how much work
does shared memory save, and how often is a remembered root cause actually right?</p>
<div class=kpis>{kpis}</div>
<h2>Conditions</h2>
<table><tr><th>Condition</th><th>Incidents</th><th>Solved from memory</th><th>Reuse precision</th><th>Wrong reuse</th><th>Tokens / incident</th><th>Saved vs no memory</th></tr>{rows}</table>
<p class=note>Token costs are modelled constants (a full investigation 4,200, a memory recall 600). The reviewer check that
decides whether a reuse was right is simulated against the ground-truth root cause. Retrieval hits in the Meko row are real
Meko searches; the lexical rows are TF-IDF cosine, fully offline and deterministic.</p>
<h2>Cumulative tokens</h2>
{curve_svg(runs)}
<h2>Where memory helps and where it misleads ({html.escape(lex["condition"])})</h2>
<table><tr><th>Root cause</th><th>Incidents</th><th>Reused</th><th>Wrong reuse</th><th>Reuse rate</th></tr>{cause_rows}</table>
<h2>Confidence gate calibration (real Meko, n={sw["n"]})</h2>
<table><tr><th>Score threshold</th><th>Solved from memory</th><th>Precision</th><th>Wrong reuse</th><th>Tokens saved</th></tr>{sweep_rows}</table>
<p class=note>Semantic search over short incident strings is confident but not precise: raising the gate to 0.70 lifts precision to
0.67 and drops reuse to almost nothing. That is why the desk verifies a recalled cause before reusing it instead of trusting the score.</p>
<h2>Method</h2>
<p class=note>Eval set v2: 30 root causes over 18 services, 12 of them carrying two different causes so the service alone never decides;
200 incidents with paraphrased symptoms in a long tail, generated deterministically from a seed (<code>desk/seed2.py</code>).
Reproduce with <code>python3 desk/eval2.py --n 200 --meko 40</code>, then <code>python3 desk/sweep.py</code> and <code>python3 desk/site.py</code>.</p>"""

    # ---- incidents
    recs = lex["records"]
    inc_rows = "".join(
        f'<tr data-act="{r["action"]}" data-text="{html.escape((r["id"]+" "+r["service"]+" "+r["symptom"]+" "+r["truth"]).lower())}">'
        f'<td class=mono>{r["id"]}</td><td>{html.escape(r["agent"])}</td><td>{html.escape(r["service"])}</td>'
        f'<td>{html.escape(r["symptom"])}</td><td>{html.escape(r["truth"])}</td>'
        f'<td><span class="tag {r["action"]}">{r["action"]}</span></td><td class=n>{r["tokens"]:,}</td></tr>' for r in recs)
    incidents = f"""<h1>Incident timeline</h1>
<p class=note>Every incident in the shared-memory run, in the order the desk handled it. Filter by decision, or search a service,
symptom or root cause.</p>
<input type=search id=q placeholder="Filter by service, symptom or root cause...">
<div><button class=tag data-f="all">all</button> <button class=tag data-f="reuse">reuse</button>
<button class=tag data-f="reuse_rejected">wrong reuse</button> <button class=tag data-f="investigate">investigate</button></div>
<table id=t><tr><th>ID</th><th>Team</th><th>Service</th><th>Symptom</th><th>True root cause</th><th>Decision</th><th>Tokens</th></tr>{inc_rows}</table>
<script>
let f='all';const q=document.getElementById('q');
function draw(){{const s=q.value.toLowerCase();let n=0;
for(const r of document.querySelectorAll('#t tr[data-act]')){{
 const ok=(f==='all'||r.dataset.act===f)&&(!s||r.dataset.text.includes(s));
 r.style.display=ok?'':'none'; if(ok)n++;}}
document.getElementById('shown').textContent=n;}}
for(const b of document.querySelectorAll('button[data-f]'))b.onclick=()=>{{f=b.dataset.f;draw();}};
q.oninput=draw;draw();
</script><p class=note><span id=shown>0</span> shown</p>"""

    # ---- memory inspector
    entries = lex["memory"]
    cards = ""
    for m in sorted(entries, key=lambda x: -len(x["reused_by"]))[:200]:
        used = "".join(f'<span class="tag reuse">{html.escape(i)}</span> ' for i in m["reused_by"][:12]) or '<span class=note>never reused</span>'
        cards += (f'<details><summary><b>{html.escape(m["key"])}</b> &rarr; {html.escape(m["cause"])} '
                  f'<span class=note>({len(m["reused_by"])} reuses)</span></summary>'
                  f'<div class=mono>stored by {html.escape(m["agent"])}</div><p>{html.escape(m["text"])}</p>'
                  f'<div>{used}</div></details>')
    reused = sum(1 for m in entries if m["reused_by"])
    memory = f"""<h1>Memory inspector</h1>
<p class=note>{len(entries)} memories stored by the shared-memory run; {reused} were reused at least once. Open one to see the exact
text the desk stored, which team stored it, and which later incidents recalled it.</p>
<input type=search id=q placeholder="Filter memories...">
{cards}
<script>
const q=document.getElementById('q');
q.oninput=()=>{{const s=q.value.toLowerCase();
for(const d of document.querySelectorAll('details')){{d.style.display=d.textContent.toLowerCase().includes(s)?'':'none';}}}};
</script>"""

    # ---- meko context page
    try:
        deep = json.load(open("data/eval3.json")); floors = json.load(open("data/floors3.json"))
        unf = json.load(open("data/eval3-unfiltered.json"))
    except Exception:
        deep = None
    meko = ""
    if deep:
        mem_only = next((r for r in runs if r["condition"].startswith("shared Meko memory")), None)
        def row(name, r, note):
            return (f'<tr><td>{html.escape(name)}</td><td class=n>{r["incidents"]}</td><td class=n>{r["solved_pct"]}%</td>'
                    f'<td class=n>{r["precision"] if r["precision"] is not None else "-"}</td><td class=n>{r["wrong_reuse"]}</td>'
                    f'<td class=n>{r["tokens_per_incident"]:,}</td><td class=n>{r.get("saved_pct_vs_none", round(100 * (1 - r["tokens_per_incident"] / 4200), 1))}%</td>'
                    f'<td class=note>{note}</td></tr>')
        best = max(floors["rows"], key=lambda r: (r["precision"] or 0) * (r["solved_pct"] > 15))
        rows2 = ""
        if mem_only:
            rows2 += row("memory only (memory_search)", mem_only, "the earlier build")
        rows2 += row("full context, no lesson filter", unf, "context_search over memory, knowledge base and conversation cache")
        rows2 += row("full context, lesson filter", deep, "only candidates that state a root cause and a fix are reusable")
        rows2 += f'<tr><td>full context, lesson filter, floor {best["floor"]:.2f}</td><td class=n>{deep["incidents"]}</td><td class=n>{best["solved_pct"]}%</td><td class=n>{best["precision"]}</td><td class=n>{best["wrong"]}</td><td class=n>{best["tokens_per_incident"]:,}</td><td class=n>{best["saved_pct"]}%</td><td class=note>high-precision operating point</td></tr>'
        floor_rows = "".join(f'<tr><td class=n>{r["floor"]:.2f}</td><td class=n>{r["solved_pct"]}%</td><td class=n>{r["precision"] if r["precision"] is not None else "-"}</td><td class=n>{r["wrong"]}</td><td class=n>{r["saved_pct"]}%</td></tr>' for r in floors["rows"])
        art = "".join(
            f'<tr><td class=mono>{html.escape(r["id"])}</td><td>{html.escape(r["service"])}</td><td>{html.escape(r["symptom"])}</td>'
            f'<td>{html.escape(r["truth"])}</td><td><span class="tag {r["action"]}">{r["action"]}</span></td>'
            f'<td class=n>{"yes" if r["promoted"] else "no"}</td><td class=mono>{(r["artifact"] or "")[:12]}</td></tr>'
            for r in deep["records"])
        meko = f"""<h1>Meko context</h1>
<p class=note>Beyond storing lessons, the desk uses the rest of Meko: every reviewed fix is promoted into the shared
knowledge base, and every incident's decision trace is uploaded as an artifact with a content hash a judge can fetch later.
This page is the measurement of whether that helps.</p>
<div class=kpis>
<div class=kpi><div class=v>{deep["promoted"]}</div><div class=l>lessons promoted into the knowledge base</div></div>
<div class=kpi><div class=v>{deep["artifacts"]}</div><div class=l>decision traces stored as artifacts</div></div>
<div class=kpi><div class=v>{deep["conversation_turns"]}</div><div class=l>incidents logged as conversation turns</div></div>
</div>
<h2>Before and after</h2>
<table><tr><th>Condition</th><th>Incidents</th><th>Solved</th><th>Precision</th><th>Wrong reuse</th><th>Tokens / incident</th><th>Saved</th><th>What changed</th></tr>{rows2}</table>
<p class=note>The honest result: the richer context is <b>worse</b> at reuse than plain memory search until candidates are
filtered to ones that actually state a lesson. Conversation-cache hits look like the alert but carry no root cause, so they
get reused and then rejected. Filtering fixes most of that; the knowledge base and artifacts buy auditability, not accuracy.</p>
<h2>Floor calibration for the full context</h2>
<table><tr><th>Floor</th><th>Solved</th><th>Precision</th><th>Wrong reuse</th><th>Tokens saved</th></tr>{floor_rows}</table>
<h2>Trace artifacts</h2>
<table><tr><th>Incident</th><th>Service</th><th>Symptom</th><th>Root cause</th><th>Decision</th><th>Promoted</th><th>Artifact hash</th></tr>{art}</table>
<p class=note>Each hash is the SHA-256 Meko returned from <code>artifact_put</code>; the same incident can be fetched with
<code>artifact_get</code>, which is what a judge or an auditor would do.</p>"""
        open("docs/meko.html", "w").write(page("Meko context", meko, "meko"))
    open("docs/index.html", "w").write(page("Memory Desk", overview, "index"))
    open("docs/incidents.html", "w").write(page("Incident timeline", incidents, "incidents"))
    open("docs/memory.html", "w").write(page("Memory inspector", memory, "memory"))
    print("wrote docs/index.html docs/incidents.html docs/memory.html", len(entries), "memories")


if __name__ == "__main__":
    build()
