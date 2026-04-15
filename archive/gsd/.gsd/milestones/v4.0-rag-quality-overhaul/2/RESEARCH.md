---
phase: 2
level: 2
researched_at: 2026-03-17
---

# Phase 2 Research — Retrieval Quality Tuning

## Questions Investigated

1. What similarity threshold should we use, and how does ChromaDB's distance metric map to similarity?
2. What should `n_results` per query be reduced to, and how does it interact with the similarity threshold?
3. What citation format should the writer prompt enforce, and how does it integrate with `[Source N]` references?
4. Should `source_chunks` truncation be removed entirely or made configurable?
5. Which config values need cleanup (temperature, top-N consistency)?

---

## Findings

### 1. Similarity Threshold — ChromaDB Distance Semantics

**ChromaDB distance model**: Collection uses `{"hnsw:space": "cosine"}` (confirmed in `store.py:21`). ChromaDB returns **cosine distance** = `1 - cosine_similarity`.

| Similarity | Distance | Interpretation |
|-----------|----------|----------------|
| 0.77      | 0.23     | Excellent match (audit top-1) |
| 0.70      | 0.30     | Good match (audit top-4) |
| 0.68      | 0.32     | Marginal (audit position #10) |
| 0.60      | 0.40     | Noise boundary (audit observation) |
| 0.55      | 0.45     | Strict cutoff |

**Audit data** (from `rag_pipeline_audit.md:58`): "top-4 scored 0.70-0.77 (great), but #10 was already 0.68. Below ~0.60 is noise — bibliographies, author bios, etc."

**Recommendation**: Use **distance threshold < 0.45** (similarity > 0.55). This is conservative enough to keep marginal-but-useful chunks while cutting noise. The threshold should be a new config field `retrieval_similarity_threshold: float = 0.45` (expressed as max cosine distance, matching ChromaDB's native metric).

**Implementation**: Filter **after** dedup/sort in `_retrieve_and_rerank()`, before the `top_n` slice:
```python
ranked = [(text, dist, hdgs) for text, (dist, hdgs) in ranked if dist < settings.retrieval_similarity_threshold]
ranked = ranked[:settings.retrieval_top_n]
```

This way the threshold works as a quality gate *before* the quantity limit.

---

### 2. Reducing n_results per Query from 50 → 15

**Current**: `n_results=50` is hardcoded in both the reranker path (`writer/agent.py:97`) and cosine path (`writer/agent.py:149`). With 3–5 queries, this pulls 150–250 candidates into the dedup pool.

**Problem**: Most of these are irrelevant noise (especially positions 15–50). The dedup dict grows with garbage, wasting memory and processing time.

**Fix**: Reduce `n_results` from `50` to `15` per query. With 3–5 queries × 15 results = 45–75 candidates for dedup — still substantial overlap for diversity, but no tail noise.

**Important**: This should be a new config field `retrieval_n_results: int = 15` rather than hardcoded, and should apply to **both** the reranker and cosine paths.

**Interaction with threshold**: The threshold provides quality filtering, `n_results` limits the initial retrieval volume. Both work independently: n_results caps the per-query ChromaDB returns, threshold filters after merge.

---

### 3. Writer Citation Format `[Источник N]`

**Current prompt** (`writer/agent.py:218-225`): Says "Write based ONLY on the provided source material" but provides no citation format instruction. The writer has no obligation to cite specific sources, making it impossible to trace which chunks informed which paragraphs.

**Audit recommendation** (`rag_pipeline_audit.md:94`): Use `[Источник N]` format matching the test prompt `Цитируй [Источник N]`.

**Fix**: Add citation instruction to `system_prompt`:
```
- When using information from a source, cite it as [Источник N] where N matches the source number
```

The sources are already labeled `[Source {i+1}]` in the user prompt (`writer/agent.py:213`). We should also rename these to `[Источник {i+1}]` for consistency since the writer produces Russian content. Wait — actually the system should be language-agnostic. Better approach: keep `[Source N]` labels in the prompt (neutral), and instruct the writer to cite using the same label format.

**Decision**: Use language-neutral `[Source N]` citation format (matching the existing source labels in `writer/agent.py:213`). The writer prompt already provides sources as `[Source 1]`, `[Source 2]`, etc. — instruct the writer to cite them inline.

---

### 4. Full source_chunks Storage (No 500-char Truncation)

**Current** (`writer/agent.py:254`): `source_chunks=[c[:500] for c in source_chunks]`

**Problem**: Truncated chunks make post-hoc analysis difficult ("1/15 relevance" audit required re-running retrieval to see full chunks).

**Fix**: Remove the `[:500]` truncation. Store full chunks. The `source_chunks` are stored in data classes and eventually serialized — memory is not a concern for 10–15 chunks per lesson.

**Risk**: Slightly larger CourseContent objects in memory, but negligible (~10–15 chunks × ~1KB each = ~15KB per lesson, ~150KB for a 10-lesson course).

---

### 5. Config Cleanup — Temperature and Top-N Consistency

**Temperature** (`config.py:24`): `llm_temperature: float = 0.7` → change to `0.3`. For grounded generation from source material, creativity is counterproductive. The Docling test used 0.3 with good results.

**Top-N consistency** (`config.py:38-40`):
- `reranker_top_n: int = 20` — when reranker is on, returns 20 chunks → too many, should match `retrieval_top_n`
- `retrieval_top_n: int = 15` — cosine path returns 15

**Decision**: Set `reranker_top_n = 10` (reranker is a precision tool, fewer results = higher quality). Keep `retrieval_top_n = 10` (down from 15 — combined with similarity threshold, this is sufficient). Both paths now produce ≤10 chunks for the writer.

> [!NOTE]
> Reducing from 15 → 10 is safe because the similarity threshold already filters noise. Without threshold, you need more chunks to ensure coverage. With threshold, quality is guaranteed, so fewer chunks = tighter context for the LLM.

---

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Similarity threshold | distance < 0.45 (sim > 0.55) | Conservative; cuts noise per audit data, keeps marginals |
| Threshold config name | `retrieval_similarity_threshold` | Matches existing `retrieval_` prefix convention |
| n_results per query | 15 (new config field) | Eliminates tail noise, still good overlap for multi-query |
| Citation format | `[Source N]` inline citations | Matches existing source labels; language-neutral |
| source_chunks truncation | Remove entirely | Enables post-hoc analysis; negligible memory cost |
| Temperature | 0.7 → 0.3 | Grounded generation needs determinism, not creativity |
| retrieval_top_n | 15 → 10 | With threshold, fewer chunks = tighter context |
| reranker_top_n | 20 → 10 | Consistency + precision tool should be tight |

## Patterns to Follow

- **Config-driven thresholds**: All tuning knobs should be in `config.py` with `SCORM_` env override
- **Filter-then-slice**: Apply quality threshold *before* quantity limit
- **Log filtered chunks**: Log how many chunks were filtered by threshold for debugging

## Anti-Patterns to Avoid

- **Hardcoded magic numbers**: Don't hardcode `n_results=50` or `n_results=15` in retrieval code; use config
- **Silent truncation**: Don't truncate stored data without logging; full data aids debugging
- **Multiple inconsistent top-N values**: One value per path, clearly documented

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none)  | —       | No new dependencies needed |

## Risks

- **Threshold too aggressive**: If 0.45 cuts good chunks for some document types, precision drops. Mitigated by making it configurable via `SCORM_RETRIEVAL_SIMILARITY_THRESHOLD`.
- **Too few chunks**: Reducing `retrieval_top_n` from 15 → 10 + threshold could mean <5 chunks for some lessons. The writer handles this gracefully (already has a `No source material found` fallback path).
- **Citation compliance**: LLM may not consistently cite `[Source N]`. Mitigated by explicit prompt instruction. Can be validated visually during regression testing.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
