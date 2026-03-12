# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T10:05
> **Current Phase**: 3 (completed)
> **Status**: Phase 3 verified, all plans executed

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 3 — Document Upload & Pipeline Integration (completed)
- **Status**: All 3 plans executed, E2E verified

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`

## Telegram Bot Config
```
Bot: @digitalegiz_lms_bot
URL: t.me/digitalegiz_lms_bot
Interface Languages: Russian, Kazakh
Course Languages: Russian, Kazakh, English
Free Tier: 1 successful pipeline run
Post-Free: "Contact us" (lead generation)
```

## Langfuse Credentials
```
SCORM_LANGFUSE_PUBLIC_KEY=pk-lf-293adece-031a-4c63-a17c-65f3093c8920
SCORM_LANGFUSE_SECRET_KEY=sk-lf-79394c5c-5d5f-4db9-a20f-eb0215d1458b
SCORM_LANGFUSE_HOST=http://192.168.8.10:3000
SCORM_LANGFUSE_ENABLED=true
```

## Langfuse Infrastructure
- Web UI: http://192.168.8.10:3000 (langfuse/langfuse:3)
- Worker: localhost:3030 (langfuse/langfuse-worker:3)
- ClickHouse: localhost:8123/9000
- Postgres: localhost:5432
- Redis: localhost:6379
- MinIO: localhost:9090
- Login: admin@example.com (created during setup)

## Environment Notes
- Always use `uv` for virtual environments and running commands

## Last Session Summary
Phase 3 executed and verified. All 3 plans completed across 2 waves:
- Plan 3.1: Job model + DB CRUD, JobQueue (asyncio.Queue), upload handler (multi-file FSM)
- Plan 3.2: TelegramReporter (throttled progress-to-chat), pipeline_runner (auto-approve architect)
- Plan 3.3: Live E2E — uploaded PDF, received SCORM ZIP in Telegram
- Bug fix: architect JSON parsing (trailing commas sanitization + 3-retry logic)

## Next Steps
1. `/plan 4` — Plan Phase 4: Course Delivery & Free Tier
2. `/execute 4` — Execute Phase 4

## Blockers
- None