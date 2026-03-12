# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T12:00
> **Current Phase**: 5 (completed)
> **Status**: Phase 5 complete — admin commands + UX polish

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 5 — Admin Commands & Polish (completed)
- **Status**: ✅ Verified and committed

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
Phase 5 executed with 2 plans (2 waves, 6 tasks):
- **Wave 1** (Plan 5.1): Admin Commands — `list_all_users`, `get_usage_stats`, `get_recent_jobs` DB queries, admin handler with `AdminFilter`, `/admin` + users/stats/logs callbacks, 5 new tests
- **Wave 2** (Plan 5.2): UX Polish — edit-in-place callbacks, `asyncio.Lock` on TelegramReporter to prevent duplicates, `finalize()` method for final edit with keyboard, ZIP size check (>50 MB), 10-file upload limit, download error handling, error boundaries across all handlers

## Next Steps
1. `/plan 6` — Plan Phase 6: E2E Testing & Launch
2. `/execute 6` — Execute Phase 6

## Blockers
- None