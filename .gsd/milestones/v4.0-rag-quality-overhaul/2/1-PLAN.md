---
phase: 2
plan: 1
wave: 1
---

# Plan 2.1: Config Tuning + Retrieval Quality Gate

## Objective
Add similarity threshold filtering to the retrieval pipeline, replace hardcoded `n_results=50` with a config-driven value, and tune default config values (temperature, top-N). These are the "plumbing" changes that the writer prompt changes in Plan 2.2 depend on.

## Context
- .gsd/SPEC.md
- .gsd/phases/2/RESEARCH.md
- src/scorm_agents/config.py
- src/scorm_agents/writer/agent.py

## Tasks

<task type="auto">
  <name>Add new config fields + tune defaults</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    In the `Settings` class, make these changes:

    1. Add new field: `retrieval_similarity_threshold: float = 0.45`
       Place it after `retrieval_top_n`. Add comment: `# ADR-P2 — max cosine distance (1-similarity); chunks above this are filtered`
    2. Add new field: `retrieval_n_results: int = 15`
       Place it after `retrieval_similarity_threshold`. Add comment: `# ADR-P2 — per-query ChromaDB results limit`
    3. Change `llm_temperature` default: `0.7` → `0.3`
    4. Change `reranker_top_n` default: `20` → `10`
    5. Change `retrieval_top_n` default: `15` → `10`

    Do NOT rename any existing fields — this avoids breaking env vars.
  </action>
  <verify>python -c "from scorm_agents.config import get_settings; s = get_settings(); assert s.retrieval_similarity_threshold == 0.45; assert s.retrieval_n_results == 15; assert s.llm_temperature == 0.3; assert s.reranker_top_n == 10; assert s.retrieval_top_n == 10; print('OK')"</verify>
  <done>All 5 assertions pass — config defaults match research decisions</done>
</task>

<task type="auto">
  <name>Replace hardcoded n_results + add similarity threshold filter</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    In `_retrieve_and_rerank()`:

    1. **Reranker path** (line ~97): Replace `n_results=50` with `n_results=settings.retrieval_n_results`
    2. **Cosine path** (line ~149): Replace `n_results=50` with `n_results=settings.retrieval_n_results`
    3. **Cosine path — add threshold filter** (after line 169, before the `ranked[:top_n]` slice):
       ```python
       # Quality gate: filter chunks above distance threshold (ADR-P2)
       ranked = [(text, (dist, hdgs)) for text, (dist, hdgs) in ranked if dist < settings.retrieval_similarity_threshold]
       logger.info("After threshold filter (<%s): %d chunks remain", settings.retrieval_similarity_threshold, len(ranked))
       ```
       This MUST come BEFORE the `top_n` slice so threshold acts as a quality gate.
    4. **Reranker path — add threshold filter**: After dedup but before reranking (after line 112), add:
       - NOTE: The reranker path doesn't have raw distances readily available before reranking. Skip threshold for reranker path — the reranker itself is the quality gate. Only apply threshold to cosine path.

    Do NOT change function signatures. Do NOT touch heading context formatting logic.
  </action>
  <verify>grep -n "retrieval_n_results" src/scorm_agents/writer/agent.py | head -5 && grep -n "retrieval_similarity_threshold" src/scorm_agents/writer/agent.py | head -5</verify>
  <done>`retrieval_n_results` appears on 2 lines (reranker + cosine paths). `retrieval_similarity_threshold` appears on 2 lines (filter + log).</done>
</task>

## Success Criteria
- [ ] `config.py` has 2 new fields (`retrieval_similarity_threshold`, `retrieval_n_results`) and 3 changed defaults
- [ ] `writer/agent.py` uses `settings.retrieval_n_results` instead of hardcoded `50` in both paths
- [ ] Cosine path filters chunks by distance threshold before top-N slice
- [ ] No hardcoded `n_results=50` remains anywhere in `writer/agent.py`
