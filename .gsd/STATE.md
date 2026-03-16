# STATE.md — Project Memory

> **Last Updated**: 2026-03-13T12:25
> **Current Phase**: 10-hotfix — Reset Bug, Button Grid, User Pagination (Complete)
> **Status**: Phase 10-hotfix complete, ready for Phase 11

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 10-hotfix — Reset Bug, Button Grid, User Pagination (completed)
- **Status**: Verified ✅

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
Phase 10-hotfix (Reset Bug, Button Grid, User Pagination) executed and verified:
- db.py: `get_free_runs_used()` now reads `users.free_runs_used` counter (was counting courses)
- keyboards.py: main menu → 2-column grid
- admin.py: admin panel → 2-column grid, user list → paginated (5/page with ◀️/▶️)
- Tests updated: `test_free_runs_counting`, `test_free_tier_blocked`, `test_admin_bypasses_free_tier`
- Full regression: 144 passed, 1 pre-existing e2e failure

## Next Steps
1. `/plan 11` — Plan Phase 11: Interactive Syllabus Configuration & Editing
2. `/plan 16` — Plan Phase 16: GPU-Accelerated Docling Serve Integration (can be done independently)

## Blockers
- None