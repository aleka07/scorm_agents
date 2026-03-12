---
phase: 7
plan: 1
wave: 1
status: complete
---

# Summary 7.1: Unblock Event Loop — asyncio.to_thread() for Docling

## What Was Done

1. **Created `_convert_and_chunk_sync()` helper** in `pipeline.py` — a synchronous function that wraps `convert_document()` + `chunk_document()` for thread execution.

2. **Wrapped in `asyncio.to_thread()`** — the for-loop in `ingest_documents()` now runs the CPU-bound Docling operations in a separate thread via `await asyncio.to_thread(_convert_and_chunk_sync, ...)`. The event loop stays responsive during document processing.

3. **Added immediate progress message** in `pipeline_runner.py` — `run_pipeline_job()` sends an INGESTION "started" event with "⏳ Подготовка документов..." before calling `ingest_documents()`. Users see instant feedback.

## Files Changed
- `src/scorm_agents/ingestion/pipeline.py` — added `_convert_and_chunk_sync`, replaced blocking calls with `asyncio.to_thread`
- `src/scorm_agents/bot/pipeline_runner.py` — added immediate ProgressEvent before ingestion

## Verification
- All existing tests pass
- Source inspection confirms `asyncio.to_thread` and `_convert_and_chunk_sync` are used
