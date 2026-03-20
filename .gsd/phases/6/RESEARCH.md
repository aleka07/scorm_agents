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

### 1. Chapter Splitting BUG-2 — Full Root Cause Trace

**Live data** (`2512.24601v1.pdf`): 86 chunks, **0 without headings**, 48 unique `headings[0]`. Every chunk knows its real heading ("1 INTRODUCTION", "3 RESULTS AND DISCUSSION", etc.). But `chapters` in summary JSON = `{"Part 1": "part-1.md", "Part 2": "part-2.md", ...}`.

**Full bug chain**:
```
pipeline.py                          chapter_extractor.py                    summarizer.py
────────────                         ────────────────────                    ──────────────
1. export_markdown_from_docling_doc  2. split_markdown_by_chapters()     →  3. _save_chapters_to_disk()
   → markdown WITHOUT # headings        H1? → нет                           chapter.title = "Part 1"
                                         H2? → нет                           → _slugify("Part 1")
                                         → _split_by_sentences()             → saves part-1.md
                                           title = f"Part {part_num}" ❌     
```

**Root cause**: Docling exports markdown **without `#` heading markers** for many PDFs. `split_markdown_by_chapters()` searches for `# H1` / `## H2` via regex — finds nothing — falls through to `_split_by_sentences()` which generates `Part {N}` titles.

**Irony**: `native_toc` in the same JSON has 44 correct headings. Chunk metadata has headings for 86/86 chunks. But `split_markdown_by_chapters()` looks at **neither** — it parses raw markdown text with regex.

**Agreed fix**: New `_chapters_from_chunks()` helper in `pipeline.py` (~15 lines):
- Groups chunks by `headings[0]` (using `OrderedDict` for order)
- Builds `list[Chapter]` with real heading titles
- Fallback to old `split_markdown_by_chapters()` only if 0 chunks have headings
- `export_markdown_from_docling_doc()` no longer called for chapter splitting (still used in summarizer for intros)
- **Zero dead code deleted** — old functions stay as fallback, Map-Reduce code in `summarizer.py` already documented as "kept for potential re-enablement"

**Files changed**: `pipeline.py` only (2 call sites: remote GPU path L184, local CPU path L229)

### 2. Deterministic Queries (ADR-058)

**Current**: `_generate_queries()` (L41–87) makes 1 LLM call per lesson to generate 3-5 search queries. Already has a fallback (L83-87) that constructs queries from title+objectives.

**Proposed**:
```python
queries = [lesson_title]
queries += objectives
if relevant_headings:
    queries += [f"{lesson_title} {h}" for h in relevant_headings]
```

**Impact**: Saves 1 LLM call × N lessons. For 20-lesson course = ~20-30s saved.

**Files**: `writer/agent.py` — replace `_generate_queries()` body

### 3. Writer Query Attribution (Task 6.3)

**Current**: `_retrieve_and_rerank()` (L90–202) deduplicates chunks but discards query→chunk mapping.

**Fix**:
- Track `retrieved_by_query` alongside each chunk in the dedup dict
- Return `list[tuple[str, str]]` (chunk_text, query_text) or add query info to formatted string
- In `write_lesson()` (L245-246), format as `[Source N] (retrieved by: "query")\n{chunk_text}`

**Files**: `writer/agent.py` — modify `_retrieve_and_rerank()` return + `write_lesson()` formatting

### 4. Architect search_documents Instruct-prefix (Task 6.4)

**Current** (`architect/tools.py` L216):
```python
query_embedding = await embeddings_client.aembed_query(query)
```
Uses LangChain's `aembed_query()` — no Instruct-prefix (ADR-054).

**Fix** (2-line change):
```python
from scorm_agents.clients.embeddings import embed_queries
embeddings = await embed_queries(embeddings_client, [query])
query_embedding = embeddings[0]
```

**Files**: `architect/tools.py` — modify `search_documents()`, add import

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Chapter splitting | `_chapters_from_chunks()` in pipeline.py | Groups chunks by headings[0], minimal new code |
| Dead code | Leave untouched | Already documented as "kept for re-enablement", zero risk |
| Markdown export for chapters | Stop using | Still used in summarizer for intros, but not for chapter splitting |
| Deterministic queries | Title + objectives + heading combos | Matches existing fallback; saves 1 LLM call/lesson |
| Query attribution format | `[Source N] (retrieved by: "query")` | Matches ROADMAP spec; minimal prompt overhead |
| Architect embed fix | `embed_queries()` from `embeddings.py` | Same fix as ADR-054 Writer path |

## Patterns to Follow

- `embed_queries()` from `clients/embeddings.py` for all query embedding (Instruct-prefix)
- Chunk headings metadata as primary source for document structure
- Deterministic over LLM when output is predictable
- Minimal changes, keep old code as fallback

## Anti-Patterns to Avoid

- `aembed_query()` / `embed_query()`: Never use LangChain's built-in — no Instruct-prefix
- Markdown heading parsing as primary chapter detection: Docling markdown often lacks headings
- Deleting working code that may be needed later

## Dependencies Identified

No new packages required.

## Risks

- **Deterministic queries may reduce retrieval diversity**: Mitigated by including title + each objective as separate queries
- **Chunk heading grouping may produce many small chapters**: Some headings have only 1 chunk — acceptable, summarizer uses intros only
- **Query attribution increases prompt size**: ~20 chars per chunk, negligible

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
