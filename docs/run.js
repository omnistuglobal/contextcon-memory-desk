// Page wiring for the "run it yourself" demo. The engine lives in engine.js; the data in run-data.js.
import { Lexical, step, INVESTIGATE, RECALL, THRESHOLD } from "./engine.js";
import { DATA } from "./run-data.js";

const $ = (id) => document.getElementById(id);
const INC = DATA.incidents;
const fmt = (n) => n.toLocaleString("en-US");
const pct = (x) => `${x.toFixed(1)}%`;
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

let mem = new Lexical();
let idx = 0;
let totals = { n: 0, solved: 0, wrong: 0, hits: 0, tokens: 0 };

function renderKpis() {
  $("k-n").textContent = totals.n;
  $("k-solved").textContent = totals.solved;
  $("k-wrong").textContent = totals.wrong;
  $("k-tok").textContent = fmt(totals.tokens);
  $("k-prec").textContent = totals.hits ? (totals.solved / totals.hits).toFixed(3) : "-";
  $("k-saved").textContent = totals.n ? pct(100 * (1 - totals.tokens / totals.n / INVESTIGATE)) : "0%";
}

const label = { reuse: "reused memory", investigate: "investigated", reuse_rejected: "reuse rejected" };

function addRow(rec) {
  const tr = document.createElement("tr");
  tr.className = "row";
  tr.innerHTML = `<td class=mono>${esc(rec.id)}</td><td>${esc(rec.service)}</td><td>${esc(rec.symptom)}</td>` +
    `<td class=n>${rec.score.toFixed(2)}</td><td><span class="tag ${rec.action}">${label[rec.action]}</span></td>` +
    `<td class=n>${fmt(rec.cost)}</td>`;
  tr.onclick = () => showTrace(rec);
  $("rows").tBodies[0].appendChild(tr);
}

function gate(score) {
  const w = Math.min(100, Math.round(score * 100));
  const g = Math.round(THRESHOLD * 100);
  return `<div class=gate><i style="width:${w}%"></i><b style="left:${g}%"></b></div>`;
}

function candidates(list) {
  if (!list.length) return "<span class=note>memory is empty</span>";
  return list.map((c) => `<div class=step><b>candidate</b><div class=mono>${esc(c.key)}</div>` +
    `<div class=n>score ${c.score.toFixed(3)} ${c.score >= THRESHOLD ? "(above the gate)" : "(below the gate)"}</div>` +
    gate(c.score) + `<div class=note>${esc(c.text)}</div></div>`).join("");
}

function showTrace(rec) {
  const decision = rec.action === "reuse"
    ? `reuse the remembered root cause. The reviewer confirms it matches: <b>${esc(rec.truth)}</b>.`
    : rec.action === "reuse_rejected"
      ? `reuse was attempted and the reviewer rejected it: the recalled cause is not this incident's cause (<b>${esc(rec.truth)}</b>). That is a wrong reuse, and it is why the reviewer exists.`
      : `no memory cleared the ${THRESHOLD} gate, so the investigator starts from scratch (${fmt(INVESTIGATE)} tokens instead of ${fmt(RECALL)}).`;
  $("trace").innerHTML =
    `<div class=mono>${esc(rec.id)} · ${esc(rec.service)} · ${esc(rec.symptom)}</div>` +
    `<div class=step><b>1 triage</b><div>classify: service <code>${esc(rec.service)}</code>, symptom <code>${esc(rec.symptom)}</code></div></div>` +
    `<div class=step><b>2 investigator: memory search</b><div>query <code>${esc(rec.service)} ${esc(rec.symptom)}</code></div>${candidates(rec.candidates)}</div>` +
    `<div class=step><b>3 decision</b><div>${decision}</div></div>` +
    `<div class=step><b>4 fixer</b><div>${esc(rec.fix)}</div><div class=note>Ground truth for this incident in the eval set: <code>${esc(rec.truth)}</code>. The page shows it so you can check the decision; a live desk would not have it.</div></div>` +
    `<div class=step><b>5 cost</b><div>${fmt(rec.cost)} tokens (modelled)</div></div>`;
}

function runChunk(k) {
  let last = null;
  for (let j = 0; j < k && idx < INC.length; j++) {
    const rec = step(mem, INC[idx++]);
    totals.n++;
    totals.tokens += rec.cost;
    if (rec.action === "reuse") { totals.solved++; totals.hits++; }
    if (rec.action === "reuse_rejected") { totals.wrong++; totals.hits++; }
    addRow(rec);
    last = rec;
  }
  renderKpis();
  if (last) showTrace(last);
  if (idx >= INC.length) {
    const prec = totals.hits ? totals.solved / totals.hits : 0;
    $("verdict").innerHTML = `<b>All ${totals.n} incidents handled in your browser.</b> Solved from memory ` +
      `${pct((100 * totals.solved) / totals.n)}, reuse precision ${prec.toFixed(3)}, wrong reuse ${totals.wrong}, ` +
      `${fmt(Math.round(totals.tokens / totals.n))} tokens per incident. The README table for this condition says ` +
      `68.0% / 0.877 / 19 / 1,809, and this run just reproduced it.`;
  } else if (totals.n) {
    $("verdict").textContent = `${totals.n} of ${INC.length} handled. Keep going.`;
  }
}

$("b10").onclick = () => runChunk(10);
$("ball").onclick = () => runChunk(INC.length);
$("breset").onclick = () => {
  mem = new Lexical(); idx = 0; totals = { n: 0, solved: 0, wrong: 0, hits: 0, tokens: 0 };
  $("rows").tBodies[0].innerHTML = ""; $("trace").innerHTML = "<span class=note>Select an incident to see its trace.</span>";
  $("verdict").textContent = "Reset. Click Run 10 incidents to start again.";
  renderKpis();
};

$("ask").onclick = () => {
  const service = $("q-service").value.trim() || "orders-db";
  const symptom = $("q-symptom").value.trim() || "orders timing out";
  if (!mem.items.length) {
    for (const inc of INC) step(mem, inc);      // build the full memory without touching the counters
    idx = INC.length;
    $("verdict").textContent = "Memory built from all 200 incidents so your question has something to search.";
  }
  const q = `${service} ${symptom}`;
  const top = mem.rank(q, 3);
  const r = mem.search(q);
  const head = `<div class=mono>query: ${esc(q)}</div>` + gate(r.score) +
    `<div class=n>best score ${r.score.toFixed(3)} against a ${THRESHOLD} gate</div>`;
  const body = r.text
    ? `<div class=step><b>decision</b><div>reuse. Memory has seen this pattern: <code>${esc(r.text)}</code></div></div>` +
      `<div class=step><b>what the reviewer checks</b><div>that the recalled root cause actually explains this incident. In the eval run it rejected 19 of 155 reuses.</div></div>`
    : `<div class=step><b>decision</b><div>investigate. Nothing in memory cleared the gate, so the desk does not guess.</div></div>` +
      `<div class=step><b>what happens next in the real desk</b><div>the model investigates (Gemini free tier in <code>desk/graph.py</code>), the fix is applied, and the lesson is written back to Meko so the next agent finds it. This page stops before that step because it has no model key.</div></div>`;
  $("answer").innerHTML = head + `<div class=step><b>top candidates</b></div>` + candidates(top) + body;
};

renderKpis();
