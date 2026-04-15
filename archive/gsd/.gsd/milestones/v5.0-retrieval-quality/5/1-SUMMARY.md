---
phase: 5
plan: 1
completed_at: 2026-03-20T12:36
duration_minutes: 5
---

# Summary: Embedding Instruct-Prefix + Docling Fixes

## Results
- 3 tasks completed
- All verifications passed

## Tasks Completed
| Task | Description | Commit | Status |
|------|-------------|--------|--------|
| 5.2a | Add Instruct-prefix to embed_query | c6e3bda | ✅ |
| 5.2b | Align Docling Serve parameters | 203be09 | ✅ |
| 5.2c | Docling retry with backoff | fb584d4 | ✅ |

## Deviations Applied
- [Rule 3 - Blocking] Updated 2 DoclingServeClient callers in `pipeline.py` to pass new retry params from settings.

## Files Changed
- `src/scorm_agents/clients/embeddings.py` — Added `QUERY_INSTRUCT_PREFIX` constant + `embed_queries()` async helper
- `src/scorm_agents/ingestion/docling_client.py` — Added 6 Docling params, retry loop in `convert_and_chunk()`, retry in `health_check()`
- `src/scorm_agents/config.py` — Added `docling_max_retries`, `docling_retry_delay` settings
- `src/scorm_agents/ingestion/pipeline.py` — Pass retry params to DoclingServeClient

## Verification
- `QUERY_INSTRUCT_PREFIX` and `embed_queries` importable: ✅
- `convert_pipeline` param present in docling_client: ✅
- 5 retry references in docling_client: ✅
