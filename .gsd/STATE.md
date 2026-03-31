# STATE.md — Project Memory

> **Last Updated**: 2026-03-20T18:44
> **Current Phase**: 8 — Complete (hotfixes applied)
> **Status**: Verified

## Current Position
- **Milestone**: v5.0 — Retrieval Quality Evaluation
- **Phase**: 8 — Chunk Quality & LLM Config (completed)
- **Task**: All tasks complete
- **Status**: Verified

## Plans Created
- **1.1**: Golden Dataset Generation Script & Infrastructure (wave 1) ✅
- **1.2**: Golden Dataset Population & Validation (wave 2) ✅
- **2.1**: Metrics Module & Evaluation Harness (wave 1) ✅
- **2.2**: Pytest Integration & Evaluation Test (wave 2) ✅
- **3.1**: Baseline Runner Script & Report Generation (wave 1) ✅
- **3.2**: Execute Baseline & Validate Report (wave 2) ✅
- **4.1**: Enhanced Report Generation with Per-Query Breakdown (wave 1) ✅
- **4.2**: CI Pytest Integration & Threshold Gates (wave 2) ✅
- **5.1**: Embedding Instruct-Prefix + Docling Fixes (wave 1) ✅
- **5.2**: Writer Pipeline + Cleanup (wave 1) ✅
- **5.3**: Test Updates + New Tests (wave 2) ✅
- **6.1**: Chapter Splitting Fix + Architect Instruct-Prefix (wave 1) ✅
- **6.2**: Deterministic Queries + Query Attribution (wave 1) ✅
- **7.1**: Inclusive Chunk Threshold + Tests (wave 1) ✅
- **8.1**: LLM Heading Classifier + Formula Enrichment (wave 1) ✅
- **8.2**: LLM max_tokens Config + Phase 8 Tests (wave 1) ✅

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`
- **v2.0** — Telegram Bot Client ✅ (2026-03-12) — archived in `.gsd/milestones/v2.0-telegram-bot/`
- **v3.0** — Smart Pipeline & Interactive Syllabus ✅ (2026-03-17) — archived in `.gsd/milestones/v3.0-smart-pipeline/`
- **v4.0** — RAG Quality Overhaul ✅ (2026-03-19) — archived in `.gsd/milestones/v4.0-rag-quality-overhaul/`

## Embedding Integration Audit (2026-03-19)
- vLLM pooling fixed to LAST (was mean) ✅
- Golden dataset IDs synced with ChromaDB ✅
- Instruct prefix for queries implemented correctly ✅
- **doc_scope filtering в harness** делает метрики искусственно высокими (NDCG=1.0) — убрано в Phase 5 ✅

## Retrieval Quality Audit (2026-03-20)
- **FIXED**: LangChain `embed_query()` does NOT add Instruct-prefix → ADR-054 → `embed_queries()` ✅
- **FIXED**: `_retrieve_and_rerank()` used `aembed_documents()` for queries → uses `embed_queries()` ✅
- **FIXED**: Docling params misaligned with working `step1_ingest.py` → ADR-055 ✅
- **FIXED**: Docling client has no retry (Docker restarts every 30min) → ADR-056 ✅
- **FIXED**: ReAct Writer replaced with deterministic 3-step pipeline → ADR-057 ✅
- **FIXED**: Chapter splitting uses chunk headings instead of markdown regex → BUG-2 ✅
- **FIXED**: `_generate_queries` is deterministic (no LLM) → ADR-058 ✅
- **FIXED**: Query attribution in Writer generation prompt ✅
- **FIXED**: Architect `search_documents` uses `embed_queries()` with Instruct-prefix ✅

## Telegram Bot Config
```
Bot: @digitalegiz_lms_bot
URL: t.me/digitalegiz_lms_bot
Interface Languages: Russian, Kazakh
Course Languages: Russian, Kazakh, English
Free Tier: 1 successful pipeline run
Post-Free: "Contact us" (lead generation)
Contact: @alikhan_amirkhan
```

## Langfuse Credentials
```
SCORM_LANGFUSE_PUBLIC_KEY=pk-lf-293adece-031a-4c63-a17c-65f3093c8920
SCORM_LANGFUSE_SECRET_KEY=sk-lf-79394c5c-5d5f-4db9-a20f-eb0215d1458b
SCORM_LANGFUSE_HOST=http://192.168.0.196:3000
SCORM_LANGFUSE_ENABLED=true
```

## Langfuse Infrastructure
- Web UI: http://192.168.0.196:3000 (langfuse/langfuse:3)
- Worker: localhost:3030 (langfuse/langfuse-worker:3)
- ClickHouse: localhost:8123/9000
- Postgres: localhost:5432
- Redis: localhost:6379
- MinIO: localhost:9090
- Login: admin@example.com (created during setup)

## Environment Notes
- Always use `uv` for virtual environments and running commands

## Production Hotfixes (2026-03-20 18:00)
- **FIXED**: LangGraph Send API deadlock — shared Langfuse CallbackHandler caused OpenTelemetry context deadlock across 9 parallel coroutines → per-lesson handler creation (ADR-059) ✅
- **FIXED**: Writer GENERATION_PROMPT — removed `[Source N]` citations, added prose-style writing rules ✅
- **FIXED**: Architect `search_documents` — reduced `n_results` from 20 to 10, added distance threshold filter, removed 1000-char text truncation ✅
- **ADDED**: Per-lesson logging in pipeline (`[M0L0]` tags) for content generation and assessment tracking ✅

## Last Session Summary
Production hotfixes: Langfuse parallel deadlock fix, writer prose style, architect search quality improvements. Pipeline now completes successfully (~5 min for 11 lessons).

## Next Steps
1. Consider making `doc_id` required in `search_documents` tool schema
2. Investigate search latency (~3.5s per embed_queries call)
3. Plan next milestone or phase