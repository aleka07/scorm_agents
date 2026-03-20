---
phase: 6
level: 2
researched_at: 2026-03-20
---

# Phase 6 Research — Chapter Splitting Fix + Writer Pipeline Improvements

## Questions Investigated

1. **BUG-2**: Why do chapters end up as "Part 1, Part 2" instead of real headings?
2. How to replace `_generate_queries()` LLM call with deterministic construction?
3. How to add query→chunk attribution in `_retrieve_and_rerank()`?
4. How does `search_documents` embed queries without Instruct-prefix (task 6.4)?

## Findings

### 1. Chapter Splitting BUG-2 Root Cause

**Problem**: `chapter_extractor.py:_split_by_sentences()` (L237–275) generates `Part {N}` titles when Docling's markdown export lacks H1/H2 headings. The fallback chain in `split_markdown_by_chapters()` goes: H1 → H2 → sentence-split. Many real-world PDFs have no structural heading tags, so the sentence-split fallback fires.

**However**, Docling's `HybridChunker` **always** extracts heading context into `chunk.headings[]` metadata — even when the markdown export has no headings. This was already discovered in ADR-045.

**Fix per ROADMAP**: New `split_chunks_by_toc()` function in `chapter_extractor.py`:
- Group chunks by `headings[0]` (top-level heading)
- Map groups to `native_toc` entries when possible
- Returns `list[Chapter]` where each chapter title = the heading, content = concatenated chunk texts
- Fallback: if no chunks have headings, fall back to current `split_markdown_by_chapters()`

**Files**: `chapter_extractor.py` (new function), `pipeline.py` (call new function)

**Recommendation**: Use chunk-based splitting as the **primary** path, markdown-based as fallback.

### 2. Deterministic Queries (ADR-058)

**Current**: `_generate_queries()` (L41–87) makes 1 LLM call per lesson to generate 3-5 search queries. It already has a fallback (L83-87) that constructs queries from title+objectives when LLM parsing fails.

**Proposed deterministic approach** (from ROADMAP task 6.2):
```python
queries = [lesson_title]                     # always include title
queries += objectives                         # each objective is a query
if relevant_headings:
    queries += [f"{lesson_title} {h}" for h in relevant_headings]
```

**Impact**: Saves 1 LLM call × N lessons. For a 20-lesson course, that's 20 fewer LLM calls (~20-30s saved).

**Risk**: LLM-generated queries may sometimes be more creative/diverse than deterministic ones. However, the existing fallback (L83-87) already does exactly this approach and works well enough.

**Files**: `writer/agent.py` — replace `_generate_queries()` body

### 3. Writer Query Attribution (Task 6.3)

**Current**: `_retrieve_and_rerank()` (L90–202) performs multi-query retrieval but discards the query→chunk mapping during deduplication. The `formatted_chunks` list returned has no information about which query retrieved each chunk.

**Fix**:
- Track `query_text` alongside each chunk in the dedup dict
- Return `list[tuple[str, str]]` (chunk_text, query_text) instead of `list[str]`
- In `write_lesson()` (L245-246), format as `[Source N] (retrieved by: "query")\n{chunk_text}`

**Files**: `writer/agent.py` — modify `_retrieve_and_rerank()` return type + `write_lesson()` formatting

### 4. Architect search_documents Instruct-prefix (Task 6.4)

**Current** (line 216 in `architect/tools.py`):
```python
query_embedding = await embeddings_client.aembed_query(query)
```
This calls LangChain's `aembed_query()` which does NOT add the Instruct-prefix (see ADR-054 analysis).

**Fix**: Replace with:
```python
from scorm_agents.clients.embeddings import embed_queries
embeddings = await embed_queries(embeddings_client, [query])
query_embedding = embeddings[0]
```

**Impact**: Direct fix, 2-line change. Already proven in Writer pipeline.

**Files**: `architect/tools.py` — modify `search_documents()`, add import for `embed_queries`

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Chapter splitting primary path | Chunk-based (`split_chunks_by_toc`) | Chunk headings are the most reliable source (ADR-045) |
| Deterministic queries | Title + objectives + heading combos | Matches existing fallback; saves 1 LLM call/lesson |
| Query attribution format | `[Source N] (retrieved by: "query")` | Matches ROADMAP spec; minimal prompt overhead |
| Architect embed fix | `embed_queries()` from `embeddings.py` | Same fix as ADR-054 Writer path |

## Patterns to Follow

- `embed_queries()` from `clients/embeddings.py` for all query embedding (Instruct-prefix)
- Chunk headings metadata as primary source for document structure
- Deterministic over LLM when output is predictable

## Anti-Patterns to Avoid

- `aembed_query()` or `embed_query()`: Never use LangChain's built-in query embedding — no Instruct-prefix
- Markdown heading parsing as primary chapter detection: Docling markdown often lacks headings even when chunks have them

## Dependencies Identified

No new packages required. All changes use existing dependencies.

## Risks

- **Deterministic queries may reduce retrieval diversity**: Mitigated by including both title and individual objectives as separate queries
- **Chunk heading grouping may produce too many small chapters**: Mitigated by merging chapters with <500 chars into neighbors
- **Query attribution increases prompt size**: Mitigated by short format `(retrieved by: "query")` — ~20 chars per chunk

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
