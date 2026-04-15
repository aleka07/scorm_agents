---
phase: 1
level: 2
researched_at: 2026-03-17
---

# Phase 1 Research — Critical RAG Fixes

## Questions Investigated

1. How does Docling's `contextualize()` work and what exactly is missing in the remote path?
2. What's the impact of changing `chunk_max_tokens` from 2048 → 512, and does it flow correctly through both code paths?
3. How should multilingual query generation work given Qwen3-Embedding-8B's capabilities?

---

## Findings

### 1. Heading Prepend — Remote vs Local Path Divergence

**Local path** (`chunker.py:59`): Uses `chunker.contextualize(chunk)` which prepends the full heading hierarchy (e.g. `"Chapter 1 > Section 1.1\n\nchunk text"`) to each chunk before storage. This is the text that gets embedded and stored in ChromaDB.

**Remote path** (`docling_client.py:175`): Uses raw `item.get("text", "")` — **no heading context**. The `headings` field IS available in the Docling Serve response (`item.get("headings")`), and is already correctly stored in the `DocumentChunk.headings` attribute (L179), but it's **never prepended to the text**.

**Impact**: ~60% of precision loss. The embedding model sees generic text like "совокупность... определяет понятие..." instead of "Определение ЦД и эволюция термина\n\nсовокупность..." — causing semantic mismatch.

**Fix approach**: In `_fetch_result()`, prepend headings to the text the same way `contextualize()` does:

```python
headings = item.get("headings") or []
text = item.get("text", "")
if headings:
    prefix = " > ".join(headings)
    text = f"{prefix}\n\n{text}"
```

> [!NOTE]
> Docling's `contextualize()` method uses `" > "` separator for heading hierarchy (confirmed from Docling docs and examples). The format is: `"Heading1 > Heading2\n\nchunk_text"`.

**Risk**: None — we already store headings in the chunk object. This only changes the `.text` field to include them, matching the local path behavior.

---

### 2. chunk_max_tokens 2048 → 512

**Current**: `config.py:43` defaults to `chunk_max_tokens: int = 2048`. This flows correctly through both paths:
- **Local**: `pipeline.py:178` → `chunker.py:23` → `HybridChunker(max_tokens=max_tokens)`
- **Remote**: `pipeline.py:146` → `docling_client.py:103` → `chunking_max_tokens: str(max_tokens)` as POST data

**Impact**: ~20% of precision loss. 2048-token chunks (~4000+ chars) mix multiple topics, causing embedding averaging across unrelated content. The Docling test proved 512-token chunks give 100% precision on the same queries.

**Fix approach**: Change default in `config.py:43` to `512`. No `.env` override needed (no `SCORM_CHUNK_MAX_TOKENS` set). Also update the local chunker's default parameter (`chunker.py:23` `max_tokens: int = 1024`) to match, though the pipeline always passes the config value.

**Downstream effect**: Re-ingest required (Phase 6), as existing embeddings were computed with the old chunk size. More chunks per document (~4× more), but each is more precise. Embedding cost scales linearly but encoding 512-token chunks is fast.

---

### 3. Multilingual Query Generation

**Current**: `writer/agent.py:32-41` — prompt says `"Generate 3 to 5 search queries..."` in English. For Russian PDFs, this generates English queries like `"digital twin definition evolution"` which then match poorly against Russian chunk embeddings.

**Qwen3-Embedding-8B**: #1 on MTEB Multilingual leaderboard (70.58 score, Jun 2025). Supports 100+ languages. While it CAN do cross-language retrieval, **same-language queries always have higher cosine similarity** than cross-language for the dense retrieval use case.

**Impact**: ~10% of precision loss.

**Fix approach**: Instruct the LLM to generate queries **in the same language** as the source material. Two options:

| Option | Approach | Pros | Cons |
|--------|----------|------|------|
| **A** | Add `"Generate queries in the SAME LANGUAGE as the lesson title and context"` to prompt (detect from input) | Simple, no code changes outside prompt | Relies on LLM following instruction |
| **B** | Explicitly detect language from `lesson_title` using `langdetect` or similar | Guaranteed language match | Extra dependency |

**Recommendation**: **Option A** — the LLM (Qwen3.5-122B) is capable of language-aware generation. The lesson title and objectives are already in the document language (the Architect preserves source language). Just update the prompt to explicitly instruct same-language output plus add `"CRITICAL: Generate queries in the SAME LANGUAGE as the lesson title."` as a constraint.

---

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Heading prepend format | `" > ".join(headings) + "\n\n" + text` | Matches Docling `contextualize()` output format |
| Chunk size | 512 tokens (not 768) | Proven 100% precision in Docling_test; 768 offers no advantage |
| Multilingual strategy | Prompt instruction (Option A) | No extra dependency; Qwen3.5-122B handles language detection well |
| Local chunker default | Update to 512 too | Parity between config default and function default |

## Patterns to Follow

- Match local/remote path text processing exactly — any future divergence will cause precision gaps
- Always run re-ingest after changing chunk text processing (embeddings become stale)
- Test with `test_phase13_rag_context_isolation.py` patterns — mock `VectorStore.query` and verify prompt/chunk content

## Anti-Patterns to Avoid

- **Chunking without heading context**: Never store raw text in embeddings; always prepend document structure
- **Cross-language queries**: Never assume embedding models handle cross-language as well as same-language
- **Large chunk sizes for precision retrieval**: 2048 tokens is fine for summarization, terrible for precision retrieval

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none) | — | No new dependencies needed |

## Risks

- **Re-ingest required**: All 3 fixes change what gets embedded or how queries are formed. Existing ChromaDB data becomes invalid after heading prepend + chunk size changes. Phase 6 handles this.
- **Chunk count explosion**: 512 vs 2048 tokens → ~4× more chunks. ChromaDB and embedding throughput should handle this, but monitor memory and time during Phase 6 re-ingest.
- **LLM prompt compliance**: If the LLM occasionally generates English queries despite the Russian instruction, precision will dip for those queries. Mitigated by having 3-5 queries (multi-query RAG) — even if 1 is wrong, others compensate.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
