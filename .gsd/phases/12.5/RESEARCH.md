---
phase: 12.5
level: 2
researched_at: 2026-03-16
---

# Phase 12.5 Research — Reranker Bypass & Re-ingestion

## Questions Investigated

1. How does the current retrieval pipeline work and what exact code needs to change for reranker bypass?
2. Does ChromaDB's `query()` already return cosine distances?
3. What config settings are needed and what's the backward-compatible approach?
4. How does the health check need to change?
5. What's the re-ingestion procedure for `digital_twin_book.pdf`?

## Findings

### 1. Current Retrieval Pipeline (`writer/agent.py`)

**`_retrieve_and_rerank()` (L67–120)** is the single function that orchestrates retrieval:
1. Embeds all queries → `query_embeddings`
2. Multi-query ChromaDB retrieval (`n_results=50` per query)
3. Deduplicates by text content (`dict[str, str]`)
4. Truncates for reranker (`MAX_CHUNK_CHARS = 24_000`)
5. Calls `RerankerClient.rerank()` unconditionally
6. Returns reranked chunks

**Key observation**: Deduplication (step 3) currently discards distance information — it only tracks `text → text`. For cosine-ranked retrieval, we need `text → best_distance`.

**Recommendation**: Add if/else in `_retrieve_and_rerank()`:
- **When `reranker_enabled=True`**: Current behavior (unchanged)
- **When `reranker_enabled=False`**: Track `(text, distance)` during dedup, sort by distance ascending, return top `retrieval_top_n`

### 2. ChromaDB Distance Availability

ChromaDB's `collection.query()` **defaults to `include=["documents", "metadatas", "distances"]`** — our `VectorStore.query()` already returns distances. No change needed to `store.py`.

Access pattern:
```python
results = store.query(query_embeddings=[qe], n_results=50, where=where)
documents = results["documents"][0]   # list[str]
distances = results["distances"][0]   # list[float] — cosine distance, lower = more similar
```

**ChromaDB cosine distance**: For `hnsw:space=cosine`, distance = `1 - cosine_similarity`. Lower = more similar. Range: [0, 2].

### 3. Configuration Changes (`config.py` + `.env`)

Two new settings needed:

| Setting | Env Var | Type | Default | Purpose |
|---------|---------|------|---------|---------|
| `reranker_enabled` | `SCORM_RERANKER_ENABLED` | `bool` | `False` | Toggle reranker on/off (ADR-034) |
| `retrieval_top_n` | `SCORM_RETRIEVAL_TOP_N` | `int` | `15` | Top-N for cosine-ranked retrieval (ADR-036) |

Existing `reranker_top_n` (default 20) stays — used only when `reranker_enabled=True`.

### 4. Health Check (`cli.py`)

Current `_health_check()` (L319–341) iterates a static dict of 3 services (LLM, Embedding, Reranker). When `reranker_enabled=False`:
- Skip the HTTP ping
- Show `⏭ Reranker: Disabled` instead of pinging the endpoint (ADR-038)

### 5. Bot Pipeline

**No bot changes needed.** The bot calls `writer/agent.py` → `write_lesson()` → `_retrieve_and_rerank()`. All reranker logic is encapsulated in `writer/agent.py`. The bot pipeline in `bot/pipeline_runner.py` never references the reranker directly.

### 6. Re-ingestion Procedure (ADR-035/037)

One-time manual operation:
1. Delete old summary: `rm data/summaries/digital_twin_book.json`
2. Delete old chapters: `rm -rf data/summaries/digital_twin_book_chapters/`
3. Delete ChromaDB data for the doc: Via Python — `VectorStore.collection.delete(where={"doc_id": "digital_twin_book"})`
4. Re-run ingestion: `uv run python -m scorm_agents create --docs input/ --output output/test`

**No new CLI command needed** — this is a one-time operation (ADR-037).

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Config approach | 2 new settings in `Settings` class | Consistent with existing `pydantic-settings` pattern |
| Code location | Single if/else in `_retrieve_and_rerank()` | Option A from ADR-036 — minimal code surface |
| Distance tracking | `dict[str, float]` (text → best distance) | Natural extension of existing dedup pattern |
| VectorStore changes | None — distances returned by default | ChromaDB includes distances in default response |
| Bot changes | None | Reranker logic fully encapsulated in writer agent |
| Test scope | New test class for Phase 12.5 in separate file | Matches existing pattern (e.g., `test_phase12_smart_summarization.py`) |

## Patterns to Follow

- **Config**: Follow `docling_serve_url` pattern — add to `Settings` class, update `.env`
- **Tests**: Follow `test_phase12_smart_summarization.py` pattern — separate test classes per concern, `unittest.mock.patch` for external services
- **Health check**: Follow existing conditional pattern (similar to Langfuse `enabled` check)

## Anti-Patterns to Avoid

- **Deleting reranker code**: Keep all `RerankerClient` code intact — reranker may be re-enabled (ADR-034)
- **Changing VectorStore API**: Don't add `include` parameter — distances are already in the default response
- **Building re-ingestion CLI**: One-time operation doesn't justify tooling (ADR-037)

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| chromadb | existing | Already returns distances — no version change needed |
| pydantic-settings | existing | For new Settings fields |

No new dependencies required.

## Risks

- **Cosine distance ranking quality vs reranker**: Mitigated — Qwen3-Embedding-8B (MTEB 70.58) is strong; Phase 13 `doc_id` routing will further focus results
- **ChromaDB distance units (cosine distance vs cosine similarity)**: Note that ChromaDB with `hnsw:space=cosine` returns `distance = 1 - similarity`. Sorting ascending gives most-similar-first. This is the correct sort order.

## Files to Modify

| File | Change |
|------|--------|
| `src/scorm_agents/config.py` | Add `reranker_enabled: bool = False`, `retrieval_top_n: int = 15` |
| `src/scorm_agents/writer/agent.py` | Add if/else in `_retrieve_and_rerank()` for cosine-ranked path |
| `src/scorm_agents/cli.py` | Conditional reranker health check |
| `.env` | Add `SCORM_RERANKER_ENABLED=false`, `SCORM_RETRIEVAL_TOP_N=15` |
| `tests/test_phase12_5_reranker_bypass.py` | New test file |

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
- [x] Files mapped
- [x] Test strategy defined
