---
phase: 6
plan: 2
status: complete
---

# Summary: Plan 6.2 — Deterministic Queries + Query Attribution

## What Was Done

### Task 1: Deterministic _generate_queries (ADR-058)
- Replaced async LLM-based query generation with sync deterministic function
- `queries = [lesson_title] + [each objective] + [f"{title} {heading}" for heading in relevant_headings]`
- Removed `@retry_async` decorator and `settings`/`callbacks` parameters
- Saves 1 LLM call × N lessons

### Task 2: Query attribution in _retrieve_and_rerank
- Return type changed from `list[str]` to `list[tuple[str, str]]` — `(formatted_text, query_text)`
- Both reranker and cosine paths now track which query first retrieved each chunk
- write_lesson formats chunks as `[Source N] (retrieved by: "query")\ntext`

### Task 3: Tests
- 4 tests in `test_phase6_chapter_writer.py`:
  - `test_deterministic_queries_from_objectives` ✅
  - `test_deterministic_queries_with_headings` ✅
  - `test_write_lesson_includes_query_attribution` ✅
  - `test_write_lesson_no_llm_for_queries` ✅

## Files Modified
- `src/scorm_agents/writer/agent.py` — deterministic queries + attribution + write_lesson update
- `tests/test_phase6_chapter_writer.py` — 4 new tests
