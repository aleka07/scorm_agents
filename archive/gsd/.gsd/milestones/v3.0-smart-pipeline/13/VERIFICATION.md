---
phase: 13
verified_at: 2026-03-16T23:12:00+05:00
verdict: FAIL
---

# Phase 13 Verification Report

## Summary
Phase 13 code changes (assessment grounding, heading context, per-lesson routing, cache clear) were implemented correctly, but **two bugs were masked by mock tests**.

## Must-Haves

### ❌ `get_document_toc` returns usable TOC
**Status:** FAIL → FIXED
**Reason:** `native_toc` is empty `[]` for `digital_twin_book.pdf` — Docling found zero structural headings in this PDF. The fallback code only checked for a legacy `toc` key (which doesn't exist), returning "No TOC available." instead of falling back to the `chapters` map.
**Expected:** Return list of chapter titles the agent can use
**Actual (before fix):** "No TOC available."
**Fix:** Added third fallback in `get_document_toc` — when both `native_toc` and `toc` are empty, list chapter titles from the `chapters` map.

### ❌ `get_chapter_text` works in live agent runs
**Status:** FAIL → FIXED
**Reason:** The tool itself works correctly when given the right chapter title (e.g. "Part 1"). But because `get_document_toc` returned "No TOC available", the LLM agent hallucinated a chapter title ("Введение: Концепция цифрового двойника и его роль в промышленном лидерстве") — which doesn't match any real chapter name.
**Expected:** Agent finds correct chapter title from TOC, passes it to `get_chapter_text`
**Actual (before fix):** "No chapters available for document 'digital_twin_book'."
**Fix:** (1) The TOC fix above solves the root cause. (2) Added fuzzy substring matching in `get_chapter_text` for resilience.

### ✅ Assessment grounding (source_chunks removed from prompt)
**Status:** PASS
**Evidence:** Code review confirmed in prior execution.

### ✅ Heading context in chunks
**Status:** PASS
**Evidence:** Code review confirmed in prior execution.

### ✅ Per-lesson doc_id routing
**Status:** PASS
**Evidence:** Code review confirmed in prior execution.

### ✅ Docling Serve cache clear
**Status:** PASS
**Evidence:** Code review confirmed in prior execution.

## Evidence (After Fix)

```
============================================================
TEST 1: get_document_toc should return chapter titles
PASS: got 25 chapter entries
First 3 lines:
- Part 1
- Part 2
- Part 3

============================================================
TEST 2: get_chapter_text with exact title 'Part 1'
PASS: got 8017 chars

============================================================
TEST 3: get_chapter_text with fuzzy title 'part 1' (lowercase)
PASS: got 8017 chars

============================================================
TEST 4: get_chapter_text with wrong title should list available
Result: Chapter 'Введение: Концепция цифрового двойника' not found...
Available chapters: "Part 1", "Part 2", ...
PASS: handled gracefully

============================================================
TEST 5: get_document_summary works
PASS: got 2594 chars

============================================================
TEST 6: list_documents works
PASS

============================================================
ALL TESTS PASSED ✅
```

Full regression: **46 passed, 1 pre-existing e2e failure** — zero new failures.

## Root Cause Analysis

The issue was **not in Phase 13 code** — it's in the Phase 12 tool fallback logic. When Docling can't extract structural headings from a PDF (no `section_header` items in the DoclingDocument), `native_toc` is an empty list. The tool had no fallback to the `chapters` map, which does exist (from sentence-boundary splitting).

## Gap Closure Applied

| File | Change |
|------|--------|
| `architect/tools.py` | `get_document_toc`: added chapters-map fallback when both `native_toc` and `toc` are empty |
| `architect/tools.py` | `get_chapter_text`: added fuzzy substring matching for chapter titles |

## Verdict
**FIXED** — Both tools now work against real data. Service restarted.
