---
phase: 1
plan: 2
wave: 1
---

# Plan 1.2: Multilingual Query Generation + Tests

## Objective
Fix the writer's query generation prompt to produce same-language queries (instead of English-only), and add automated tests verifying all 3 Phase 1 fixes.

## Context
- .gsd/SPEC.md
- .gsd/phases/1/RESEARCH.md
- src/scorm_agents/writer/agent.py
- tests/test_phase13_rag_context_isolation.py (pattern reference)

## Tasks

<task type="auto">
  <name>Add multilingual instruction to query generation prompt</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    In `_generate_queries()` (line 32), update the prompt to instruct same-language query generation.

    Change the current prompt from:
    ```
    Generate 3 to 5 search queries to find information about the following lesson topic.
    The queries should be diverse and cover different aspects of the topic.
    ```

    To:
    ```
    Generate 3 to 5 search queries to find information about the following lesson topic.
    The queries should be diverse and cover different aspects of the topic.

    CRITICAL: Generate ALL queries in the SAME LANGUAGE as the lesson title. If the lesson title is in Russian, write queries in Russian. If in English, write in English. Never mix languages.
    ```

    - Do NOT add external dependencies (no `langdetect`)
    - Do NOT change the function signature
    - Do NOT change the fallback query logic (lines 60-64)
    - Only modify the prompt string
  </action>
  <verify>uv run python -c "from scorm_agents.writer.agent import _generate_queries; print('import OK')"</verify>
  <done>Query generation prompt includes explicit same-language instruction</done>
</task>

<task type="auto">
  <name>Add Phase 1 test suite</name>
  <files>tests/test_phase1_critical_rag_fixes.py</files>
  <action>
    Create `tests/test_phase1_critical_rag_fixes.py` with 3 test classes covering all Phase 1 fixes:

    **1. TestRemoteHeadingPrepend** (3 tests):
    - `test_fetch_result_prepends_headings`: Mock the HTTP response from Docling Serve with chunks containing `headings: ["Chapter 1", "Section 1.1"]` and `text: "raw chunk"`. Assert the resulting `DocumentChunk.text` starts with `"Chapter 1 > Section 1.1\n\nraw chunk"`.
    - `test_fetch_result_no_headings`: Same but with empty headings list. Assert `DocumentChunk.text` is just the raw text.
    - `test_fetch_result_preserves_headings_metadata`: Assert `DocumentChunk.headings` still contains `["Chapter 1", "Section 1.1"]` (metadata is preserved independently of text prepend).

    **2. TestChunkSizeDefault** (2 tests):
    - `test_config_default_chunk_max_tokens`: `get_settings().chunk_max_tokens == 512`
    - `test_chunker_default_matches_config`: Inspect `chunk_document` function signature — default `max_tokens` parameter is 512.

    **3. TestMultilingualQueries** (2 tests):
    - `test_query_prompt_contains_language_instruction`: Import `_generate_queries`, mock `create_llm` to capture the prompt. Assert prompt contains "SAME LANGUAGE" instruction.
    - `test_query_prompt_contains_critical_keyword`: Assert prompt contains "CRITICAL" keyword for emphasis.

    Follow the pattern from `test_phase13_rag_context_isolation.py`:
    - Use `unittest.TestCase`
    - Use `unittest.mock.patch` and `unittest.mock.AsyncMock` for mocking
    - Use `asyncio.run()` for async tests
    - Import from `scorm_agents.*` directly
  </action>
  <verify>uv run pytest tests/test_phase1_critical_rag_fixes.py -v</verify>
  <done>All 7 tests pass; test file covers heading prepend, chunk size, and multilingual queries</done>
</task>

## Success Criteria
- [ ] Query generation prompt includes explicit same-language instruction with "CRITICAL" emphasis
- [ ] `tests/test_phase1_critical_rag_fixes.py` exists with 7 tests across 3 classes
- [ ] All 7 tests pass: `uv run pytest tests/test_phase1_critical_rag_fixes.py -v`
