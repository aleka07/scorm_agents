---
phase: 7
level: 2
researched_at: 2026-03-12
---

# Phase 7 Research — Event Loop Blocking & Pipeline UX

## Questions Investigated

1. How does `convert_document()` block the asyncio event loop, and what is the best pattern to fix it?
2. Is it safe to run Docling's `DocumentConverter.convert()` in a thread via `asyncio.to_thread()`?
3. Should `chunk_document()` also be offloaded to a thread?
4. Where should the immediate progress message be sent before ingestion starts?
5. What is the correct pattern for handling stale Telegram callback queries?
6. How should Docling's noisy INFO logs be suppressed in the bot process?

## Findings

### 1. Event Loop Blocking Root Cause

**File**: `src/scorm_agents/ingestion/pipeline.py` (line 98)  
**Call**: `result = convert_document(converter, file_path)` — runs synchronously inside async `ingest_documents()`.

Docling's `DocumentConverter.convert()` is a **synchronous, CPU-bound** function that takes ~50 seconds per document for complex PDFs. Since `ingest_documents()` is an `async` function called from the bot's queue worker (which shares the asyncio event loop with aiogram), this blocks **all** bot operations:
- No messages processed
- No callback queries answered
- Telegram marks pending callbacks as "too old" (30s timeout)

**Impact**: Complete bot freeze for all users during document conversion.

**Sources:**
- `converter.py:49-60` — `convert_document()` is a thin wrapper around `converter.convert(str(file_path))`
- `pipeline.py:88-98` — sequential for-loop over documents, calling `convert_document()` directly
- `pipeline_runner.py:259` — `await ingest_documents(...)` called from queue worker on the event loop
- Docling docs — `DocumentConverter.convert()` is inherently synchronous, no async variant exists

**Recommendation**: Wrap in `asyncio.to_thread()` to run in a separate thread, unblocking the event loop.

---

### 2. Thread Safety of `asyncio.to_thread()`

`asyncio.to_thread()` runs a synchronous function in a `ThreadPoolExecutor`. Key considerations:

- **Docling `DocumentConverter`**: Created once per `ingest_documents()` call (`create_converter()`). Only one pipeline runs at a time (enforced by the sequential `JobQueue`). No shared mutable state between iterations — **thread-safe** in our usage.
- **`chunk_document()`**: Uses `HybridChunker` (also from Docling), creates a new `HybridChunker` instance per call. No shared state — **thread-safe**.
- **GIL**: `asyncio.to_thread()` releases the GIL during I/O, allowing the event loop to process messages. Docling uses native extensions (PDF parsing) that release the GIL during heavy computation.
- **Thread pool**: Python's default `ThreadPoolExecutor` has `min(32, os.cpu_count() + 4)` workers. Since only one pipeline runs at a time, only 1 thread is used for conversion.

**Docling's `OMP_NUM_THREADS`**: Controls internal CPU thread usage (default: 4). This is separate from `asyncio.to_thread()` — Docling's internal threads handle parallelism within a single document conversion.

**Recommendation**: Safe to use `asyncio.to_thread()`. Wrap the entire convert-then-chunk block per document, not individual calls (avoids thread pool overhead).

---

### 3. `chunk_document()` Threading Decision

`chunk_document()` runs `HybridChunker.chunk()` which tokenizes text. For a typical document, this takes < 1 second. However, since it runs immediately after `convert_document()` in the same loop iteration, and both are synchronous:

**Recommendation**: Bundle `convert_document()` + `chunk_document()` into a single `asyncio.to_thread()` call per document. This:
- Avoids 2 separate thread dispatches per document
- Keeps the event loop free during both operations
- Simplifies the code — one helper function offloaded per document

---

### 4. Immediate Progress Message

**Current behavior**: `TelegramReporter` creates its first status message when `ingest_documents()` calls `tracker.start()`. But by this point, the event loop is about to be blocked by the first `convert_document()` call. The user sees the "upload done" message and then... nothing for 50+ seconds.

**Fix location**: `pipeline_runner.py:257` — before `await ingest_documents(...)`.

**Recommendation**: Send an explicit "⏳ Подготовка документов..." message via `TelegramReporter` **before** calling `ingest_documents()`. This gives visual feedback that the pipeline has started. After the `to_thread` fix, progress updates will flow normally since the event loop stays responsive.

