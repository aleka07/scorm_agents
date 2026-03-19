# STATE.md — Project Memory

> **Last Updated**: 2026-03-19T16:20
> **Current Phase**: 1 — Golden Dataset Creation
> **Status**: Planned, ready for execution

## Current Position
- **Milestone**: v5.0 — Retrieval Quality Evaluation
- **Phase**: 1 — Golden Dataset Creation
- **Status**: Planning complete

## Plans Created
- **1.1**: Golden Dataset Generation Script & Infrastructure (wave 1)
  - JSON schema skeleton in `tests/fixtures/golden_dataset.json`
  - Chunk inspection script `scripts/inspect_chunks.py`
  - LLM-assisted query generation `scripts/generate_golden_queries.py`
- **1.2**: Golden Dataset Population & Validation (wave 2)
  - Full dataset generation run (~60 queries)
  - Human review checkpoint
  - Validation script `scripts/validate_golden_dataset.py`

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`
- **v2.0** — Telegram Bot Client ✅ (2026-03-12) — archived in `.gsd/milestones/v2.0-telegram-bot/`
- **v3.0** — Smart Pipeline & Interactive Syllabus ✅ (2026-03-17) — archived in `.gsd/milestones/v3.0-smart-pipeline/`
- **v4.0** — RAG Quality Overhaul ✅ (2026-03-19) — archived in `.gsd/milestones/v4.0-rag-quality-overhaul/`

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

## Last Session Summary
Created Phase 1 execution plans (1.1 and 1.2) for Golden Dataset Creation.

## Next Steps
1. `/execute 1` — run all plans