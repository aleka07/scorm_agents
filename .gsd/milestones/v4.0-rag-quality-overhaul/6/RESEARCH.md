---
phase: 6
level: 2
researched_at: 2026-03-17
---

# Phase 6 Research: Summarizer Revert + Re-Ingest & Regression

## Questions Investigated
1. What code changes are needed to revert `summarize_document()` from Map-Reduce to single-shot Hybrid B+C?
2. What is the re-ingestion strategy (`store.reset()` + delete summaries)?
3. What tests need to be updated vs created for the revert?
4. How to run end-to-end regression to validate the full pipeline?

## Findings

### 1. Summarizer Revert — Code Readiness

The Hybrid B+C helpers are **already present** in `summarizer.py` (lines 345–429) but currently unused:
- `_format_toc(entries)` — formats `TocEntry` list as markdown
- `_extract_chapter_intros(chapters)` — first ~500 chars per chapter
- `_build_user_prompt(doc_name, toc_text, chapter_intros)` — assembles the one-shot prompt
- `EDUCATIONAL_PROFILE_SYSTEM_PROMPT` — the old system prompt (line 74)
- `_parse_json_response(content)` — JSON parsing (shared with Map-Reduce)

**Change required**: Rewrite `summarize_document()` to use 1 LLM call instead of Map+Reduce:
1. Format TOC via `_format_toc(toc_entries)`
2. Extract chapter intros via `_extract_chapter_intros(chapters)`
3. Build prompt via `_build_user_prompt()`
4. Single `llm.ainvoke()` with `EDUCATIONAL_PROFILE_SYSTEM_PROMPT`
5. Parse response via `_parse_json_response()`
6. Set `method="hybrid_bc"` instead of `"map_reduce"`

**Dead code**: Map-Reduce functions (`_group_chunks_by_heading`, `_summarize_heading_group`, `_map_heading_summaries`, `_reduce_to_profile`, `HeadingSummary`, `MAP_SYSTEM_PROMPT`, `REDUCE_SYSTEM_PROMPT`) stay in file per ADR-049 but are no longer called.

**Recommendation**: Rewrite `summarize_document()` body. Keep signature identical (accepts `chunks` arg — just don't use it). No changes to `pipeline.py` needed.

### 2. Re-Ingest Strategy

`VectorStore.reset()` in `store.py` deletes and recreates the ChromaDB collection. Combined with deleting `summaries/` directory contents, this forces full re-ingestion.

Steps:
1. `store.reset()` — wipes ChromaDB
2. Delete `data/summaries/` contents
3. Run `scorm-agents create --docs ./docs/` — pipeline re-ingests everything

**No code changes needed** for re-ingest — existing pipeline handles it. The smart-skip logic (line 90–101 in `pipeline.py`) checks both `has_document()` and `summary.json` existence.

**Recommendation**: Provide a CLI command or manual instructions. Given this is a one-time op, manual instructions are sufficient.

### 3. Test Impact Analysis

**`test_phase3_hierarchical_summarization.py`** (408 lines, 5 test classes):

| Test Class | Tests | Impact |
|---|---|---|
| `TestChunkGrouping` (4 tests) | Tests `_group_chunks_by_heading` | **No change** — function still exists as dead code |
| `TestMapPhase` (3 tests) | Tests `_map_heading_summaries` | **No change** — function still exists |
| `TestReducePhase` (1 test) | Tests `_reduce_to_profile` | **No change** — function still exists |
| `TestSummarizeDocumentMapReduce` (4 tests) | Tests `summarize_document()` expecting Map-Reduce | **Must update** — now returns `hybrid_bc` method, 1 LLM call not 2+ |
| `TestPipelineIntegration` (1 test) | Mocks `summarize_document` | **Must update** — mock profile should use `hybrid_bc` |

**New tests needed**:
- Single-shot LLM call verification (1 `ainvoke` call)
- Profile has `method="hybrid_bc"`
- Graceful handling when chapters/TOC are empty
- Profile JSON saved to disk with correct structure

### 4. Regression Strategy

**Existing e2e test**: `test_e2e_pipeline.py` — runs `scorm-agents create` with real docs, validates SCORM ZIP output (manifest, HTML, JS, CSS). Requires live vLLM. Run via `uv run pytest tests/test_e2e_pipeline.py -v -m e2e`.

**Unit regression**: `uv run pytest tests/ -v --timeout=60` — runs all ~100 unit tests.

**Baseline reference**: `Docling_test/output/rag_test_result.json` — previous RAG test results for comparison.

**Recommendation**: Run unit tests after code change, then e2e with live infrastructure to validate full pipeline.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Summarizer method | Single-shot Hybrid B+C (1 LLM call) | ADR-049: 30s vs 30min, same quality for Architect needs |
| Map-Reduce code | Keep as dead code | ADR-049: future re-enablement via config flag |
| `summarize_document()` signature | Keep identical | No `pipeline.py` changes needed |
| `heading_summaries` field | Keep in `EducationalProfile`, set to `[]` | Backward-compatible JSON format |
| Config `summarize_concurrency` | Keep setting, unused by single-shot | No breaking change |
| Re-ingest approach | Manual: `store.reset()` + delete summaries | One-time operation |

## Patterns to Follow
- Keep function signature stable to minimize pipeline.py changes
- Set `method="hybrid_bc"` for observability
- Save `heading_summaries: []` in profile JSON (empty list, not omitted)
- Use existing `_parse_json_response` for JSON extraction

## Anti-Patterns to Avoid
- **Don't delete Map-Reduce code**: ADR-049 explicitly says keep as dead code
- **Don't change `EducationalProfile` fields**: Architect tools read this JSON format
- **Don't modify pipeline.py**: Keep the diff minimal

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none) | — | No new dependencies needed |

## Risks
- **LLM response format**: Single-shot prompt must produce the same JSON keys (`target_audience`, `global_description`, `core_topics`, `extractable_skills`). Mitigated by using the proven `EDUCATIONAL_PROFILE_SYSTEM_PROMPT` that was tested pre-Phase 3.
- **Empty chapters/TOC**: Some documents may have no chapters extracted. `_extract_chapter_intros` returns `[]`, `_format_toc` returns placeholder text. Handled gracefully.
- **`heading_summaries` JSON file**: Currently saved as `{doc_id}_heading_summaries.json`. With Hybrid B+C, either skip saving or save empty. Recommend skipping.

## Ready for Planning
- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
