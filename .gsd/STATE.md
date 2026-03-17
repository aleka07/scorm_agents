# STATE.md — Project Memory

> **Last Updated**: 2026-03-17T16:20
> **Current Phase**: Phase 4 — Planned ✅
> **Status**: 3 plans created across 2 waves, ready for execution

## Current Position
- **Milestone**: v4.0 — RAG Quality Overhaul
- **Phase**: 4 — Architect–Writer Integration (planned)
- **Status**: Ready for execution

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
Phase 4 planned. 3 plans across 2 waves:
- Plan 4.1 (wave 1): Add `relevant_headings` to Lesson schema + update Architect prompt JSON example
- Plan 4.2 (wave 1): Writer query augmentation — inject headings into `_generate_queries()` prompt (ADR-047)
- Plan 4.3 (wave 2): 8 new tests + full regression suite

## Next Steps
1. `/execute 4` — execute Phase 4: Architect–Writer Integration
2. `/verify 4` — verify Phase 4
3. `/plan 5` — plan Phase 5: Per-Document Filtering