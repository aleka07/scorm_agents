# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T12:42
> **Current Phase**: 6 (planning complete)
> **Status**: Phase 7 added — critical event loop blocking fix

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 6 — E2E Testing & Launch (📋 planned)
- **Phase 7**: Critical — Event Loop Blocking & Pipeline UX (⬜ not started)
- **Status**: 📋 Phase 6 plans created; Phase 7 added for critical event-loop fix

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
Phase 7 added to ROADMAP — critical event loop blocking fix:
- Root cause: `convert_document()` (Docling) runs synchronously, blocks asyncio event loop ~50s
- Bot freezes for ALL users during docling processing — no updates/callbacks handled
- Causes `TelegramBadRequest: query is too old` on stale callback queries
- Fix: (1) `asyncio.to_thread()` for CPU-bound docling, (2) immediate progress message, (3) stale callback handling

## Next Steps
1. `/execute 6` or `/plan 7` — Execute Phase 6 tests, or plan Phase 7 critical fix first
2. Phase 7 may be more urgent than Phase 6 E2E tests given the bot-freezing severity

## Blockers
- None