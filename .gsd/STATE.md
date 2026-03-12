# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T15:55
> **Current Phase**: 9 (planning complete)
> **Status**: Phase 9 planned — 3 plans, 7 tasks, 2 waves

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 9 — Admin Real-time Dashboard (planned)
- **Status**: Planning complete, ready for execution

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
Phase 9 planned with 3 execution plans:
- Plan 9.1: JobTracker singleton + cooperative cancellation + DB queries + docs_dir cleanup fix (wave 1)
- Plan 9.2: Dashboard admin screens — live queue, job detail, cancel/restart (wave 1)
- Plan 9.3: Tests + full regression verification (wave 2)

## Next Steps
1. `/execute 9` — Execute Phase 9: Admin Real-time Dashboard

## Blockers
- None