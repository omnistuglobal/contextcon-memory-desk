"""Builds docs/explain.html: one decision, explained from its own trace, with a picker for the rest.

Every field on the page comes from data/eval3.json (the run with the lesson filter) and
data/eval3-unfiltered.json (the same incidents with no filtering, used only for the baseline cost).
No number is typed by hand.

Usage: python3 desk/trace.py
"""
import json, html

FLOOR = 0.65


def load():
    run = json.load(open("data/eval3.json"))
    base = json.load(open("data/eval3-unfiltered.json"))
    return run, base


def fix_of(evidence):
    if "fix:" in evidence:
        return evidence.split("fix:", 1)[1].strip()
    return ""


def cause_of(evidence):
    if "root cause" in evidence:
        tail = evidence.split("root cause", 1)[1]
        return tail.split(";", 1)[0].strip()
    return evidence


CSS = """
:root{--bg:#0f1115;--card:#171a21;--line:#252a35;--fg:#e6e9ef;--dim:#9aa4b2;--acc:#6ea8fe;--ok:#3fb950;--bad:#f85149;--warn:#d29922}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--fg);font:15px/1.55 -apple-system,Segoe UI,Roboto,sans-serif}
header{padding:1rem 1.4rem;border-bottom:1px solid var(--line)}header b{font-size:1.05rem}
main{max-width:900px;margin:0 auto;padding:1.4rem 1.4rem 4rem}
h1{font-size:1.55rem;margin:.2rem 0 .2rem}p.lede{color:var(--dim);margin:.2rem 0 1.2rem}
.row{display:flex;gap:.6rem;flex-wrap:wrap;align-items:center;margin:.8rem 0}
button{background:var(--card);border:1px solid var(--line);color:var(--fg);border-radius:8px;padding:.45rem .7rem;font:inherit;cursor:pointer}
button.on{border-color:var(--acc);color:var(--acc)}
select{background:var(--card);border:1px solid var(--line);color:var(--fg);border-radius:8px;padding:.45rem .6rem;font:inherit}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:1rem 1.1rem;margin:.8rem 0}
.k{color:var(--dim);font-size:.78rem;text-transform:uppercase;letter-spacing:.04em}
.big{font-size:1.25rem;font-weight:600}
.tag{display:inline-block;padding:.1rem .5rem;border-radius:999px;font-size:.78rem;border:1px solid var(--line)}
.reuse{color:var(--ok);border-color:#1f4023}.rejected{color:var(--warn);border-color:#3d2f14}
ol.steps{margin:.6rem 0 0;padding-left:1.1rem}ol.steps li{margin:.55rem 0}
.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-size:.82rem;color:var(--dim);word-break:break-all}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:.8rem;margin:1rem 0}
.note{color:var(--dim);font-size:.87rem}
"""

JS = """
const DATA = __DATA__;
const ids = Object.keys(DATA.records);
function el(id){return document.getElementById(id);}
function esc(s){return String(s).replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]));}
function show(id){
  const r = DATA.records[id], base = DATA.baseline;
  el('pick').value = id;
  document.querySelectorAll('button.pick').forEach(b=>b.classList.toggle('on', b.dataset.id===id));
  const accepted = r.action === 'reuse';
  el('panel').innerHTML = `
    <div class=card>
      <div class=k>the alert</div>
      <div class=big>${esc(r.service)}: ${esc(r.symptom)}</div>
      <p class=note>incident ${esc(r.id)} on team ${esc(r.agent)}. This is the only input the desk had.</p>
    </div>
    <ol class=steps>
      <li><b>triage</b> read the alert and pulled the service and the symptom, nothing else.</li>
      <li><b>investigator</b> asked shared memory: <span class=mono>context_search("${esc(r.service)} ${esc(r.symptom)}")</span>.
          Top hit scored <b>${r.score.toFixed(3)}</b> against a floor of ${DATA.floor}.</li>
      <li><b>decision</b> <span class="tag ${accepted?'reuse':'rejected'}">${accepted?'reuse the stored cause':'rejected, investigate'}</span>
          ${accepted
            ? `The hit cleared the floor, so the desk reused the stored root cause instead of investigating again.`
            : `The hit did not clear the floor, so the desk ignored it and ran a full investigation. This is the gate doing its job: a plausible-looking match is not evidence.`}</li>
      ${accepted ? `<li><b>memory says</b> <div class=card style="margin:.3rem 0">${esc(r.evidence)}</div></li>` : ''}
      <li><b>fixer</b> ${accepted ? 'applied: ' + esc(DATA.fix) : 'investigated from scratch and applied its own fix'}.</li>
      <li><b>reviewer</b> ${accepted ? 'checked the fix against the stored root cause and approved it' : 'approved the investigated fix'}.</li>
    </ol>
    <div class=kpis>
      <div class=card><div class=k>this incident</div><div class=big>${r.tokens} tokens</div></div>
      <div class=card><div class=k>run average</div><div class=big>${DATA.runAvg} tokens</div></div>
      <div class=card><div class=k>run average, no filtering</div><div class=big>${base} tokens</div></div>
      <div class=card><div class=k>saved per incident, whole run</div><div class=big>${DATA.runSaved}%</div></div>
    </div>
    <div class=card>
      <div class=k>what memory stored for the next incident</div>
      <p>promoted to the shared knowledge base: <b>${r.promoted?'yes':'no'}</b>, artifact <span class=mono>${esc(r.artifact.slice(0,24))}…</span></p>
      <p class=note>The artifact is the record a later agent can cite, which is what makes the next reuse cheap.</p>
    </div>`;
}
document.querySelectorAll('button.pick').forEach(b=>b.onclick=()=>show(b.dataset.id));
el('pick').onchange=e=>show(e.target.value);
show(ids[0]);
"""


