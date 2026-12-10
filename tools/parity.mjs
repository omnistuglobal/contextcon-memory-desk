// Replay the 200 incidents through the browser engine and write what it decided.
// desk/parity.py runs the same set through desk/eval2.py and diffs the two.
import { writeFileSync } from "node:fs";
import { replay } from "../docs/engine.js";
import { DATA } from "../docs/run-data.js";

const out = replay(DATA.incidents);
const slim = {
  n: out.n, tokens: out.tokens, solved: out.solved, wrong: out.wrong, hits: out.hits,
  records: out.records.map((r) => ({ id: r.id, action: r.action, score: r.score, evidence: r.evidence })),
};
writeFileSync(process.argv[2] || "data/parity-js.json", JSON.stringify(slim, null, 1));
console.log(`browser engine: ${slim.n} incidents, solved ${out.solved} (${out.solved_pct}%), wrong ${out.wrong}, tokens ${slim.tokens}`);
