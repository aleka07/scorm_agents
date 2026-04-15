---
phase: 7
level: 1
researched_at: 2026-03-20
---

# Phase 7 Research — Chunk-Aware Chapter Intros

## Questions Investigated
1. How does the current `_extract_chapter_intros` logic work, and what exactly needs to change?
2. What do real-world chunk sizes look like, and how will the change affect output?
3. Are there existing tests covering `_extract_chapter_intros`?

## Findings

### 1. Current Logic Analysis

**File**: `src/scorm_agents/ingestion/summarizer.py` lines 346–391

The function `_extract_chapter_intros` iterates over `chunk_texts` for each chapter:

```python
for ct in chunk_texts:
    if total_chars + len(ct) > CHAPTER_INTRO_MAX_CHARS and selected:
        break  # ← stops BEFORE adding the chunk that exceeds limit
    selected.append(ct)
    total_chars += len(ct)
```

**Current behavior**: Exclusive threshold — if adding the next chunk would exceed 2000 chars AND at least 1 chunk is already selected, stop. The chunk that would push past the limit is NOT included.

**Desired behavior**: Inclusive threshold — add chunks until we exceed the limit, then stop. The chunk that pushes past 2000 chars IS included.

The fix is a 2-line change to the loop:

```python
for ct in chunk_texts:
    selected.append(ct)
    total_chars += len(ct)
    if total_chars >= CHAPTER_INTRO_MAX_CHARS:
        break  # ← stops AFTER including the chunk that hit/exceeded limit
```

### 2. Real-World Chunk Sizes (2512.24601v1)

| Heading | Chunks | Sizes | Total |
|---------|--------|-------|-------|
| RECURSIVE LANGUAGE MODELS | 1 | [129] | 129 |
| ABSTRACT | 1 | [707] | 707 |
| 1 INTRODUCTION | 3 | [2156, 1888, 961] | 5005 |
| 2 SCALING LONG CONTEXT TASKS | 1 | [1095] | 1095 |
| 2.1 TASKS | 2 | [2215, 1088] | 3303 |
| 3 RESULTS AND DISCUSSION | 8 | [237, 1092, ...] | 9041 |
| 5 LIMITATIONS AND FUTURE WORK | 1 | [1244] | 1244 |

**Impact analysis**:
- Headings with a single chunk: No change (always at least 1 chunk included)
- Headings where first chunk > 2000: No change (e.g. "1 INTRODUCTION" first chunk is 2156, already included by both old and new logic)
- **Headings with small chunks**: This is where the change matters. For "3 RESULTS AND DISCUSSION": chunks are 237+1092+847+1450+... Current logic would take chunks until just under 2000 → 237+1092=1329, then 1329+847=2176 > 2000 → stops at 2 chunks (1329 chars). **New logic** would include the 3rd chunk → 3 chunks (2176 chars)

### 3. No Existing Tests

No tests currently cover `_extract_chapter_intros`. The function is called only from `summarize_document()` and tested indirectly. Phase 7 should add dedicated unit tests.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Threshold approach | Inclusive (add chunk, then check) | Matches ROADMAP spec. Gives LLM more context for better educational profiles |
| Constant value | Keep `CHAPTER_INTRO_MAX_CHARS = 2000` | Already set correctly in code |
| Implementation | Rearrange loop: append first, check after | Simplest possible change, 2 lines |

## Patterns to Follow
- Keep `selected` list always having at least 1 chunk (current behavior preserved)
- The `if total_chars >= limit: break` idiom is clean and Pythonic
- Use `_make_chunk` helper from existing tests for test fixtures

## Anti-Patterns to Avoid
- **Don't add a separate "one more chunk" logic**: Rearranging the loop is cleaner than appending after the loop
- **Don't change the constant**: 2000 chars is the right target; inclusive just means the actual output may be slightly over

## Dependencies Identified

None. No new packages needed.

## Risks
- **Slightly larger intros**: Intros may exceed 2000 chars by 1 chunk. This is explicitly desired — the LLM prompt can handle it
- **No risk to other callers**: `_extract_chapter_intros` is only called from `summarize_document()`

## Ready for Planning
- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
