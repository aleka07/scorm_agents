---
phase: 5
level: 3
researched_at: 2026-03-20
---

# Phase 5 Research — Writer Pipeline + Retrieval Quality Fixes

## Questions Investigated

1. How exactly does `step2_search.py` format the Instruct prefix, and how does `embeddings.py` currently deviate?
2. What Docling Serve parameters does `step1_ingest.py` pass that `docling_client.py` omits?
3. What retry logic is needed for Docling Docker restarts (every ~30 min)?
4. How should chunk saving to `data/chunks/` be implemented?
5. How to replace the ReAct Writer with a deterministic 3-step pipeline using existing `_generate_queries()` and `_retrieve_and_rerank()`?
6. What tests need to be updated or removed when `writer/tools.py` is deleted?

## Findings

### 1. Instruct Prefix for Query Embeddings (5.2a — ADR-054)

**Current state in `embeddings.py`** (L26-30):
```python
return OpenAIEmbeddings(
    model=settings.embedding_model,
    base_url=settings.embedding_base_url,
    api_key=settings.embedding_api_key,
)
```
No special handling for queries vs documents. LangChain's `OpenAIEmbeddings.embed_query()` internally just calls `embed_documents([text])[0]` — **no prefix is added**.

**Correct format from `step2_search.py`** (L25, L33):
```python
EMBED_TASK = "Given a user question, retrieve relevant document passages that answer it"
formatted = f"Instruct: {EMBED_TASK}\nQuery:{query}"
```

**Additional bug in `writer/agent.py`** (L132):
```python
query_embeddings = await embeddings_client.aembed_documents(queries)
```
Uses `aembed_documents()` directly for **queries** — even if we fix `embed_query()`, this code bypasses it.

**Recommendation**: Override `embed_query()` / `aembed_query()` in a custom wrapper class, OR create a helper function that formats queries with the prefix and uses `aembed_documents()`. The latter is simpler given the existing code pattern.

**Implementation**: Add `QUERY_INSTRUCT_PREFIX` constant in `embeddings.py`. Create an `embed_queries()` async helper that prepends the prefix and calls `aembed_documents()`. Update `_retrieve_and_rerank()` to use it.

### 2. Docling Serve Parameter Alignment (5.2b — ADR-055)

**`step1_ingest.py` sends** (L70-78):
```python
data={
    "convert_pipeline": "standard",
    "convert_image_export_mode": "placeholder",
    "convert_do_ocr": "true",
    "convert_table_mode": "accurate",
    "convert_do_picture_description": "true",
    "chunking_tokenizer": "Qwen/Qwen3-Embedding-0.6B",
    "chunking_max_tokens": "512",
    "chunking_merge_peers": "true",
}
```

**`docling_client.py._submit_task()` currently sends** (L101-105):
```python
data={
    "include_converted_doc": "true",
    "chunking_max_tokens": str(max_tokens),
    "chunking_merge_peers": str(merge_peers).lower(),
}
```

**Missing from pipeline**:
| Parameter | Value | Purpose |
|-----------|-------|---------|
| `convert_pipeline` | `standard` | Standard parsing pipeline |
| `convert_image_export_mode` | `placeholder` | Don't dump raw images |
| `convert_do_ocr` | `true` | GPU-accelerated OCR |
| `convert_table_mode` | `accurate` | Transformer-based table detection |
| `convert_do_picture_description` | `true` | VLM generates text for pictures |
| `chunking_tokenizer` | `Qwen/Qwen3-Embedding-0.6B` | Correct tokenizer vocab |

**Note**: `chunking_max_tokens` is configurable via `settings.chunk_max_tokens` (default 512). The pipeline currently defaults to 2048 in the function signature, but settings override to 512 (`config.py` L45). Need to verify call site passes settings value.

**Implementation**: Add all 5 missing params to `_submit_task()`. The `chunking_tokenizer` should match `Qwen/Qwen3-Embedding-0.6B` (same vocab as 8B, lighter for server-side tokenization).

### 3. Docling Retry Logic (5.2c — ADR-056)

**Current state**: `DoclingServeClient` has zero retry logic. `health_check()` catches all exceptions but returns `False` (no retry). `convert_and_chunk()` does `_submit_task → _poll_until_done → _fetch_result` with no retry on any step.

**Docker restart behavior**: Container restarts every ~30 min. During restart, `httpx.ConnectError` and `httpx.ReadTimeout` occur. Restart takes ~10-30 seconds.

**ADR-056 spec**:
- `convert_and_chunk()`: 3 attempts, 30s delay between retries
- `health_check()`: 3 attempts, 10s delay between retries
- Catch: `httpx.ConnectError`, `httpx.ReadTimeout`, `DoclingServeError`
- New config settings: `docling_max_retries=3`, `docling_retry_delay=30.0`

**Implementation**: Add retry loop in `convert_and_chunk()` wrapping the entire 3-step flow (submit + poll + fetch). For `health_check()`, add retry loop inside the method. Config settings added to `Settings` class.

### 4. Chunk Saving (5.2d)

**Reference from `step1_ingest.py`** (L121-131):
```python
def save_chunks(chunks, pdf_path):
    os.makedirs(CHUNKS_DIR, exist_ok=True)
    basename = os.path.splitext(os.path.basename(pdf_path))[0]
    chunks_file = os.path.join(CHUNKS_DIR, f"{basename}_chunks.json")
    with open(chunks_file, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    return chunks_file
```

**Implementation**: After `convert_and_chunk()` returns chunks, serialize them as JSON to `data/chunks/{doc_id}_chunks.json`. Each chunk entry includes `text`, `headings`, `chunk_index`. This goes in `pipeline.py` (ingestion pipeline), not the client.

