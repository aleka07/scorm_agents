---
phase: 03-small-document-handling
plan: 02
subsystem: ingestion
tags: [chunking, detection, pipeline, chromadb, metadata]

# Dependency graph
requires:
  - phase: 03-01
    provides: "detect_document_size() and select_chunking_strategy() functions, Settings configuration"
provides:
  - IngestionResult extended with small_doc_detection metadata
  - Detection integrated in both remote and local conversion paths
  - Dynamic re-chunking for small documents with preservation parameters
  - Heading classification bypass for preservation mode
  - Per-document chunking strategy tracking in ChromaDB metadata
  - Detection decision logging at INFO level
affects: [03-03, 03-04]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Per-document strategy tracking with dictionaries"
    - "Tuple unpacking for 6-element doc_extractions"
    - "ChromaDB metadata enrichment with processing strategy"

key-files:
  created: []
  modified:
    - src/scorm_agents/ingestion/pipeline.py

key-decisions:
  - "Re-chunking approach for remote path: detect after initial conversion, re-chunk locally if small"
  - "6-element doc_extractions tuple: (doc_name, toc_entries, chapters, chunks, is_small, use_heading_filter)"
  - "Metadata tracking enables debugging and audit trail of processing decisions"

patterns-established:
  - "Pipeline state tracking: doc_chunking_strategies and doc_detection_results dicts"
  - "Conditional re-chunking: only when strategy differs from default"
  - "Logging at INFO level for detection decisions per D-16"

requirements-completed:
  - CONT-01
  - CONT-02
  - CONT-03
  - CONT-06

# Metrics
duration: 1min
completed: 2026-03-31T10:26:53Z
---

# Phase 03 Plan 02: Pipeline and Chunker Integration Summary

**Pipeline integration with dynamic detection, re-chunking for small documents, strategy metadata tracking in ChromaDB, and heading filter bypass for preservation mode.**

## Performance

- **Duration:** 1 min
- **Started:** 2026-03-31T10:25:05Z
- **Completed:** 2026-03-31T10:26:53Z
- **Tasks:** 5 completed
- **Files modified:** 1

## Accomplishments

- Extended IngestionResult dataclass with small_doc_detection metadata field (backward compatible default_factory=dict)
- Integrated detection into BOTH remote (GPU) and local (CPU) conversion paths
- Implemented conditional re-chunking when small documents are detected
- Bypass heading classification for documents in complete preservation mode
- Added chunking_strategy and detected_as_small fields to ChromaDB metadata per chunk
- Added INFO level logging for all detection decisions per D-16

## Task Commits

Each task was committed atomically:

1. **Task 1: Extend IngestionResult** - `a5d8b52` (feat)
   - Added field import from dataclasses
   - Added small_doc_detection: dict = field(default_factory=dict)

2. **Task 2: Integrate detection into paths** - `c1c9e0e` (feat)
   - Added tracking dictionaries for strategies and detection results
   - Remote path: detect and re-chunk if needed
   - Local path: detect and re-chunk if needed
   - Detection logged at INFO level

3. **Task 3: Bypass heading classification** - `c9fa4a2` (feat)
   - Updated loop to unpack 6-element tuple
   - Skip classification when use_heading_filter is False
   - Preserve all 6 values when updating doc_extractions

4. **Task 4: ChromaDB metadata** - `dda879f` (feat)
   - Added chunking_strategy per chunk
   - Added detected_as_small boolean
   - Enables debugging of processing decisions

5. **Task 5: Return detection metadata** - `929389e` (feat)
   - Early return includes empty small_doc_detection
   - Final return builds detection dict from results
   - Updated summary_tasks unpacking

**Plan metadata:** pending (this commit)

## Files Created/Modified

- `src/scorm_agents/ingestion/pipeline.py` - All 5 tasks integrated:
  - IngestionResult extended with small_doc_detection field
  - Detection integrated in remote (lines 366-403) and local (lines 460-502) paths
  - Re-chunking logic for small documents (lines 375-384, 469-477)
  - Heading classification bypass (lines 551-558)
  - ChromaDB metadata enrichment (lines 608-609)
  - Return statements updated (lines 300, 648-660)

## Decisions Made

1. **Re-chunking approach for remote path** - Since Docling Serve uses standard parameters initially, we detect after conversion and re-chunk locally with preservation parameters if needed. This avoids needing a separate detection call to the remote service.

2. **6-element doc_extractions tuple** - Extended from 4 to 6 elements to carry is_small and use_heading_filter through the pipeline. This enables the heading classification bypass and preserves detection info for metadata.

3. **Per-document strategy tracking** - Using dictionaries (doc_chunking_strategies, doc_detection_results) keyed by doc_id enables tracking for metadata enrichment and result building without complex state management.

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None - all changes applied cleanly.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Pipeline integration complete - detection automatically applied to all new documents
- Chunker dynamically adjusts parameters based on detection results
- Strategy metadata is stored in ChromaDB for debugging
- Ready for Plan 03-03: Preservation Mode Integration
- All requirements CONT-01, CONT-02, CONT-03, CONT-06 satisfied

---
*Phase: 03-small-document-handling*
*Completed: 2026-03-31*
