---
phase: 7
plan: 1
wave: 1
status: complete
---

# Summary 7.1: Inclusive Chunk Threshold + Tests

## What Changed
- `_extract_chapter_intros` in `summarizer.py`: loop changed from exclusive (check-then-append) to inclusive (append-then-check)
- The chunk that crosses `CHAPTER_INTRO_MAX_CHARS` (2000) is now included, giving the LLM more context

## Tests Added (4)
- `test_inclusive_threshold`: 700+600+800=2100 > 2000, all 3 included ✅
- `test_single_chunk_over_limit`: 1 chunk of 3000, included ✅
- `test_stops_after_exceeding`: 5×500, stops at 4th (2000 >= 2000) ✅
- `test_fallback_no_chunks`: character-based slicing fallback ✅

## Verification
- 18/18 tests pass (14 existing + 4 new)
