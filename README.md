# Memory Desk: an incident desk where agents never solve the same problem twice

Four agents (triage, investigator, fixer, reviewer) handle incidents on top of one shared memory in [Meko](https://mekodata.ai). When an incident looks like one the team has seen, the investigator reuses the stored root cause instead of starting over. Every step is logged, and an "Explain this decision" page turns the log into plain language.

Built for ContextCon. Themes: **Never Solve It Twice** and **Show Your Work**.

## Results (40 synthetic incidents, 10 recurring root causes)
| | Without memory | With Meko shared memory |
|---|---|---|
| Incidents solved from memory | 0 | 25 of 40 (real Meko searches) |
| Tokens (modelled) | 168,000 | 78,000 (**53.6% fewer**) |

Token costs are modelled constants (4,200 for a fresh investigation, 600 for a recall). Reuse hits come from real Meko `memory_search` calls. Reproduce: `python3 desk/bench.py` (needs a Meko key) or `--offline`.

## How Meko is used
- `memory_add` / `memory_search`: the shared memory (cross-agent: memory written by one agent is found by another).
- `conversation_create`: groups a run so traces nest under one conversation.
- Tools in `tools/mekoclient.py` (MCP over HTTP).

## Layout
- `desk/graph.py`: LangGraph pipeline (triage, recall, reuse or investigate, fix, review). Gemini (free tier) does the fresh investigation, with retry and fallback across models.
- `desk/desk.py`, `desk/bench.py`: benchmark harness. `desk/seed.py`: synthetic incidents.
- `desk/explain.py` writes `docs/explain.html`: the decision timeline in plain words.
- `tests/`: `pytest -q tests`.

## Run
```
pip install -r requirements.txt
export MEKO_API_KEY=... GEMINI_API_KEY=...
python3 desk/bench.py && python3 desk/explain.py
```

## Licence
Apache-2.0. Uses LangGraph (MIT) and the Meko MCP service.
