# ROADMAP.md

> **Current Milestone**: v4.0 — RAG Quality Overhaul
> **Goal**: Fix all retrieval quality issues identified in the pipeline audit, implement hierarchical summarization, and add per-document filtering — bringing RAG precision from ~7% to 90%+.
> **Previous Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus ✅ Complete (2026-03-17)

## Must-Haves
- [ ] Heading prepend in remote (Docling Serve) path — parity with local chunker
- [ ] `chunk_max_tokens` reduced from 2048 → 512
- [ ] Multilingual query generation (match document language)
- [ ] Similarity threshold for retrieval (drop low-quality chunks)
- [ ] Reduce `n_results` per query from 50 → 15
- [ ] Writer citation format `[Источник N]` for traceability
- [ ] Config cleanup: consistent top-N, temperature 0.3 for writer
- [ ] Full source_chunks stored (no 500-char truncation)
- [ ] Summarization revert: Map-Reduce → single-shot Hybrid B+C (ADR-049)
- [ ] Architect → Writer heading pass-through (`relevant_headings` field in Lesson)
- [ ] Per-document filtering (`doc_id` routing in ChromaDB `where` clause)
- [ ] Incremental ingest (skip already-indexed docs, add new ones only)
- [ ] Re-ingest all documents after fixes + end-to-end regression test

## Nice-to-Haves
- [ ] Heading summaries saved as JSON index for future query expansion
- [ ] Markdown export from Docling for summarization instead of joining chunks
- [ ] Structured Outputs (Pydantic schemas) for assessment and architect JSON

## Phases

### Phase 1: Critical RAG Fixes
**Status**: ✅ Complete
**Objective**: Fix the 3 issues causing ~90% of retrieval degradation — heading prepend in remote path, chunk size reduction to 512, and multilingual query generation.

**Source**: [rag_pipeline_audit.md](file:///home/gx10-5/projects/scorm_agents/Docling_test/output/rag_pipeline_audit.md) — Issues #1, #2, #3

### Phase 2: Retrieval Quality Tuning
**Status**: ✅ Complete
**Objective**: Add similarity threshold, reduce n_results to 15, add citation format, store full source_chunks, cleanup config (temperature 0.3, consistent top-N).

**Source**: [rag_pipeline_audit.md](file:///home/gx10-5/projects/scorm_agents/Docling_test/output/rag_pipeline_audit.md) — Issues #4, #5, #7, #8 + [full_pipeline_audit.md](file:///home/gx10-5/projects/scorm_agents/Docling_test/output/full_pipeline_audit.md) — Issues #11, #13

### Phase 3: Hierarchical Summarization
**Status**: ✅ Complete
**Objective**: Replace naive TOC+intro summarizer with Map-Reduce: group chunks by heading → per-heading LLM summary (parallel) → reduce to global educational profile. Save heading summaries JSON for future use.

**Source**: [hierarchical_summarization_proposal.md](file:///home/gx10-5/projects/scorm_agents/Docling_test/output/hierarchical_summarization_proposal.md)

### Phase 4: Architect–Writer Integration
**Status**: ✅ Complete
**Objective**: Add `relevant_headings: list[str]` to Lesson schema. Architect populates it during course planning. Writer uses headings for metadata filtering in ChromaDB queries, narrowing search to relevant sections.

**Source**: [full_pipeline_audit.md](file:///home/gx10-5/projects/scorm_agents/Docling_test/output/full_pipeline_audit.md) — Issue #6

### Phase 5: Per-Document Filtering
**Status**: ✅ Complete
**Objective**: Implement `doc_id` routing so retrieval searches only among chunks from the uploaded documents for the current course. Support incremental ingest — skip already-indexed docs, add only new ones.

### Phase 6: Summarizer Revert + Re-Ingest & Regression
**Status**: ⬜ Not Started
**Objective**: Revert Map-Reduce summarizer to single-shot Hybrid B+C (ADR-049). Then `store.reset()`, re-ingest all test documents with fixed pipeline. Run end-to-end quality test comparing against Docling_test baseline results to validate precision improvement from ~7% to 90%+.

---

### Phase 7: Agentic Retrieval & Anti-Exhaustive-Read
**Status**: ⬜ Not Started
**Objective**: Two-part improvement to retrieval quality:

**7A — Fix Architect exhaustive reading (ADR-050, ADR-051):**
- Harden system prompt: search-first mandate, few-shot examples of correct vs wrong behavior
- Add WARNING to `get_chapter_text` tool description (high token cost, prefer `search_documents`)
- Set `max_iterations=15` in LangGraph `create_react_agent()`
- Add per-document call-count guard in `get_chapter_text` (max 3-5 per doc_id)

**7B — ReAct Writer Agent (ADR-052):**
- Convert Writer from fixed pipeline to ReAct agent with tools
- Tools: `search_chunks(query)` (vector search), `get_chapter_text(doc_id, chapter)` (full section)
- Same anti-exhaustive-read guards: max_iterations, search-first prompt, per-doc chapter limit
- Deduplicate: remove chunks whose text is subset of fetched chapter text
- Chapter-read logic duplicated from Architect tools (not shared)

**Depends on**: Phase 6
**Execution order**: 7A first → quality checkpoint → 7B (ADR-053)

**Tasks**:
- [ ] 7.1 — Architect anti-exhaustive-read (config + prompt + chapter guard + recursion_limit)
- [ ] 7.2 — ReAct Writer Agent (writer/tools.py + write_lesson conversion)
- [ ] 7.3 — Tests (10 new tests + full regression suite)

**Verification**:
- `uv run pytest tests/test_phase7_agentic_retrieval.py -v`
- `uv run pytest tests/ -v --timeout=60`
