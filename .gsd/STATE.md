# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T11:46
> **Current Phase**: 5 (planned)
> **Status**: Phase 5 planned — 2 plans, 5 tasks, ready for execution

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 5 — Admin Commands & Polish (planned)
- **Status**: 📋 Plans ready for execution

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
Phase 5 planned with 2 plans (5 tasks total):
- Plan 5.1 (wave 1): Admin Commands — DB queries (list_all_users, get_usage_stats, get_recent_jobs), admin handler with AdminFilter, admin tests
- Plan 5.2 (wave 2): UX Polish — ZIP size limits, delivery error handling, upload file limit, error boundaries across all handlers

## Next Steps
1. `/execute 5` — Execute Phase 5: Admin Commands & Polish
2. `/verify 5` — Verify Phase 5

## Blockers
- None