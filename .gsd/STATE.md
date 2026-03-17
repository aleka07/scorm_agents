# STATE.md — Project Memory

> **Last Updated**: 2026-03-17T15:15
> **Current Phase**: Phase 3 — Planning Complete ✅
> **Status**: 3 plans created, 7 tasks across 2 waves — ready for /execute 3

## Current Position
- **Milestone**: v4.0 — RAG Quality Overhaul
- **Phase**: 3 — Hierarchical Summarization (planned)
- **Status**: Planning complete, ready for execution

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
Phase 3 planned. 3 plans, 7 tasks across 2 waves:
- Plan 3.1: Map-Reduce summarizer core (HeadingSummary, group, map, reduce) — Wave 1
- Plan 3.2: Pipeline integration + `summarize_concurrency` config — Wave 1
- Plan 3.3: 13 new tests + existing test updates + full regression — Wave 2

## Next Steps
1. `/execute 3` — execute Phase 3: Hierarchical Summarization
2. `/verify 3` — verify Phase 3