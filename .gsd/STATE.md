# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T11:20
> **Current Phase**: 4 (completed)
> **Status**: Phase 4 complete, all 3 plans executed and verified

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 4 — Course Delivery & Free Tier (completed)
- **Status**: All plans executed, 22/22 tests pass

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
Phase 4 executed with 3 plans (6 tasks total):
- Plan 4.1: Free-tier gating in upload flow + course record creation on pipeline completion + increment_free_runs_used
- Plan 4.2: My Courses view with job list, download buttons, back_menu + completion notification with main menu
- Plan 4.3: Consolidated TelegramReporter (single message, all stages) + dynamic LLM user context injection

## Next Steps
1. `/plan 5` — Plan Phase 5: Admin Commands & Polish
2. `/execute 5` — Execute Phase 5

## Blockers
- None