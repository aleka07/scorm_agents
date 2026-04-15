---
phase: 5
level: 2
researched_at: 2026-03-17
---

# Phase 5 Research — Per-Document Filtering

## Questions Investigated

1. How does `doc_id` filtering currently work in the codebase?
2. What incremental ingest logic exists and what gaps remain?
3. What test coverage already exists for doc_id routing?
4. What is the real gap between current state and Phase 5 objective?

## Findings

### 1. doc_id Filtering — Already Fully Implemented

The `doc_id` routing is **already wired end-to-end** through the entire pipeline:

| Component | File | Status |
|-----------|------|--------|
| ChromaDB `where` clause | `store.py:49-76` | ✅ `query()` accepts `where` dict |
| `has_document(doc_id)` | `store.py:78-85` | ✅ Checks if doc already indexed |
| `get_document_ids()` | `store.py:87-94` | ✅ Lists all unique doc_ids |
| Writer `_retrieve_and_rerank()` | `writer/agent.py:86-91` | ✅ Builds `$in` / single-doc filter |
| Writer `write_lesson()` | `writer/agent.py:195` | ✅ Accepts `doc_ids` param |
| Writer `write_course()` | `writer/agent.py:272` | ✅ Passes `doc_ids` through |
| Architect `create_architect_tools()` | `architect/tools.py:20` | ✅ Accepts `doc_ids`, scopes all tools |
| Architect `search_documents()` | `architect/tools.py:206-209` | ✅ `$in` filter on scope |
| Architect `list_documents()` | `architect/tools.py:51` | ✅ Filters by scope |
| Pipeline `distribute_lessons()` | `pipeline.py:56-87` | ✅ Per-lesson `source_doc_ids` with global fallback |
| `PipelineState` | `pipeline.py:26-35` | ✅ Has `doc_ids` field |
| `LessonState` | `pipeline.py:38-49` | ✅ Has `doc_ids` field |
| CLI entry point | `cli.py:97` | ✅ `doc_ids = [f.stem for f in discover_documents(docs)]` |
| Bot pipeline runner | `pipeline_runner.py:335` | ✅ Same pattern |
| Lesson schema | `architect/schema.py:26` | ✅ `source_doc_ids: list[str]` with default `[]` |

**Conclusion**: The per-document filtering infrastructure is complete. No new code needed.

### 2. Incremental Ingest — Already Implemented

Smart skip logic in `pipeline.py:90-113`:

```python
for file_path in files:
    doc_id = file_path.stem
    summary_exists = (summaries_dir / f"{doc_id}.json").exists()
    chunks_exist = store.has_document(doc_id)
    if summary_exists and chunks_exist:
        tracker.update(f"⏭ Skipping (already ingested): {file_path.name}")
        skipped += 1
    else:
        new_files.append(file_path)
```

This checks both:
- Summary JSON exists on disk
- Chunks exist in ChromaDB (via `has_document()`)

If both conditions are met, the document is skipped. Only truly new documents are processed.

**Conclusion**: Incremental ingest is complete. No new code needed.

### 3. Existing Test Coverage

`test_phase13_rag_context_isolation.py` (Phase 13 from v3.0 milestone) has **4 tests** for per-lesson doc_id routing:

| Test | Covers |
|------|--------|
| `test_lesson_schema_has_source_doc_ids_default` | Default `source_doc_ids == []` |
| `test_lesson_from_dict_parses_source_doc_ids` | JSON deserialization of `source_doc_ids` |
| `test_distribute_lessons_uses_per_lesson_doc_ids` | Per-lesson routing via `Send` API |
| `test_distribute_lessons_fallback_to_global` | Fallback to global `doc_ids` |

Additionally, the `_retrieve_and_rerank` tests in the same file cover `where` clause construction.

**Gaps in test coverage:**
- No test for `has_document()` directly
- No test for incremental ingest skip behavior
- No test for multi-document `$in` filter construction in isolation
- No integration test for the full ingest → skip → ingest-new cycle

### 4. The Real Gap

**Phase 5 is functionally complete.** It was implemented as part of earlier work (likely v3.0 milestone, Phase 13 — RAG Context Isolation, ADR-042). The ROADMAP was written before the v3.0 milestone was completed, so these items were carried forward.

The **only remaining gap** is:
1. **Test coverage for incremental ingest** — no test validates that `ingest_documents()` actually skips already-ingested docs and only processes new ones
2. **Test for `has_document()`** — the `VectorStore.has_document()` method has no direct unit test
3. **Documentation** — no ADR or summary artifact for Phase 5 specifically

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| New code needed? | **No** | All per-doc filtering and incremental ingest is already implemented |
| New tests needed? | **Yes** — 3-4 tests | Close coverage gaps for `has_document()`, incremental skip, and multi-doc filter |
| Approach | Write tests → verify → mark complete | No implementation work, just validation |

## Patterns to Follow

- Existing test pattern from `test_phase13_rag_context_isolation.py`: mock ChromaDB/embeddings, test routing logic
- Use `unittest.mock.patch` for `VectorStore` and `embed_chunks`
- Test incremental ingest by mocking `has_document()` to return `True` for some docs

## Anti-Patterns to Avoid

- **Don't re-implement what exists**: The `doc_ids` plumbing is complete — adding redundant layers will create maintenance burden
- **Don't test external libraries**: Don't test ChromaDB's `$in` operator — just verify our code passes the right `where` dict

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none new) | — | All dependencies already installed |

## Risks

- **File stem collision**: Two docs with the same stem (e.g., `report.pdf` and `report.docx`) would share a `doc_id`. This is an existing limitation, not Phase 5 specific.
  - **Mitigation**: Document as a known limitation. Could be fixed in a future phase by using hash-based doc_ids.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
