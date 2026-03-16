---
phase: 13
plan: 3
wave: 2
---

# Plan 13.3: Tests + Full Regression

## Objective
Write a comprehensive test suite for all Phase 13 changes and run full regression to ensure zero new failures.

## Context
- tests/test_phase12_smart_summarization.py (test pattern reference)
- src/scorm_agents/assessment/agent.py (modified in Plan 13.1)
- src/scorm_agents/writer/agent.py (modified in Plan 13.2)
- src/scorm_agents/config.py (modified in Plan 13.1)
- src/scorm_agents/architect/schema.py (modified in Plan 13.2)
- src/scorm_agents/pipeline.py (modified in Plan 13.2)

## Tasks

<task type="auto">
  <name>Write Phase 13 test suite</name>
  <files>tests/test_phase13_rag_context_isolation.py</files>
  <action>
    Create `tests/test_phase13_rag_context_isolation.py` with the following test classes:

    **TestAssessmentGrounding** (3 tests):
    1. `test_assessment_prompt_no_source_chunks` — mock LLM, call `generate_lesson_assessment` with a `LessonContent` that has source_chunks populated; verify the LLM ainvoke call's user prompt does NOT contain "Source Material" or any source chunk text
    2. `test_assessment_prompt_uses_lesson_content` — verify the LLM prompt DOES contain `lesson_content.content[:8000]`
    3. `test_assessment_system_prompt_no_source_material_reference` — verify system prompt says "lesson content" not "source material"

    **TestRerankerConfig** (2 tests):
    1. `test_default_reranker_top_n_is_15` — `Settings()` should have `reranker_top_n == 15`
    2. `test_reranker_top_n_env_override` — monkeypatch `SCORM_RERANKER_TOP_N=10`, verify `Settings().reranker_top_n == 10`

    **TestHeadingContext** (3 tests):
    1. `test_retrieve_and_rerank_returns_dicts_with_headings` — mock VectorStore.query to return documents + metadatas with headings; mock RerankerClient; call `_retrieve_and_rerank`; verify return is list of dicts with "text" and "headings" keys
    2. `test_write_lesson_formats_heading_context` — mock LLM + embeddings + store + reranker; call `write_lesson`; capture the user_prompt sent to LLM; verify it contains `[Контекст:` for chunks with headings
    3. `test_write_lesson_no_headings_no_context_prefix` — same setup but chunks have empty headings; verify no `[Контекст:` in prompt

    **TestPerLessonDocIds** (4 tests):
    1. `test_lesson_schema_has_source_doc_ids` — `Lesson(title="X")` has `source_doc_ids == []`
    2. `test_lesson_from_dict_parses_source_doc_ids` — parse from dict with `source_doc_ids: ["doc1"]`
    3. `test_distribute_lessons_uses_per_lesson_doc_ids` — create a CourseStructure where one lesson has `source_doc_ids=["doc-a"]` and another has empty; mock pipeline; verify Send payloads have correct doc_ids
    4. `test_distribute_lessons_fallback_to_global` — lesson with empty `source_doc_ids` gets global `doc_ids` from state

    Test pattern: follow Phase 12 style (unittest.mock, pytest.mark.asyncio, MagicMock/AsyncMock).
  </action>
  <verify>
    cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/test_phase13_rag_context_isolation.py -v
    # All tests should pass
  </verify>
  <done>12 Phase 13 tests pass (3 assessment + 2 config + 3 heading + 4 routing)</done>
</task>

<task type="auto">
  <name>Full regression test suite</name>
  <files>tests/</files>
  <action>
    Run the FULL test suite to verify zero new failures:
    ```
    cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/ -v --tb=short 2>&1 | tail -30
    ```
    Compare pass count against Phase 12 baseline (192 passed, 1 known e2e failure).
    Expected: 192 + 12 new = 204+ passed, same 1 pre-existing e2e failure.
  </action>
  <verify>
    uv run pytest tests/ -v --tb=short
    # Zero new failures, all Phase 13 tests pass
  </verify>
  <done>Full regression passes with zero new failures. Phase 13 tests: 12/12. Total: 204+ passed.</done>
</task>

## Success Criteria
- [ ] All 12 Phase 13 tests pass
- [ ] Full regression: zero new failures vs Phase 12 baseline
- [ ] No pre-existing test regressions
