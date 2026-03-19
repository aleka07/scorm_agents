---
phase: 3
plan: 1
status: complete
---

# Summary: Plan 3.1 — Map-Reduce Summarizer Core

## What Was Done
Rewrote `src/scorm_agents/ingestion/summarizer.py` with full Map-Reduce hierarchical summarization:

1. **HeadingSummary dataclass** — heading, chunk_count, key_topics, definitions, key_facts, summary
2. **SKIP_HEADINGS** — filters bibliography/ToC headings (Russian + English)
3. **_group_chunks_by_heading()** — groups by `headings[0]`, "__no_heading__" sentinel
4. **MAP_SYSTEM_PROMPT** (Russian) — extracts key_topics, definitions, key_facts, summary per heading
5. **_summarize_heading_group()** — single heading LLM call with 320K char guard
6. **_map_heading_summaries()** — parallel execution with `asyncio.Semaphore(concurrency)`
7. **REDUCE_SYSTEM_PROMPT** (Russian) — synthesizes global educational profile
8. **_reduce_to_profile()** — single reduce LLM call
9. **Rewritten summarize_document()** — new params: `chunks`, `concurrency`; method="map_reduce"
10. **EducationalProfile** — new `heading_summaries` field; saves `{doc_id}_heading_summaries.json`

## Commit
`82600ff` — feat(phase-3): Map-Reduce summarizer core + pipeline integration
