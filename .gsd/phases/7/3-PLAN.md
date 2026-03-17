---
phase: 7
plan: 3
wave: 2
---

# Plan 7.3: Phase 7 Tests

## Objective
Write tests covering all Phase 7 changes: Architect anti-exhaustive-read guards,
prompt hardening, recursion limit, Writer ReAct agent conversion, tool creation,
and chunk deduplication.

## Context
- .gsd/phases/7/1-PLAN.md (what 7A implements)
- .gsd/phases/7/2-PLAN.md (what 7B implements)
- tests/test_phase4_architect_writer_integration.py (existing test patterns)
- tests/test_phase5_per_document_filtering.py (existing test patterns)
- src/scorm_agents/config.py (new settings)
- src/scorm_agents/architect/agent.py (updated)
- src/scorm_agents/architect/tools.py (updated)
- src/scorm_agents/writer/tools.py (new)
- src/scorm_agents/writer/agent.py (updated)

## Tasks

<task type="auto">
  <name>Write test_phase7_agentic_retrieval.py</name>
  <files>tests/test_phase7_agentic_retrieval.py [NEW]</files>
  <action>
    Create a new test file with the following tests (using pytest, unittest.mock):

    **Architect (7A) tests:**

    1. `test_architect_config_defaults` — verify Settings has the 4 new fields
       with correct defaults (30, 5, 20, 3)

    2. `test_architect_system_prompt_search_first` — import SYSTEM_PROMPT from
       architect/agent.py, assert it contains "Search-First Strategy",
       "CORRECT workflow", "WRONG workflow"

    3. `test_architect_get_chapter_text_warning_docstring` — create tools via
       `create_architect_tools(Settings())`, find `get_chapter_text`, assert
       its description contains "WARNING" and "HIGH TOKEN COST"

    4. `test_architect_search_documents_primary_docstring` — create tools,
       find `search_documents`, assert description contains "PRIMARY TOOL"

    5. `test_architect_chapter_read_limit` — create a temp summaries dir with
       a fake summary JSON + 6 chapter .md files. Create tools with
       `Settings(chroma_persist_dir=str(tmp/chroma), architect_max_chapters_per_doc=3)`.
       Call `get_chapter_text` 3 times (should succeed), then call a 4th time —
       assert the return value contains "Limit reached"

    6. `test_architect_run_passes_recursion_limit` — mock `create_react_agent`
       to return a mock agent. Call `run_architect()`. Assert the mock's
       `ainvoke` was called with config dict containing `recursion_limit: 30`

    **Writer (7B) tests:**

    7. `test_writer_tools_creation` — call `create_writer_tools()` with mock
       settings+paths, assert 3 tools returned with correct names

    8. `test_writer_chapter_dedup_in_search` — create writer tools with fake
       summaries dir. Call `get_chapter_text` to fetch a chapter. Then call
       `search_chunks` (mock VectorStore to return chunks that overlap with
       chapter text). Assert overlapping chunks are filtered out

    9. `test_writer_chapter_read_limit` — same structure as test 5 but using
       `create_writer_tools` and `writer_max_chapters_per_doc=2`

    10. `test_write_lesson_uses_react_agent` — mock `create_react_agent` to
        return a mock agent that returns a fake message. Call `write_lesson()`.
        Assert `create_react_agent` was called, and the result is a LessonContent

    **All tests must be synchronous or `@pytest.mark.asyncio` as needed.**
    Use `tmp_path` fixture for temp directories. Mock external services
    (LLM, embeddings, ChromaDB).
  </action>
  <verify>uv run pytest tests/test_phase7_agentic_retrieval.py -v</verify>
  <done>All 10 tests pass; no test touches external services</done>
</task>

<task type="auto">
  <name>Run full regression suite</name>
  <files>(no file changes)</files>
  <action>
    Run the complete test suite to verify no existing tests are broken:
    ```bash
    uv run pytest tests/ -v --timeout=60
    ```
    If any existing test fails, investigate and fix without breaking Phase 7 changes.
  </action>
  <verify>uv run pytest tests/ -v --timeout=60</verify>
  <done>All tests pass (both new Phase 7 tests and all existing tests)</done>
</task>

## Success Criteria
- [ ] `test_phase7_agentic_retrieval.py` has 10 tests covering all Phase 7 changes
- [ ] All 10 new tests pass
- [ ] Full regression suite passes (no existing tests broken)
