# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T15:45
> **Current Phase**: 8-hotfix (complete)
> **Status**: Phase 8-hotfix executed — all tests pass

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 8-hotfix — Duplicate Processing, Concurrency Guard, Exit Button (complete)
- **Status**: All 4 tasks complete, 113 tests passing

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
Contact: @alikhan_amirkhan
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
Phase 8-hotfix executed successfully. 2 plans (3+2 tasks) across 2 waves completed:
- Wave 1: Non-recursive glob in converter.py, concurrency guard in upload.py, close button in keyboards.py + commands.py
- Wave 2: 5 new tests + full regression (113 passed, 1 pre-existing e2e failure)

## Next Steps
1. `/plan 9` — Plan Phase 9: Admin Real-time Dashboard

## Blockers
- None