---
phase: 16
plan: 1
wave: 1
---

# Plan 16.1: Docling Serve Async Client + Pipeline Integration

## Objective
Replace the local Docling Python library's `_convert_and_chunk_sync()` (CPU-bound, runs in `asyncio.to_thread()`) with an async HTTP client that calls the GPU-accelerated Docling Serve API. The async endpoint flow (`POST /async` → poll → `GET /result`) bypasses the 120s sync timeout and provides dramatically faster conversion with GPU OCR.

## Context
- .gsd/SPEC.md
- .gsd/research/phase16-docling-serve-api-test.md
- src/scorm_agents/config.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/converter.py
- src/scorm_agents/ingestion/chunker.py
- src/scorm_agents/ingestion/__init__.py
- deploy/scorm-agents.env.example

## Tasks

<task type="auto">
  <name>Add DOCLING_SERVE_URL to Settings + .env</name>
  <files>
    src/scorm_agents/config.py
    deploy/scorm-agents.env.example
  </files>
  <action>
    1. In `config.py` — add to the `Settings` class:
       ```python
       # Docling Serve (GPU-accelerated, optional)
       docling_serve_url: str = ""  # empty = use local Docling
       ```
       Empty string default means local fallback by default.
    
    2. In `deploy/scorm-agents.env.example` — add section:
       ```
       # ── Docling Serve (GPU-accelerated conversion) ──────────────────────
       SCORM_DOCLING_SERVE_URL=http://192.168.0.196:5001
       ```
  </action>
  <verify>python -c "from scorm_agents.config import Settings; s = Settings(); print(s.docling_serve_url)"</verify>
  <done>Settings loads `docling_serve_url` field; empty string by default</done>
</task>

<task type="auto">
  <name>Create docling_client.py — async HTTP client for Docling Serve</name>
  <files>
    src/scorm_agents/ingestion/docling_client.py [NEW]
    src/scorm_agents/ingestion/__init__.py
  </files>
  <action>
    Create `docling_client.py` with:
    
    1. `DoclingServeClient` class:
       - Constructor takes `base_url: str` and `timeout: float = 600.0`
       - Uses `httpx.AsyncClient` for all HTTP calls
       - Implements async context manager (`__aenter__`, `__aexit__`)
    
    2. `async def health_check(self) -> bool`:
       - `GET /health`
       - Returns `True` if status == "ok", `False` on any error
    
    3. `async def convert_and_chunk(self, file_path: Path, max_tokens: int, merge_peers: bool) -> list[DocumentChunk]`:
       - `POST /v1/chunk/hybrid/file/async` with multipart form-data:
         - `files`: the file
         - `include_converted_doc`: `false`
         - `convert_from_formats`: `pdf,docx,pptx`
         - `chunking_tokenizer`: `Qwen/Qwen3-Embedding-8B`
         - `chunking_max_tokens`: from parameter
         - `chunking_merge_peers`: from parameter
       - Returns `task_id`
       - Polls `GET /v1/status/poll/{task_id}?wait=30` until `task_status == "success"` (or "failure" → raise)
       - Fetches `GET /v1/result/{task_id}` → parse JSON
       - Maps each chunk in `chunks[]` to `DocumentChunk`:
         - `text` → `text` (already contextualized with headings)
         - `Path(filename).stem` → `doc_id`
         - `filename` → `doc_name`
         - `chunk_index` → `chunk_index`
         - `headings` → `headings`
       - Returns `list[DocumentChunk]`
    
    4. Error handling:
       - `DoclingServeError(Exception)` for API errors
       - `DoclingServeTimeoutError(DoclingServeError)` for poll timeout
       - Log task_id and polling progress
    
    5. Export from `__init__.py` — add `DoclingServeClient` to `__all__`
    
    WHY async endpoint: The sync endpoint `/v1/chunk/hybrid/file` has a server-side `DOCLING_SERVE_MAX_SYNC_WAIT=120` limit that causes 504 on any PDF taking >120s. The async flow has no such limit.
    
    WHY `include_converted_doc=false`: We only need chunks, not the full DoclingDocument. Saves bandwidth (585KB vs several MB).
  </action>
  <verify>python -c "from scorm_agents.ingestion.docling_client import DoclingServeClient; print('import OK')"</verify>
  <done>DoclingServeClient importable with health_check() and convert_and_chunk() methods</done>
</task>

<task type="auto">
  <name>Update ingestion pipeline to use remote Docling Serve with local fallback</name>
  <files>
    src/scorm_agents/ingestion/pipeline.py
  </files>
  <action>
    1. Add new async function `_convert_and_chunk_remote()`:
       ```python
       async def _convert_and_chunk_remote(
           client: DoclingServeClient, file_path: Path, max_tokens: int, merge_peers: bool
       ) -> list[DocumentChunk]:
           return await client.convert_and_chunk(file_path, max_tokens, merge_peers)
       ```
    
    2. Modify `ingest_documents()` — between step 2 (smart skip) and step 3 (convert):
       - If `settings.docling_serve_url` is non-empty:
         a. Create `DoclingServeClient(settings.docling_serve_url)`
         b. Call `client.health_check()`
         c. If healthy: use `_convert_and_chunk_remote()` for each file (natively async, no to_thread needed)
         d. If NOT healthy: log warning, fall back to local `_convert_and_chunk_sync()` via `asyncio.to_thread()`
       - If `settings.docling_serve_url` is empty:
         - Use existing local path (no change)
    
    3. The local path remains unchanged — `create_converter()` + `_convert_and_chunk_sync()` + `asyncio.to_thread()`
    
    4. Both paths produce `list[DocumentChunk]` — downstream code (embedding, ChromaDB, summarization) is unchanged
    
    WHY fallback: If the GPU server goes down, the pipeline still works (slowly) on local CPU. This is critical for production reliability.
    WHY no structural change to downstream: Both paths produce identical `DocumentChunk` objects. The rest of the pipeline (embed → store → summarize) doesn't know or care where chunks came from.
  </action>
  <verify>python -c "import inspect; from scorm_agents.ingestion.pipeline import ingest_documents; src = inspect.getsource(ingest_documents); assert 'docling_serve_url' in src; print('OK')"</verify>
  <done>ingest_documents() uses DoclingServeClient when DOCLING_SERVE_URL is set, falls back to local on empty string or health check failure</done>
</task>

## Success Criteria
- [ ] `SCORM_DOCLING_SERVE_URL` configurable via Settings and .env
- [ ] `DoclingServeClient` sends files to async endpoint, polls, and returns `list[DocumentChunk]`
- [ ] `ingest_documents()` uses remote client when URL set, local when empty/unhealthy
- [ ] No changes to downstream pipeline (embedding, ChromaDB, summarization)
