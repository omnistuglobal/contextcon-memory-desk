"""Explain-this-decision page: turns data/trace.json into a plain-language HTML timeline."""
import json, html
SAY = {"classify": "Read the alert and noted the service and symptom.",
       "reuse": "Found a past incident in shared memory and reused its root cause instead of investigating again.",
       "investigate": "Nothing useful in memory, so it ran a full investigation.",
       "apply": "Applied the fix.", "approve": "Checked the fix against the known root cause and approved."}
def page(trace, bench):
    rows = ""
    for t in trace[-24:]:
        ev = f"<div class=ev>Evidence: {html.escape(t['evidence'])}</div>" if t.get("evidence") else ""
        rows += f"<li><b>{t['agent']}</b> <i>{t['action']}</i><p>{SAY.get(t['action'], '')} <small>{html.escape(t['why'])}</small></p>{ev}</li>"
    return f"""<!doctype html><meta charset=utf-8><title>Why did the desk do that?</title>
<style>body{{font:16px system-ui;max-width:760px;margin:2rem auto;padding:0 1rem}}li{{margin:1rem 0}}.ev{{background:#eef;padding:.4rem;border-radius:6px}}.k{{display:flex;gap:2rem}}.k div{{font-size:2rem}}</style>
<h1>Explain this decision</h1><div class=k><div>{bench['saved_pct']}%<br><small>tokens saved</small></div><div>{bench['reuse_hits']}/{bench['incidents']}<br><small>incidents solved from memory</small></div></div>
<ol>{rows}</ol>"""
if __name__ == "__main__":
    open("docs/explain.html", "w").write(page(json.load(open("data/trace.json")), json.load(open("data/bench.json"))))
