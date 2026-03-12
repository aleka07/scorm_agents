# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T13:25
> **Current Phase**: 7 (completed)
> **Status**: Phase 7 complete — ready for Phase 8

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 7 — Event Loop Blocking & Pipeline UX (✅ complete)
- **Status**: All 3 plans executed and verified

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
Phase 7 executed successfully. 3 plans, 4 tasks completed:
- asyncio.to_thread for Docling convert+chunk (unblocks event loop)
- Immediate progress message before ingestion
- safe_callback_answer utility (stale query handling)
- Docling log suppression in bot startup
- 6 new tests added, 99/100 pass (1 pre-existing)

## Next Steps
1. `/plan 8` — Plan Phase 8: Navigation, Upload Flow & State Management
2. `/plan 9` — Plan Phase 9: Admin Real-time Dashboard

## Blockers
- None