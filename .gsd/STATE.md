# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T12:55
> **Current Phase**: 6 (completed)
> **Status**: All phases complete — milestone ready for completion

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 6 — E2E Testing & Launch (✅ complete)
- **Status**: ✅ All phases verified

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
Phases 8-9 added to ROADMAP from live testing feedback:
- Phase 8: Navigation, Upload Flow & State Management (exit buttons, file persistence, file list/delete, command routing)
- Phase 9: Admin Real-time Dashboard (live queue, active jobs, cancel/restart)

## Next Steps
1. `/plan 7` → `/plan 8` → `/plan 9` — Plan phases in order
2. Phase 7 (event loop blocking) is most urgent — bot freezes during generation

## Blockers
- None