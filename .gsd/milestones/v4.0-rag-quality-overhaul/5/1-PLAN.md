---
phase: 5
plan: 1
wave: 1
title: "Per-Document Filtering Tests"
---

# Plan 5.1 — Per-Document Filtering Tests

## Goal
Close test coverage gaps identified in RESEARCH.md. No new implementation code needed.

## Tasks

### Task 1: Write test_phase5_per_document_filtering.py

**Tests to write:**

1. `test_has_document_returns_true_when_exists` — Mock ChromaDB collection.get() to return IDs, verify has_document() returns True
2. `test_has_document_returns_false_when_missing` — Mock collection.get() to return empty, verify returns False
3. `test_incremental_ingest_skips_existing_documents` — Mock has_document() + summary file existence, verify ingest skips
4. `test_retrieve_builds_multi_doc_in_filter` — Verify _retrieve_and_rerank builds correct `{"doc_id": {"$in": [...]}}` where clause for multiple doc_ids

**Verify:**
```bash
uv run pytest tests/test_phase5_per_document_filtering.py -v
```

### Task 2: Run full regression

```bash
uv run pytest tests/ -v --tb=short
```
