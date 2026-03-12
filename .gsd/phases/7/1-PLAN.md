---
phase: 7
plan: 1
wave: 1
---

# Plan 7.1: Unblock Event Loop — asyncio.to_thread() for Docling

## Objective
Fix the critical event-loop blocking bug: `convert_document()` and `chunk_document()` run synchronously inside the async `ingest_documents()` function, freezing the entire bot for ~50s per document. Wrap them in `asyncio.to_thread()` so the event loop stays responsive during document processing.

## Context
- .gsd/SPEC.md
- .gsd/phases/7/RESEARCH.md
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/converter.py
- src/scorm_agents/ingestion/chunker.py

## Tasks

<task type="auto">
  <name>Create _convert_and_chunk helper and wrap in asyncio.to_thread()</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    1. Add a module-level synchronous helper function `_convert_and_chunk_sync`:
       ```python
       def _convert_and_chunk_sync(
           converter, file_path: Path, max_tokens: int, merge_peers: bool
       ) -> tuple:
           """CPU-bound: convert + chunk a single document (runs in thread)."""
           result = convert_document(converter, file_path)
           chunks = chunk_document(
               result.document,
               file_path.stem,
               file_path.name,
               max_tokens=max_tokens,
               merge_peers=merge_peers,
           )
           return result, chunks
       ```
    2. In `ingest_documents()`, replace the current blocking for-loop body (lines 93-110) with:
       ```python
       tracker.update(f"📄 Converting: {doc_name}", detail={"doc_name": doc_name})
       
       result, chunks = await asyncio.to_thread(
           _convert_and_chunk_sync,
           converter,
           file_path,
           settings.chunk_max_tokens,
           settings.chunk_merge_peers,
       )
       ```
    3. Move the progress update `tracker.update(f"📄 Converting: {doc_name}")` BEFORE the `to_thread` call (not inside the thread helper), so it fires synchronously on the event loop.
    4. Move `tracker.update(f"  → {len(chunks)} chunks")` AFTER the `await asyncio.to_thread()` call for the same reason.
    5. Do NOT modify `convert_document()` or `chunk_document()` themselves — they remain synchronous. The threading is purely at the orchestration level.
  </action>
  <verify>uv run pytest tests/test_e2e_pipeline.py tests/test_progress.py -v --no-header 2>&1 | head -40</verify>
  <done>The for-loop in `ingest_documents()` uses `await asyncio.to_thread(_convert_and_chunk_sync, ...)` instead of calling `convert_document()` and `chunk_document()` directly. No sync-blocking calls remain in the async code path.</done>
</task>

<task type="auto">
  <name>Send immediate progress message before ingestion</name>
  <files>src/scorm_agents/bot/pipeline_runner.py</files>
  <action>
    1. In `run_pipeline_job()`, BEFORE the `result = await ingest_documents(...)` call (line 259), add:
       ```python
       # Send immediate progress so user sees activity before potentially slow ingestion
       reporter(ProgressEvent(
           stage=StageType.INGESTION,
           status="started",
           message="⏳ Подготовка документов...",
       ))
       ```
    2. Import `ProgressEvent` (alias already exists as `PE` further down — use the existing import `from scorm_agents.progress import ProgressEvent`). The existing import on line 29 already imports `ProgressEvent` — verify and use it.
    
    Why: Currently the first progress message only appears when `ingest_documents()` calls `tracker.start()`. Since the event loop was blocked immediately after, the user saw nothing for 50+ seconds. With `to_thread` fix, the event loop is responsive — but this immediate message provides instant visual feedback that the pipeline has begun.
  </action>
  <verify>grep -n "ProgressEvent\|reporter(" src/scorm_agents/bot/pipeline_runner.py | head -20</verify>
  <done>`run_pipeline_job()` sends an INGESTION "started" event before calling `ingest_documents()`. User sees "⏳ Подготовка документов..." immediately upon job start.</done>
</task>

## Success Criteria
- [ ] `ingest_documents()` uses `asyncio.to_thread()` for all CPU-bound Docling operations
- [ ] No synchronous blocking calls remain in the async for-loop
- [ ] Progress message sent before ingestion starts
- [ ] All existing tests pass: `uv run pytest tests/ -v --no-header`
