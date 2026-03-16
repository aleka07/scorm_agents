# STATE.md — Project Memory

> **Last Updated**: 2026-03-16T16:55
> **Current Phase**: Phase 12 planned ✅
> **Status**: Ready for execution

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 12 — Smart Summarization (planned, not yet executed)
- **Status**: Planning complete ✅

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`
- **v2.0** — Telegram Bot Client ✅ (2026-03-12) — archived in `.gsd/milestones/v2.0-telegram-bot/`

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
Phase 12 (Smart Summarization) planning complete:
- 3 plans created across 2 waves, 7 tasks total
- Plan 12.1: DoclingServeClient `include_converted_doc=true` + chapter_extractor.py (wave 1)
- Plan 12.2: Summarizer rewrite (Hybrid B+C) + pipeline integration + architect tools (wave 1)
- Plan 12.3: 17+ Phase 12 tests + full regression (wave 2)

## Next Steps
1. `/execute 12` — Execute Phase 12 (Smart Summarization)

## Blockers
- None