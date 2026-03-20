---
phase: 7
plan: 1
wave: 1
---

# Plan 7.1: Inclusive Chunk Threshold + Tests

## Objective
Change `_extract_chapter_intros` to use inclusive threshold (include the chunk that crosses 2000 chars) and add unit tests. This gives the LLM more context for educational profile generation.

## Context
- .gsd/ROADMAP.md
- .gsd/phases/7/RESEARCH.md
- src/scorm_agents/ingestion/summarizer.py
- tests/test_phase3_hierarchical_summarization.py (test patterns)

## Tasks

<task type="auto">
  <name>Inclusive chunk threshold in _extract_chapter_intros</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    In `_extract_chapter_intros` (line ~370-378), change the loop logic from exclusive to inclusive:

    BEFORE:
    ```python
    for ct in chunk_texts:
        if total_chars + len(ct) > CHAPTER_INTRO_MAX_CHARS and selected:
            break
        selected.append(ct)
        total_chars += len(ct)
    ```

    AFTER:
    ```python
    for ct in chunk_texts:
        selected.append(ct)
        total_chars += len(ct)
        if total_chars >= CHAPTER_INTRO_MAX_CHARS:
            break
    ```

    This removes the need for `and selected` guard because we always append first.
    Do NOT change `CHAPTER_INTRO_MAX_CHARS = 2000`.
    Do NOT modify any other function.
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.summarizer import _extract_chapter_intros; print('import ok')"</verify>
  <done>Loop rearranged: append-then-check instead of check-then-append</done>
</task>

<task type="auto">
  <name>Unit tests for _extract_chapter_intros</name>
  <files>tests/test_phase3_hierarchical_summarization.py</files>
  <action>
    Add a new test class `TestExtractChapterIntros` to the existing test file. Import `_extract_chapter_intros` from summarizer. Use the existing `_make_chunk` helper.

    Tests to add:

    1. `test_inclusive_threshold` — 3 chunks of 700+600+800 chars mapped to heading "Ch1".
       Chapter title = "Ch1". Expected: all 3 chunks included (total 2100 > 2000).

    2. `test_single_chunk_over_limit` — 1 chunk of 3000 chars.
       Expected: chunk included (always at least 1).

    3. `test_stops_after_exceeding` — 4 chunks of 600+600+600+600 chars.
       Expected: first 4 would be 2400, but should stop at 3 (1800 < 2000, then 2400 >= 2000 → take 4th? No: 600+600=1200 < 2000, 1200+600=1800 < 2000, 1800+600=2400 >= 2000 → stop after 4th). Wait — all 4 would be included since we stop AFTER hitting 2000.
       Better test: 5 chunks of 500 each. 500+500=1000, +500=1500, +500=2000 → stop at 4 (2000 >= 2000). 5th excluded.
       Expected: 4 chunks included.

    4. `test_fallback_no_chunks` — Chapter with content but no matching chunks.
       Expected: character-based slicing fallback.

    Create DocumentChunk fixtures with `_make_chunk` and Chapter fixtures with `Chapter(title=..., content=...)`.
  </action>
  <verify>uv run pytest tests/test_phase3_hierarchical_summarization.py::TestExtractChapterIntros -v</verify>
  <done>All 4 tests pass, including inclusive threshold test confirming 3 chunks (2100 chars) are included</done>
</task>

## Success Criteria
- [ ] `_extract_chapter_intros` uses inclusive threshold logic
- [ ] 4 new tests pass in `TestExtractChapterIntros`
- [ ] Existing tests still pass: `uv run pytest tests/test_phase3_hierarchical_summarization.py -v`
