# TODO.md — Pending Items

- [x] Smart ingestion: skip already-ingested docs (check doc_id in ChromaDB before re-processing) `high` — 2026-03-10 ✅
- [x] Scoped architect tools: filter by doc_ids from `--docs` folder so agent only sees relevant documents, not entire ChromaDB library `high` — 2026-03-10 ✅
- [x] Suppress noisy log warnings during pipeline (RapidOCR empty results, asyncio `Event loop is closed` errors) `medium` — 2026-03-11 ✅
- [x] Fix ConnectTimeout on parallel content generation — vLLM handles 15 concurrent requests fine (GPU 5% KV), likely httpx client timeout too low `high` — 2026-03-11 ✅
- [x] Langfuse tracing should be enabled by default (currently requires `--langfuse` flag, but `langfuse_enabled` defaults to `True` in settings — investigate why traces don't appear without explicit flag) `high` — 2026-03-11 ✅ (already working — settings default to True, keys loaded from .env)
