# Meko capability test (2026-12-09, free tier)

- MCP endpoint https://mcp.mekodata.ai/mcp works with a personal API key (kept out of the repo).
- 56 tools: memory (add/search/promote/update), conversations (turn storage), token usage tracking, artifacts, knowledge base upload+search, datapacks/projects, AMP Postgres, self-learning status.
- memory_search is cross-agent: a memory written by agent `investigator` was found by agent `fixer`. This is the base of the "never solve it twice" story.
- Free tier: 10 datapacks, 1,000 conversation turns (one-time), 100 MB KB storage, 5 MB max file.
- Plan impact: budget turns carefully. Seed data goes through memory_add (not conversation turns) and benchmarks use few turns.
