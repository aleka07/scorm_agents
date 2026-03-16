---
phase: 13
plan: 3
wave: 2
---

# Plan 13.3: Tests + Full Regression

## Objective
Write a comprehensive test suite for all Phase 13 changes and run full regression to ensure zero new failures.

## Context
- tests/test_phase12_5_reranker_bypass.py (test pattern reference — mock VectorStore, create_embeddings)
- src/scorm_agents/assessment/agent.py (modified in Plan 13.1)
- src/scorm_agents/writer/agent.py (modified in Plan 13.2)
- src/scorm_agents/ingestion/docling_client.py (modified in Plan 13.1)
- src/scorm_agents/ingestion/pipeline.py (modified in Plan 13.1)
- src/scorm_agents/architect/schema.py (modified in Plan 13.2)
- src/scorm_agents/pipeline.py (modified in Plan 13.2)

## Tasks

<task type="auto">
  <name>Write Phase 13 test suite</name>
  <files>tests/test_phase13_rag_context_isolation.py</files>
  <action>
    Create `tests/test_phase13_rag_context_isolation.py` following `test_phase12_5_reranker_bypass.py` patterns (unittest.mock, pytest.mark.asyncio, MagicMock/AsyncMock):

    **TestAssessmentGrounding** (3 tests):
    1. `test_assessment_prompt_no_source_chunks` — mock LLM, call `generate_lesson_assessment` with a `LessonContent` that has source_chunks populated; capture the LLM ainvoke call args; verify the user prompt does NOT contain "Source Material" or any source chunk text
    2. `test_assessment_prompt_uses_lesson_content` — verify the LLM prompt DOES contain `lesson_content.content[:8000]`
    3. `test_assessment_system_prompt_no_source_material_reference` — verify system prompt says "lesson content" not "source material"

    **TestHeadingContext** (3 tests):
    1. `test_cosine_path_returns_heading_context` — mock VectorStore.query to return documents + metadatas + distances where chunks have headings (`json.dumps(["Chapter 1", "Section 1.1"])`); call `_retrieve_and_rerank`; verify returned strings contain `[Контекст: Chapter 1 > Section 1.1]` prefix
    2. `test_cosine_path_no_headings_no_prefix` — same setup but chunks have empty headings JSON `"[]"`; verify no `[Контекст:` in returned strings
    3. `test_write_lesson_includes_heading_context_in_prompt` — mock LLM + embeddings + store; call `write_lesson`; capture the user_prompt sent to LLM; verify it contains `[Контекст:` for chunks with headings

    **TestPerLessonDocIds** (4 tests):
    1. `test_lesson_schema_has_source_doc_ids_default` — `Lesson(title="X")` has `source_doc_ids == []`
    2. `test_lesson_from_dict_parses_source_doc_ids` — `CourseStructure._from_dict()` with lesson dict containing `source_doc_ids: ["doc1"]`; verify parsed lesson's `source_doc_ids == ["doc1"]`
    3. `test_distribute_lessons_uses_per_lesson_doc_ids` — create a CourseStructure where one lesson has `source_doc_ids=["doc-a"]` and another has empty; mock pipeline state; call `distribute_lessons`; verify Send payloads have correct doc_ids
    4. `test_distribute_lessons_fallback_to_global` — lesson with empty `source_doc_ids` gets global `doc_ids` from state

    **TestDoclingCacheClear** (2 tests):
    1. `test_clear_converters_calls_endpoint` — mock httpx client, call `clear_converters()`, verify GET to `/v1/clear/converters`
    2. `test_clear_converters_handles_failure` — mock httpx to raise exception, verify no exception propagates

    Total: 12 tests.

    Test pattern: follow Phase 12.5 style — patch at `scorm_agents.writer.agent.VectorStore`, `scorm_agents.writer.agent.create_embeddings`, etc.
  </action>
  <verify>
    cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/test_phase13_rag_context_isolation.py -v
    # All 12 tests should pass
  </verify>
  <done>12 Phase 13 tests pass (3 assessment + 3 heading + 4 routing + 2 cache clear)</done>
</task>

<task type="auto">
  <name>Full regression test suite</name>
  <files>tests/</files>
  <action>
    Run the FULL test suite to verify zero new failures:
    ```
    cd /home/gx10-5/projects/scorm_agents && uv run pytest tests/ -v --tb=short 2>&1 | tail -30
    ```
    Compare pass count against Phase 12.5 baseline (201 passed, 1 known pre-existing e2e failure).
    Expected: 201 + 12 new = 213+ passed, same 1 pre-existing e2e failure.
  </action>
  <verify>
    uv run pytest tests/ -v --tb=short
    # Zero new failures, all Phase 13 tests pass
  </verify>
  <done>Full regression passes with zero new failures. Phase 13 tests: 12/12. Total: 213+ passed.</done>
</task>

## Success Criteria
- [ ] All 12 Phase 13 tests pass
- [ ] Full regression: zero new failures vs Phase 12.5 baseline (201 passed)
- [ ] No pre-existing test regressions