def page(run, base):
    records = {}
    for r in run["records"]:
        records[r["id"]] = {
            "id": r["id"], "agent": r["agent"], "service": r["service"], "symptom": r["symptom"],
            "action": r["action"], "evidence": r["evidence"], "artifact": r["artifact"],
            "promoted": r["promoted"], "score": r["score"], "tokens": r["tokens"],
        }
    # a first example that reused, then one that was rejected, then the rest
    order = ([i for i, r in records.items() if r["action"] == "reuse"][:1]
             + [i for i, r in records.items() if r["action"] == "reuse_rejected"][:1]
             + sorted(records))
    seen, ids = set(), []
    for i in order:
        if i not in seen:
            seen.add(i); ids.append(i)
    first = [r for r in run["records"] if r["action"] == "reuse"][0]
    data = {"floor": FLOOR, "baseline": base["tokens_per_incident"],
            "runAvg": run["tokens_per_incident"],
            "runSaved": round((1 - run["tokens_per_incident"] / base["tokens_per_incident"]) * 100, 1),
            "records": {i: records[i] for i in ids}, "fix": fix_of(first["evidence"])}
    data["records"] = {i: dict(records[i], fix=fix_of(records[i]["evidence"])) for i in ids}
    buttons = "".join(
        f'<button class=pick data-id="{i}">{html.escape(i)} {records[i]["service"]} '
        f'({"reuse" if records[i]["action"]=="reuse" else "rejected"})</button>' for i in ids[:4])
    options = "".join(f'<option value="{i}">{html.escape(i)} - {html.escape(records[i]["service"])} - '
                      f'{"reuse" if records[i]["action"]=="reuse" else "rejected"}</option>' for i in ids)
    js = JS.replace("__DATA__", json.dumps(data))
    return f"""<!doctype html><meta charset=utf-8><title>Explain one decision - ContextCon</title>
<style>{CSS}</style>
<header><b>ContextCon</b> <span class=note>shared memory incident desk on Meko</span>
<a href="index.html">Overview</a><a href="incidents.html">Incidents</a><a href="memory.html">Memory inspector</a>
<a href="meko.html">Meko context</a><a href="run.html">Run it yourself</a></header>
<main>
<h1>One decision, explained from its own trace</h1>
<p class=lede>{run['incidents']} incidents, four agents, one shared memory. Pick an incident and read the whole decision in
under two minutes: what the desk saw, what memory returned, whether the gate let it reuse, and what it cost.</p>
<div class=row>{buttons}
<select id=pick title="all incidents">{options}</select></div>
<div id=panel></div>
<div class=card>
  <div class=k>the run these numbers come from</div>
  <p>{run['incidents']} incidents, {run['solved_from_memory']} solved from memory, precision
  {run['precision']:.3f} ({run['solved_from_memory']}/{run['incidents']}), {run['tokens_per_incident']} tokens per incident
  against {base['tokens_per_incident']} with no filtering. Condition: {html.escape(run['condition'])}.</p>
  <p class=note>Honest reading: memory was asked on all {run['incidents']} incidents, the gate let
  {run['solved_from_memory']} through as reuse and rejected the other
  {run['incidents'] - run['solved_from_memory']}, which then ran full investigations. The floor sweep on
  <a href="meko.html">the Meko page</a> shows the trade: a higher floor raises precision and drops coverage. The incidents
  are synthetic, generated from the same clause set, so this measures consistency and citation discipline, not
  real-world accuracy.</p>
</div>
</main>
<script>{js}</script>"""


if __name__ == "__main__":
    run, base = load()
    open("docs/explain.html", "w").write(page(run, base))
    print("wrote docs/explain.html")
