---
phase: 13
level: 2
researched_at: 2026-03-16
---

# Phase 13 Research — RAG Context Isolation

## Questions Investigated

1. How does the assessment prompt currently use `source_chunks`, and what exactly needs to change? (ADR-040)
2. How do ChromaDB queries return metadata, and how should we format heading context? (ADR-041)
3. What's the minimal change to support per-lesson `source_doc_ids` end-to-end? (ADR-030/042)
4. What is the Docling Serve cache clear API, and where should we call it? (ADR-043)
5. What's required to re-ingest `digital_twin_book.pdf` with the Phase 12 pipeline? (ADR-044)

## Findings

### Task 13.0: Re-ingest `digital_twin_book.pdf`

**Current state:** `digital_twin_book.json` summary file in `data/summaries/` has old `map_reduce` format — missing `chapters` key, no `native_toc`. The `get_chapter_text` tool returns "No chapters available" because it looks for `chapters` in the summary JSON.

**Approach:** Manual one-time operation (per ADR-037):
1. Delete `data/summaries/digital_twin_book.json`
2. Delete ChromaDB data for `digital_twin_book` via `VectorStore` (delete by `doc_id` filter or full reset)
3. Re-run ingestion pipeline via CLI: `uv run python -m scorm_agents ingest input/`
4. Verify: `get_chapter_text` returns content, `summary.json` has `chapters` key

**Code touchpoints:** None — this is a data operation, not a code change. The ingestion pipeline (`ingestion/pipeline.py`) already supports the Phase 12 format with `DoclingServeClient`.

**Risk:** Docling Serve must be running. Re-ingestion takes ~2-3 minutes per 400-page document.

---

### Task 13.1: Assessment Grounding — Remove `source_chunks` from Prompt

