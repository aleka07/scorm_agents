---
phase: 1
plan: 1
wave: 1
completed: true
---

# Plan 1.1 Summary: Heading Prepend + Chunk Size Fix

## What Was Done
1. **Heading prepend in `_fetch_result()`**: Remote chunks from Docling Serve now have heading hierarchy prepended (`" > ".join(headings) + "\n\n" + text`), matching the local chunker's `contextualize()` output.
2. **`chunk_max_tokens` reduced**: `config.py` default changed from 2048 → 512. `chunker.py` default aligned from 1024 → 512.

## Files Modified
- `src/scorm_agents/ingestion/docling_client.py` — heading prepend in `_fetch_result()`
- `src/scorm_agents/config.py` — `chunk_max_tokens: int = 512`
- `src/scorm_agents/ingestion/chunker.py` — `max_tokens: int = 512`

## Verification
- Import check: `DoclingServeClient` imports OK
- Config assertion: `get_settings().chunk_max_tokens == 512` ✅
- Commit: `f7e1cb1`
