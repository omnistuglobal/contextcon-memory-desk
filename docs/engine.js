// The desk's decision loop, ported to the browser so a judge can run it without installing anything.
// Source of truth: desk/eval2.py, "shared memory (lexical)" condition. tools/parity.mjs replays the same 200
// incidents through this file and desk/parity.py diffs every decision and score against the Python run.
// No server, no key, no network.

export const INVESTIGATE = 4200;   // modelled cost of a fresh investigation
export const RECALL = 600;         // modelled cost of a memory recall
export const THRESHOLD = 0.34;     // the confidence gate: below this, investigate instead of reuse

const TOK = (s) => s.toLowerCase().match(/[a-z0-9]+/g) || [];

export class Lexical {
  constructor(thr = THRESHOLD) { this.items = []; this.thr = thr; this.lastScore = 0; }
  add(key, text) { this.items.push({ key, text }); }

  idf() {
    const n = this.items.length;
    const df = new Map();
    for (const it of this.items) for (const w of new Set(TOK(it.key))) df.set(w, (df.get(w) || 0) + 1);
    return (w) => Math.log((n + 1) / ((df.get(w) || 0) + 0.5)) + 1;
  }
  static vec(s, idf) {
    const c = new Map();
    for (const w of TOK(s)) c.set(w, (c.get(w) || 0) + 1);
    const v = new Map();
    for (const [w, n] of c) v.set(w, n * idf(w));
    return v;
  }
  static norm(v) { let s = 0; for (const x of v.values()) s += x * x; return Math.sqrt(s) || 1; }

  // The decision. Returns the remembered lesson only when it clears the gate.
  search(q) {
    if (!this.items.length) { this.lastScore = 0; return { text: null, key: null, score: 0 }; }
    const idf = this.idf();
    const qv = Lexical.vec(q, idf), qn = Lexical.norm(qv);
    let best = null, bestKey = null, bs = 0;
    for (const it of this.items) {
      const kv = Lexical.vec(it.key, idf), kn = Lexical.norm(kv);
      let s = 0;
      for (const [w, v] of qv) s += v * (kv.get(w) || 0);
      s = s / (qn * kn);
      if (s > bs) { best = it.text; bestKey = it.key; bs = s; }
    }
    this.lastScore = bs;
    return { text: bs >= this.thr ? best : null, key: bs >= this.thr ? bestKey : null, score: bs };
  }

  // For display only: the top candidates with their scores, so a judge can see what lost.
  rank(q, k = 3) {
    if (!this.items.length) return [];
    const idf = this.idf();
    const qv = Lexical.vec(q, idf), qn = Lexical.norm(qv);
    const out = this.items.map((it) => {
      const kv = Lexical.vec(it.key, idf), kn = Lexical.norm(kv);
      let s = 0;
      for (const [w, v] of qv) s += v * (kv.get(w) || 0);
      return { key: it.key, text: it.text, score: s / (qn * kn) };
    });
    out.sort((a, b) => b.score - a.score);
    // Display only: the same lesson can be stored many times, so show each key once.
    const seen = new Set(), uniq = [];
    for (const c of out) { if (seen.has(c.key)) continue; seen.add(c.key); uniq.push(c); if (uniq.length === k) break; }
    return uniq;
  }
}

export const lesson = (inc) => `root cause ${inc.root_cause}; fix: ${inc.fix}`;
export const query = (inc) => `${inc.service} ${inc.symptom}`;

// One incident through the desk: triage, recall, reuse or investigate, fix, review.
export function step(mem, inc) {
  const q = query(inc);
  const candidates = mem.rank(q, 3);
  const r = mem.search(q);
  let action, cost, right = null;
  if (r.text && r.text.includes(inc.root_cause)) { action = "reuse"; cost = RECALL; right = true; }
  else if (r.text) { action = "reuse_rejected"; cost = RECALL + INVESTIGATE; right = false; }
  else { action = "investigate"; cost = INVESTIGATE; }
  const rec = {
    id: inc.id, service: inc.service, symptom: inc.symptom, truth: inc.root_cause, fix: inc.fix,
    action, cost, right, score: r.score, evidence: r.text, candidates,
  };
  mem.add(q, lesson(inc));
  return rec;
}

export function replay(incidents) {
  const mem = new Lexical();
  const records = [];
  let tokens = 0, solved = 0, wrong = 0, hits = 0;
  for (const inc of incidents) {
    const rec = step(mem, inc);
    tokens += rec.cost;
    if (rec.action === "reuse") { solved++; hits++; }
    if (rec.action === "reuse_rejected") { wrong++; hits++; }
    records.push(rec);
  }
  const n = incidents.length || 1;
  return {
    n: incidents.length, records, tokens, solved, wrong, hits,
    solved_pct: Math.round((1000 * solved) / n) / 10,
    precision: hits ? Math.round((1000 * solved) / hits) / 1000 : null,
    tokens_per_incident: Math.round(tokens / n),
    saved_pct: Math.round((1000 * (1 - tokens / n / INVESTIGATE))) / 10,
    memory: mem,
  };
}
