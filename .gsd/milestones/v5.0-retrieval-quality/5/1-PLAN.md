---
phase: 5
plan: 1
wave: 1
---

# Plan 5.1: Embedding Instruct-Prefix + Docling Fixes (5.2a, 5.2b, 5.2c)

## Objective
Fix the three critical infrastructure issues that degrade retrieval quality:
1. Add Instruct-prefix to query embeddings (ADR-054) — root cause of poor retrieval
2. Align Docling Serve parameters with proven `step1_ingest.py` config (ADR-055)
3. Add retry logic for Docling Docker restarts every ~30min (ADR-056)

## Context
- `.gsd/SPEC.md`
- `.gsd/DECISIONS.md` (ADR-054, ADR-055, ADR-056)
- `.gsd/milestones/v5.0-retrieval-quality/5/RESEARCH.md`
- `src/scorm_agents/clients/embeddings.py`
- `src/scorm_agents/ingestion/docling_client.py`
- `src/scorm_agents/config.py`
- `step1_ingest.py` (reference for correct Docling params and Instruct prefix format)

## Tasks

<task type="auto">
  <name>5.2a — Add Instruct-prefix to embed_query</name>
  <files>src/scorm_agents/clients/embeddings.py</files>
  <action>
    Add `QUERY_INSTRUCT_PREFIX` constant matching `step2_search.py` format:
    ```
    QUERY_INSTRUCT_PREFIX = "Instruct: Given a user question, retrieve relevant document passages that answer it\nQuery:"
    ```
    
    Add an async helper function `embed_queries(embeddings: OpenAIEmbeddings, queries: list[str]) -> list[list[float]]`:
    - Prepends prefix to each query: `f"{QUERY_INSTRUCT_PREFIX}{query}"`
    - Calls `embeddings.aembed_documents(formatted_queries)` (NOT `aembed_query`)
    - Returns the list of embedding vectors
    
    IMPORTANT: Do NOT subclass `OpenAIEmbeddings` — LangChain internals are fragile.
    Keep `create_embeddings()` unchanged.
  </action>
  <verify>python -c "from scorm_agents.clients.embeddings import QUERY_INSTRUCT_PREFIX, embed_queries; print('OK')"</verify>
  <done>Module exports `QUERY_INSTRUCT_PREFIX` constant and `embed_queries()` async function. The prefix matches the exact format from `step2_search.py`.</done>
</task>

<task type="auto">
  <name>5.2b — Align Docling Serve parameters</name>
  <files>src/scorm_agents/ingestion/docling_client.py</files>
  <action>
    In `DoclingServeClient._submit_task()`, add 5 missing parameters to the `data={}` dict:
    ```python
    data={
        "include_converted_doc": "true",
        "convert_pipeline": "standard",
        "convert_image_export_mode": "placeholder",
        "convert_do_ocr": "true",
        "convert_table_mode": "accurate",
        "convert_do_picture_description": "true",
        "chunking_tokenizer": "Qwen/Qwen3-Embedding-0.6B",
        "chunking_max_tokens": str(max_tokens),
        "chunking_merge_peers": str(merge_peers).lower(),
    }
    ```
    
    These match `step1_ingest.py` exactly (ADR-055). The `chunking_tokenizer` uses
    the 0.6B variant (same vocab as 8B, lighter for server-side tokenization).
    
    Do NOT make these configurable — they are API-specific constants.
  </action>
  <verify>grep -c "convert_pipeline" src/scorm_agents/ingestion/docling_client.py</verify>
  <done>All 6 Docling Serve additional parameters present in `_submit_task()`. Data dict has 9 entries total.</done>
</task>

<task type="auto">
  <name>5.2c — Docling retry with backoff</name>
  <files>
    src/scorm_agents/ingestion/docling_client.py
    src/scorm_agents/config.py
  </files>
  <action>
    **config.py**: Add 2 new settings to `Settings`:
    ```python
    docling_max_retries: int = 3
    docling_retry_delay: float = 30.0
    ```
    
    **docling_client.py**: 
    1. Add `import asyncio` at module level (currently only in `_poll_until_done`).
    2. Update `__init__` to accept and store `max_retries` and `retry_delay` params.
    3. Wrap the 3-step flow in `convert_and_chunk()` with a retry loop:
       ```python
       async def convert_and_chunk(self, file_path, max_tokens=2048, merge_peers=True):
           last_error = None
           for attempt in range(1, self._max_retries + 1):
               try:
                   task_id = await self._submit_task(...)
                   await self._poll_until_done(task_id)
                   return await self._fetch_result(task_id, file_path)
               except (httpx.ConnectError, httpx.ReadTimeout, DoclingServeError) as e:
                   last_error = e
                   if attempt < self._max_retries:
                       logger.warning("Docling attempt %d/%d failed (%s), retrying in %ds...",
                                      attempt, self._max_retries, e, self._retry_delay)
                       await asyncio.sleep(self._retry_delay)
           raise last_error
       ```
    4. Update `health_check()` with 3 attempts, 10s delay:
       ```python
       async def health_check(self):
           for attempt in range(3):
               try:
                   resp = await self._client.get("/health", timeout=10.0)
                   data = resp.json()
                   if data.get("status") == "ok":
                       return True
               except Exception:
                   if attempt < 2:
                       await asyncio.sleep(10)
           return False
       ```
    
    NOTE: Check callers of `DoclingServeClient.__init__` to pass new params from settings.
  </action>
  <verify>grep -c "retry" src/scorm_agents/ingestion/docling_client.py</verify>
  <done>`convert_and_chunk()` retries 3 times with 30s backoff on ConnectError/ReadTimeout/DoclingServeError. `health_check()` retries 3 times with 10s delay. Config settings `docling_max_retries` and `docling_retry_delay` exist.</done>
</task>

## Success Criteria
- [ ] `QUERY_INSTRUCT_PREFIX` constant matches exact format from `step2_search.py`
- [ ] `embed_queries()` prepends prefix and uses `aembed_documents()`
- [ ] Docling `_submit_task()` sends all 9 parameters
- [ ] `convert_and_chunk()` retries on connection failures  
- [ ] `health_check()` retries 3 times
- [ ] Two new config settings: `docling_max_retries`, `docling_retry_delay`
