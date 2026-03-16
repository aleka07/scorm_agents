# STATE.md — Project Memory

> **Last Updated**: 2026-03-16T13:25
> **Current Phase**: 16 — GPU-Accelerated Docling Serve Integration (Planned)
> **Status**: Phase 16 planned, ready for execution

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 16 — GPU-Accelerated Docling Serve Integration (planned)
- **Status**: Plans created ✅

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
Phase 16 (GPU-Accelerated Docling Serve Integration) planned:
- 2 plans created: 16.1 (config + client + pipeline, wave 1), 16.2 (tests + regression, wave 2)
- Research validated: async endpoint required (sync 504s at 120s), ~100s GPU processing
- Phase directory: `.gsd/phases/16/` with RESEARCH.md, 1-PLAN.md, 2-PLAN.md

## Next Steps
1. `/execute 16` — Execute Phase 16: GPU-Accelerated Docling Serve Integration
2. `/plan 11` — Plan Phase 11: Interactive Syllabus Configuration & Editing

## Blockers
- None