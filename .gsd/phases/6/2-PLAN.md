---
phase: 6
plan: 2
wave: 2
---

# Plan 6.2: Re-Ingest & End-to-End Regression

## Objective
Wipe existing vector store and summaries, re-ingest all test documents with the fixed pipeline (Hybrid B+C summarizer + all Phase 1-5 fixes), then run end-to-end quality validation to confirm RAG precision improvement.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/store.py
- tests/test_e2e_pipeline.py
- Docling_test/output/rag_test_result.json (baseline)

## Tasks

<task type="auto">
  <name>Wipe vector store and summaries</name>
  <files>data/summaries/, ChromaDB persist dir</files>
  <action>
    1. Run `store.reset()` to delete and recreate the ChromaDB collection.
       Execute via: `uv run python -c "from scorm_agents.ingestion.store import VectorStore; from scorm_agents.config import Settings; s = Settings(); v = VectorStore(s); v.reset(); print('ChromaDB reset OK')"` 
    2. Delete cached summaries: `rm -rf data/summaries/*`
    3. Verify store is empty: `uv run python -c "from scorm_agents.ingestion.store import VectorStore; from scorm_agents.config import Settings; s = Settings(); v = VectorStore(s); print(f'Count: {v.count()}')"` — should print 0
  </action>
  <verify>Store count is 0, summaries/ directory is empty.</verify>
  <done>ChromaDB collection empty. summaries/ cleared.</done>
</task>

<task type="checkpoint:human-verify">
  <name>Re-ingest documents and validate pipeline output</name>
  <files>output/</files>
  <action>
    1. Re-ingest test documents: `uv run scorm-agents create --docs ./Docling_test/test_docs/ --output ./output/`
    2. Observe pipeline log for:
       - "hybrid_bc" in summarizer output (not "map_reduce")
       - Summarization completing in ~30s per doc (not ~30 min)
       - Heading prepend active
       - Chunk size ≤512 tokens
       - Per-document filtering applied
    3. Check output ZIP for completeness: valid `imsmanifest.xml`, lesson HTML files, CSS, JS
  </action>
  <verify>Pipeline completes successfully. Output ZIP contains valid SCORM package.</verify>
  <done>Full pipeline run completes with Hybrid B+C summarizer. SCORM ZIP generated with valid content. Summarization time ~30s per doc.</done>
</task>

<task type="auto">
  <name>Update ROADMAP and STATE</name>
  <files>.gsd/ROADMAP.md, .gsd/STATE.md</files>
  <action>
    1. Update `.gsd/ROADMAP.md` Phase 6 status from `⬜ Not Started` → `✅ Complete`
    2. Update `.gsd/STATE.md`:
       - Current Phase: 6 — Summarizer Revert + Re-Ingest & Regression (complete)
       - Status: Verified
       - Last Session Summary: Phase 6 complete — summarizer reverted to Hybrid B+C, re-ingested, regression pass
    3. Mark all must-haves as complete in ROADMAP (if all phases done)
  </action>
  <verify>grep "Phase 6" .gsd/ROADMAP.md — should show "✅ Complete"</verify>
  <done>ROADMAP and STATE reflect Phase 6 completion. Milestone v4.0 marked complete if all phases done.</done>
</task>

## Success Criteria
- [ ] Vector store wiped and re-ingested with all Phase 1-5 + 6 fixes
- [ ] Summarization uses Hybrid B+C (~30s per doc, 1 LLM call)
- [ ] SCORM ZIP output is valid and complete
- [ ] ROADMAP.md and STATE.md updated to reflect Phase 6 completion