**Current state** ([assessment/agent.py:L145-147](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/assessment/agent.py#L145-L147)):
```python
source_text = "\n\n".join(
    f"[Source {i+1}]: {chunk}" for i, chunk in enumerate(lesson_content.source_chunks)
) if lesson_content.source_chunks else "(No source chunks available)"
```

This is injected into the user prompt at L156-157:
```python
**Source Material**:
{source_text}
```

The system prompt at L141 says: "Create questions based ONLY on the provided lesson content **and source material**."

**What to change:**
1. Remove the `source_text` variable construction (L145-147)
2. Remove the `**Source Material**:` block from the user prompt (L156-157)
3. Update the system prompt to say "Create questions based ONLY on the provided lesson content" (remove "and source material")
4. Keep `source_chunks` field in `LessonContent` schema — it's still populated for audit

**Files changed:** Only `assessment/agent.py` (1 file)

**Risk:** Very low. This is removing an input, not adding one. Assessments should become more relevant since they'll only test what the lesson teaches.

---

### Task 13.2: Heading Context — Format Chunks with `[Контекст: ...]` Prefix

**Current state** ([writer/agent.py:L122-142](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/writer/agent.py#L122-L142)):
The cosine-ranked path only tracks text and distances:
```python
best_dist: dict[str, float] = {}  # text -> smallest cosine distance
```
ChromaDB `query()` returns `metadatas` only if `include=["metadatas"]` is passed. Current `VectorStore.query` does NOT pass `include` — so ChromaDB returns default `["documents"]` (no metadata).

**ChromaDB API confirmed** (from official docs):
```python
collection.query(
    query_embeddings=[...],
    n_results=50,
    include=["documents", "metadatas", "distances"],
)
```
Returns `metadatas: Optional[List[List[Metadata]]]` — same nesting as `documents`.

**What to change:**
1. Add `include` parameter to `VectorStore.query()` method signature
2. In `_retrieve_and_rerank` cosine path: request `include=["documents", "metadatas", "distances"]`
3. Track metadata alongside text during deduplication (keep best distance + its metadata)
4. Return type changes from `list[str]` to something that carries both text and headings
5. In `write_lesson`: format retrieved chunks with `[Контекст: ...]` prefix before building the prompt

**Design decision — Return type for `_retrieve_and_rerank`:**
- Option A: Return `list[tuple[str, list[str]]]` (text, headings) — simple but breaks current callers
- Option B: Return `list[str]` but format chunks inside `_retrieve_and_rerank` before returning — minimal caller changes
- Option C: Return a `list[RetrievedChunk]` dataclass

**Recommendation:** Option B. Format the `[Контекст: ...]` prefix inside `_retrieve_and_rerank` so callers (`write_lesson`, `pipeline.process_lesson`) don't need changes. The function already returns formatted text that goes directly into the prompt.

**Heading format** (per ADR-041):
```
[Контекст: Chapter Title > Section Title]
chunk text here...
```
Headings are stored as JSON array in ChromaDB metadata: `json.dumps(["Chapter Title", "Section Title"])`. Parse with `json.loads()` and join with ` > `.

**Also need to update reranker-enabled path** (if it's still used): Add `include=["metadatas"]` there too, and format chunks similarly after reranking.

**Files changed:**
- `ingestion/store.py`: Add `include` kwarg to `VectorStore.query()`
- `writer/agent.py`: Update both cosine and reranker paths to request+use metadata

**Risk:** Medium. Changes the text content of chunks sent to the Writer LLM (adds heading prefix). Need to verify this doesn't confuse the LLM or exceed token limits.

---

### Task 13.3: Per-Lesson `doc_id` Routing

**Current state:**
- `Lesson` dataclass ([architect/schema.py:L20-25](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/architect/schema.py#L20-L25)): has `title`, `objectives`, `description` — no `source_doc_ids`
- `pipeline.py:L75`: `distribute_lessons` sends global `state["doc_ids"]` to all lessons
- Architect system prompt ([architect/agent.py:L17-71](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/architect/agent.py#L17-L71)): no mention of `source_doc_ids`
- `write_lesson` and `_retrieve_and_rerank` already accept `doc_ids` parameter and use it for ChromaDB `where` filter

**What to change (end-to-end data flow):**

1. **Schema:** Add `source_doc_ids: list[str] = field(default_factory=list)` to `Lesson` dataclass
2. **Schema deserialization:** Update `_from_dict` to parse `source_doc_ids` from JSON
3. **Schema serialization:** `asdict` handles it automatically
4. **Architect prompt:** Add instruction to SYSTEM_PROMPT: "For each lesson, optionally specify `source_doc_ids` — a list of `doc_id` values indicating which document(s) this lesson should draw from."
5. **Architect JSON example:** Add `"source_doc_ids": ["doc_id_1"]` to the example
6. **Pipeline `distribute_lessons`:** Use `lesson.source_doc_ids` if non-empty, else fall back to global `state["doc_ids"]` (per ADR-042)
7. **Verify**: Writer's `write_lesson` already accepts and uses `doc_ids` — no change needed there

**Fallback logic** (ADR-042): `doc_ids = lesson.source_doc_ids or state["doc_ids"]` — silent, no error, no warning.

**Files changed:**
- `architect/schema.py`: Add field + update `_from_dict`
- `architect/agent.py`: Update SYSTEM_PROMPT and JSON example
- `pipeline.py`: Update `distribute_lessons` to use per-lesson doc_ids

**Risk:** Medium. Depends on LLM cooperation. If Architect doesn't output `source_doc_ids`, the fallback ensures no breakage. For single-doc courses (common case), behavior is identical.

---

### Task 13.4: Docling Serve Cache Clear

**Current state:** `DoclingServeClient` ([ingestion/docling_client.py](file:///home/gx10-5/projects/scorm_agents/src/scorm_agents/ingestion/docling_client.py)) has `health_check()` and `convert_and_chunk()` — no cache clear method.

The ingestion pipeline (`ingestion/pipeline.py:L139-163`) processes files in a loop using the remote client, but never clears the cache.

**Docling Serve API** (ADR-043): `GET /v1/clear/converters` — flushes cached converter models, forces `gc.collect()` + `torch.cuda.empty_cache()`. Models reload on next request.

**What to change:**
1. Add `clear_converters()` async method to `DoclingServeClient`
2. In `ingestion/pipeline.py`, after the remote conversion loop completes (after L163), call `await client.clear_converters()`
3. Log the cache clear action

**Implementation:**
```python
async def clear_converters(self) -> None:
    """Clear Docling Serve converter cache to prevent OOM (ADR-043)."""
    resp = await self._client.get("/v1/clear/converters")
    resp.raise_for_status()
    logger.info("Docling Serve converter cache cleared")
```

**Files changed:**
- `ingestion/docling_client.py`: Add `clear_converters()` method
- `ingestion/pipeline.py`: Call it after conversion loop

**Risk:** Very low. Non-destructive — only flushes cached PyTorch models. They auto-reload on next request. Adds a few seconds of latency per batch.

---

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Heading context formatting | Format inside `_retrieve_and_rerank` (Option B) | Minimal caller changes; function already returns text for prompt |
| `VectorStore.query` API change | Add `include` kwarg | Backward-compatible; callers that don't pass it get current behavior |
| Per-lesson fallback | `lesson.source_doc_ids or state["doc_ids"]` | ADR-042 silent fallback — no error on missing field |
| Cache clear timing | After entire remote batch, not per-file | Clears once per ingestion run (typically 1-3 files) |
| Assessment prompt change | Remove `source_text` block entirely | ADR-040 — assessments should test lesson content only |

## Patterns to Follow

- **Test pattern:** Follow `test_phase12_5_reranker_bypass.py` — mock `VectorStore`, `create_embeddings`, test both code paths
- **Config pattern:** No new config settings needed for Phase 13
- **Error handling:** Use existing `retry_async` decorator for any new LLM calls (already in place)
- **Schema pattern:** Follow existing `field(default_factory=list)` for optional list fields

## Anti-Patterns to Avoid

- **Breaking `_retrieve_and_rerank` return type for callers**: Format heading context inside the function, don't change the return type
- **Adding structured outputs now**: ADR-031 deferred — avoid `with_structured_output()` temptation
- **Per-file cache clear**: Would add unnecessary latency between files; batch is sufficient
- **Hard-failing on missing `source_doc_ids`**: ADR-042 mandates silent fallback

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| chromadb | (existing) | `include` parameter for metadata retrieval |
| httpx | (existing) | Docling Serve cache clear endpoint |

No new dependencies needed. All required APIs are already available in installed packages.

## Risks

- **LLM may not output `source_doc_ids`:** Mitigated by ADR-042 silent fallback — common case (single doc) works without it
- **Heading context may confuse Writer LLM:** Mitigated by using Russian-language prefix `[Контекст: ...]` matching doc language — low risk, can be monitored in Langfuse traces
- **Cache clear endpoint may not exist in all Docling versions:** Mitigated by wrapping in try/except — non-critical operation
- **Re-ingestion depends on Docling Serve being running:** Must verify service is healthy before Task 13.0

## Execution Order

Tasks are independent except 13.0 (pre-requisite data operation):
1. **13.0** — Re-ingest (must be first — provides test data for verification)
2. **13.4** — Docling cache clear (smallest, isolated change)
3. **13.1** — Assessment grounding (smallest code change, high impact)
4. **13.2** — Heading context (medium complexity, core RAG improvement)
5. **13.3** — Per-lesson doc_id routing (most complex, end-to-end change)
6. **13.5** — Tests + full regression

## Ready for Planning

- [x] Questions answered
- [x] Approach selected for each task
- [x] Dependencies identified (none new)
- [x] Risk mitigations defined
- [x] Execution order determined
