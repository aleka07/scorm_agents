# STATE.md — Project Memory

> **Last Updated**: 2026-03-17T15:58
> **Current Phase**: Phase 3 — Complete ✅
> **Status**: All 3 plans executed, 13 new tests pass, real-data test script ready

## Current Position
- **Milestone**: v4.0 — RAG Quality Overhaul
- **Phase**: 3 — Hierarchical Summarization (complete)
- **Status**: Verified via unit tests; real-data validation pending user run

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`
- **v2.0** — Telegram Bot Client ✅ (2026-03-12) — archived in `.gsd/milestones/v2.0-telegram-bot/`
- **v3.0** — Smart Pipeline & Interactive Syllabus ✅ (2026-03-17) — archived in `.gsd/milestones/v3.0-smart-pipeline/`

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
Phase 3 executed. 3 plans, 7 tasks across 2 waves — all complete:
- Plan 3.1: Map-Reduce summarizer core (HeadingSummary, group, map, reduce) — ✅
- Plan 3.2: Pipeline integration + `summarize_concurrency` config — ✅
- Plan 3.3: 13 new tests + existing test updates + full regression — ✅

Commits: `82600ff` (core + pipeline), `799e575` (tests)
Real-data test: `Docling_test/test_mapreduce_real.py` (1981 chunks, 121 heading groups)

## Next Steps
1. `/verify 3` — verify Phase 3 (after real-data test results)
2. `/plan 4` — plan Phase 4: Architect–Writer Integration
3. `/execute 4` — execute Phase 4