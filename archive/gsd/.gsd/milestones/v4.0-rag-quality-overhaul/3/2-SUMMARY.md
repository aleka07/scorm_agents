---
phase: 3
plan: 2
status: complete
---

# Summary: Plan 3.2 — Pipeline Integration + Config

## What Was Done
1. **Settings.summarize_concurrency** — added to `config.py`, defaults to 10, overridable via `SCORM_SUMMARIZE_CONCURRENCY`
2. **Pipeline doc_extractions** — now tracks `(doc_name, toc_entries, chapters, chunks)` per document
3. **summarize_document() call** — passes per-doc chunks + concurrency setting
4. **_load_existing_summaries()** — loads `heading_summaries` field from JSON (default `[]`)

## Commit
`82600ff` — feat(phase-3): Map-Reduce summarizer core + pipeline integration
