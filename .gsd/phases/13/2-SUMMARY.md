---
phase: 13
plan: 2
completed_at: 2026-03-16T22:58
duration_minutes: 8
---

# Summary: Heading Context in Chunks + Per-Lesson doc_id Routing

## Results
- 2 tasks completed
- All verifications passed

## Tasks Completed
| Task | Description | Commit | Status |
|------|-------------|--------|--------|
| 1 | Add heading context to retrieved chunks (ADR-041) | 7acaade | ✅ |
| 2 | Per-lesson doc_id routing through pipeline (ADR-042) | 7acaade | ✅ |

## Deviations Applied
None — executed as planned.

## Files Changed
- `src/scorm_agents/ingestion/store.py` — added optional `include` parameter to `VectorStore.query()`
- `src/scorm_agents/writer/agent.py` — both cosine and reranker paths request metadatas, extract headings, format with `[Контекст: ...]` prefix
- `src/scorm_agents/architect/schema.py` — added `source_doc_ids: list[str]` field to `Lesson`; updated `_from_dict()`
- `src/scorm_agents/architect/agent.py` — added `source_doc_ids` to SYSTEM_PROMPT JSON example + rule
- `src/scorm_agents/pipeline.py` — per-lesson doc_id routing with fallback to global doc_ids

## Verification
- `Lesson(title='T', source_doc_ids=['doc1']).source_doc_ids`: ✅ returns `['doc1']`
- `Lesson(title='T').source_doc_ids`: ✅ returns `[]`
- `grep Контекст|headings|include writer/agent.py store.py`: ✅ all present