### 5. Writer Pipeline — ReAct → Deterministic (5.2e — ADR-057)

**Current flow** (`write_lesson()` L227-312):
1. Create LLM
2. Create 3 tools via `create_writer_tools()`
3. Build `create_react_agent()` with tools + system prompt
4. Invoke agent with recursion_limit
5. Handle `GraphRecursionError` fallback
6. Extract final AI message

**Existing helpers already in `agent.py`**:
- `_generate_queries()` (L63-109): LLM generates 3-5 search queries → JSON parse → fallback
- `_retrieve_and_rerank()` (L112-224): Multi-query embedding → ChromaDB → dedup → cosine/reranker ranking

Both are **completely unused** by the ReAct agent — the agent uses its own `search_chunks` tool instead.

**New deterministic flow** (ADR-057):
1. `_generate_queries(settings, lesson_title, objectives, ...)` → 3-5 queries
2. `_retrieve_and_rerank(settings, queries, lesson_title, doc_ids)` → top-N formatted chunks
3. `llm.ainvoke(generation_prompt + chunks)` → lesson content

**Result**: Exactly 2 LLM calls per lesson (query generation + content writing) instead of 5-15 unpredictable ReAct calls.

**Imports to remove**: `GraphRecursionError`, `create_react_agent`, `create_writer_tools`
**Constants to remove**: `WRITER_SYSTEM_PROMPT` (ReAct-specific instructions)
**New constant**: Generation system prompt (content writing instructions only)

### 6. Config & Test Cleanup (5.2f)

**Files to delete**:
- `src/scorm_agents/writer/tools.py` — all 3 tools only used by ReAct agent

**Settings to remove from `config.py`**:
- `writer_recursion_limit` (L72) — no more ReAct agent
- `writer_max_chapters_per_doc` (L73) — no more chapter tools

**Tests that will break when `writer/tools.py` is deleted** (from `test_phase7_agentic_retrieval.py`):
- `TestWriterToolsCreation` (L205-219): imports `create_writer_tools` — DELETE
- `TestWriterChapterDedup` (L226-288): imports `create_writer_tools` — DELETE
- `TestWriterChapterLimit` (L295-340): imports `create_writer_tools` — DELETE
- `TestWriteLessonReAct` (L347-383): mocks `create_react_agent` — DELETE

**Tests that remain valid**:
- `TestArchitectConfig` — needs update: remove `writer_recursion_limit`/`writer_max_chapters_per_doc` assertions
- `TestArchitectPrompt`, `TestArchitectToolDocstrings`, `TestArchitectChapterLimit`, `TestArchitectRecursionLimit` — keep as-is

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Instruct prefix approach | `embed_queries()` helper using `aembed_documents()` | Simpler than subclassing `OpenAIEmbeddings`; explicit about when prefix is applied |
| Docling params location | Hardcoded in `_submit_task()` | These are API-specific constants, not user-configurable |
| Retry implementation | Wrapper loop in `convert_and_chunk()` | Single retry point covers all 3 steps |
| Chunk saving location | `pipeline.py` after convert | Keep client focused on HTTP, pipeline handles persistence |
| Writer pipeline | Replace ReAct with 3-step in `write_lesson()` | Re-uses existing tested helpers; 2 LLM calls vs 5-15 |
| Test strategy | Delete 4 writer-tool tests, update 1 config test, add 3 new tests | New tests: instruct-prefix, docling-retry, writer-pipeline |

## Patterns to Follow

- **`_generate_queries()` and `_retrieve_and_rerank()` are proven**: Already in `agent.py`, tested indirectly through integration. Re-use them as-is, only fix the embedding call in `_retrieve_and_rerank()` to use the new `embed_queries()`.
- **ADR-055 params match `step1_ingest.py` exactly**: Don't deviate from the proven configuration.
- **Retry pattern from `scorm_agents.errors.retry_async`**: Already exists in the codebase, used by `_generate_queries()`. Consider using it for Docling retry too if it fits (currently wraps coroutines with `max_retries` + `backoff`).

## Anti-Patterns to Avoid

- **Don't subclass `OpenAIEmbeddings`**: It's fragile — LangChain's internal API changes between versions. A simple wrapper function is safer.
- **Don't add retry inside `_poll_until_done()`**: Polling already handles in-progress states. Retry should be at the `convert_and_chunk()` level for connection failures.
- **Don't keep `WRITER_SYSTEM_PROMPT`**: It contains ReAct-specific instructions (tool usage workflow). The new pipeline needs a content-generation-only prompt.

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| `langchain-openai` | existing | `OpenAIEmbeddings` (no new dep) |
| `httpx` | existing | Docling client (no new dep) |
| `langgraph` | existing | `create_react_agent` removed from writer, still used by architect |

No new dependencies required.

## Risks

- **Instruct prefix format mismatch**: The exact format (`Instruct: {task}\nQuery:{query}`) must match what the vLLM server expects. Verified against `step2_search.py` which is confirmed working. **Mitigation**: Unit test that checks the formatted string.
- **Docling param names**: Docling Serve API may have changed param names between versions. **Mitigation**: The params match `step1_ingest.py` which was tested against the same Docling Serve 1.14.3 instance.
- **Writer quality regression**: Deterministic pipeline may produce different quality than ReAct for edge cases. **Mitigation**: The ReAct agent's tool calls are unpredictable and often hit recursion limits; deterministic pipeline should be more reliable, not less.
- **Test breakage in CI**: Deleting `writer/tools.py` breaks 4+ tests. **Mitigation**: Delete the tests in the same commit.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
- [x] Risks documented
- [x] Affected tests cataloged
