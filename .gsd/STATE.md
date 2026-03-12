# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T16:15
> **Current Phase**: 9 (complete)
> **Status**: Phase 9 Admin Real-time Dashboard — complete and verified

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 9 — Admin Real-time Dashboard (complete)
- **Status**: All tasks verified, all tests pass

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
Phase 9 executed with 3 plans across 2 waves:
- Plan 9.1: JobTracker singleton + cooperative cancellation + DB queries + docs_dir cleanup fix
- Plan 9.2: Dashboard admin screens — queue, job detail, cancel/restart
- Plan 9.3: Phase 9 tests (15 passed) + full regression (128 passed, 1 known failure)

## Next Steps
1. All v2.0 phases complete — consider next milestone

## Blockers
- None