---
phase: 03-small-document-handling
plan: 01
subsystem: ingestion
tags: [config, small-doc, chunking, detection, pydantic]

# Dependency graph
requires:
  - phase: 02-terminology-anglicism-removal
    provides: "Localized rendering infrastructure and terminology system"
provides:
  - Settings fields for small document handling configuration
  - detect_document_size() function for hybrid page/word detection
  - select_chunking_strategy() function for auto/always/never modes
  - Environment variable documentation
affects: [03-02, 03-03, 03-04]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Literal type hints for configuration enums"
    - "Hybrid detection algorithm with fallback methods"
    - "Settings-driven chunking strategy selection"

key-files:
  created: []
  modified:
    - src/scorm_agents/config.py
    - src/scorm_agents/ingestion/pipeline.py
    - .env.example

key-decisions:
  - "Use OR condition for small document detection (page count OR word count) - satisfies D-05"
  - "Literal type for complete_preservation_mode enables static type checking"
  - "Functions return tuples for easy destructuring in pipeline code"

patterns-established:
  - "Settings class as single source of truth for all configuration"
  - "Detection functions take Settings parameter for dependency injection"
  - "Strategy selection separates configuration from execution logic"

requirements-completed:
  - CONT-04
  - CONT-05
  - CONT-01

# Metrics
duration: 15 min
completed: 2026-03-31
---

# Phase 03 Plan 01: Configuration and Detection Infrastructure Summary

**Configuration infrastructure for small document handling with hybrid detection algorithm and configurable preservation modes.**

## Performance

- **Duration:** 15 min
- **Started:** 2026-03-31T00:00:00Z
- **Completed:** 2026-03-31T00:15:00Z
- **Tasks:** 3 completed
- **Files modified:** 3

## Accomplishments

- Extended Settings class with 4 new configuration fields for complete preservation mode
- Implemented hybrid document size detection supporting both page count and word count
- Created chunking strategy selection supporting auto/always/never preservation modes
- Documented all new environment variables in .env.example with usage explanations

## Task Commits

Each task was committed atomically:

1. **Task 1: Add small document settings to config.py** - `d181eba` (feat)
   - Added `from typing import Literal` import
   - Added `complete_preservation_mode: Literal["auto", "always", "never"] = "auto"`
   - Added `small_doc_page_threshold: int = 20`
   - Added `small_doc_word_threshold: int = 10000`
   - Added `small_doc_chunk_tokens: int = 1000`

2. **Task 2: Add detection and strategy functions to pipeline.py** - `14cce00` (feat)
   - Implemented `detect_document_size()` with hybrid detection
   - Page count extracted from Docling result metadata
   - Word count calculated from extracted text as fallback
   - Returns `(is_small, method, metadata)` tuple
   - Implemented `select_chunking_strategy()` for mode-based selection
   - Returns `(max_tokens, merge_peers, use_heading_filter)` tuple

3. **Task 3: Update .env.example with new variables** - `cbfe4ec` (docs)
   - Added SCORM_COMPLETE_PRESERVATION_MODE with mode explanations
   - Added SCORM_SMALL_DOC_PAGE_THRESHOLD documentation
   - Added SCORM_SMALL_DOC_WORD_THRESHOLD documentation
   - Added SCORM_SMALL_DOC_CHUNK_TOKENS documentation

**Plan metadata:** `cbfe4ec` (docs: complete plan)

## Files Created/Modified

- `src/scorm_agents/config.py` - Added 4 new Settings fields with Literal type hints
- `src/scorm_agents/ingestion/pipeline.py` - Added `detect_document_size()` and `select_chunking_strategy()` functions
- `.env.example` - Documented all 4 new environment variables with SCORM_ prefix

## Decisions Made

1. **Literal type for complete_preservation_mode** - Using `Literal["auto", "always", "never"]` enables IDE autocomplete and type checking, catching invalid mode values at static analysis time.

2. **OR condition for small document detection (D-05)** - Document is classified as "small" if EITHER page count < 20 OR word count < 10000. This maximizes the chance of preserving important small documents even when page count metadata is unavailable.

3. **Function return tuples** - Both functions return tuples for destructuring: `detect_document_size()` returns `(is_small, method, metadata)` and `select_chunking_strategy()` returns `(max_tokens, merge_peers, use_heading_filter)`. This allows clean integration into pipeline code without intermediate variables.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - all changes applied cleanly without conflicts.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Configuration infrastructure is ready for integration into ingestion pipeline
- Detection functions are importable and ready for use in document processing
- Next step (Plan 03-02) will integrate these functions into the chunking pipeline
- Settings can be overridden via environment variables per existing patterns

---
*Phase: 03-small-document-handling*
*Completed: 2026-03-31*