---

### 5. Stale Callback Query Handling

**Problem**: When the bot freezes for 50s during document conversion, any callback query (button press) that was pending gets a 30-second timeout from Telegram. When the bot finally tries `callback.answer()`, Telegram rejects it with:
```
TelegramBadRequest: query is too old and response timeout expired
```

**Current pattern in upload.py**: `callback.answer()` is called at the end of handlers with no error handling for stale queries. Same pattern exists in `commands.py` and `admin.py`.

**Fix**: Wrap `callback.answer()` calls in `try/except TelegramBadRequest` blocks that suppress the "query is too old" error. The existing `TelegramBadRequest` import is already present in `upload.py`.

**Important nuance**: After the `asyncio.to_thread()` fix, this issue will be **greatly reduced** (event loop stays responsive). However, edge cases remain:
- Very slow file downloads from Telegram
- Brief blocking from other synchronous operations
- Network latency spikes

So the `try/except` is still worth adding as **defense in depth**.

**Recommendation**: Create a utility function `safe_callback_answer()` that wraps the common pattern, and use it in all handlers.

---

### 6. Docling Log Suppression

**Current state**:
- `cli.py` (lines 52-61): Suppresses `docling.pipeline`, `rapidocr_onnxruntime`, `rapidocr`, `asyncio`, `httpx`, `httpcore` → `ERROR` level
- `bot/main.py`: **No log suppression** — all Docling INFO/WARNING logs flood stderr

Docling logs copiously at INFO level:
- OCR pipeline status (even when OCR is disabled)
- Conversion internals
- `rapidocr_onnxruntime` warnings about empty results

**Recommendation**: Add the same log suppression block from `cli.py` into `bot/main.py` at startup, immediately after `logging.basicConfig()`.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Threading approach | `asyncio.to_thread()` | Standard library, no new deps, minimal code change, well-supported |
| Granularity | Per-document (convert+chunk together) | Avoids multiple thread dispatches, keeps related processing together |
| Stale callback handling | `try/except` wrapper utility | Defense in depth — primary fix is `to_thread`, but edge cases remain |
| Log suppression | Copy cli.py pattern to main.py | Consistent behavior between CLI and bot, reduces noise |
| Progress message | Before `ingest_documents()` call | Gives immediate visual feedback, uses existing TelegramReporter |

## Patterns to Follow

- `asyncio.to_thread(fn, *args)` for CPU-bound sync functions in async context
- Extract helper function for the blocking work: `def _convert_and_chunk(converter, file_path, settings) -> tuple[ConversionResult, list[DocumentChunk]]`
- Utility function for safe callback answering: `async def safe_callback_answer(callback, text="")`
- Keep the per-doc progress tracking (`tracker.update(f"📄 Converting: {doc_name}")`) — move it **before** the `to_thread` call so it fires synchronously

## Anti-Patterns to Avoid

- **Don't use `run_in_executor()` directly**: `asyncio.to_thread()` is simpler and handles `contextvars` correctly (Python 3.9+)
- **Don't create a ProcessPoolExecutor**: Docling's `DocumentConverter` isn't picklable; process pools add complexity and IPC overhead
- **Don't make `convert_document()` itself async**: It wraps a fundamentally synchronous library; `async def` with no `await` is misleading
- **Don't suppress all logs globally**: Only suppress known noisy loggers by name

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| asyncio | stdlib | `asyncio.to_thread()` — Python 3.9+ (we're on 3.12) |
| aiogram | existing | `TelegramBadRequest` exception for stale callback handling |

No new dependencies required.

## Risks

- **Thread pool exhaustion**: Mitigated — only 1 pipeline runs at a time (sequential queue), so at most 1 thread is used for conversion
- **Progress callback from thread**: `tracker.update()` inside `to_thread` would call `reporter.__call__()` which uses `asyncio.create_task()` — **this won't work from a non-event-loop thread**. Fix: emit progress updates before/after `to_thread`, not inside it
- **Docling model loading**: First `convert_document()` call loads ML models (slow, one-time). This is also CPU-bound and benefits from `to_thread()`

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
- [x] Thread safety verified
- [x] Risk: progress-from-thread identified and mitigation planned
