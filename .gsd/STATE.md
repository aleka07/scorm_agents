# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T12:31
> **Current Phase**: 5-hotfix (complete)
> **Status**: Phase 5-hotfix executed — all tasks done, tests pass, committed

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 5-hotfix — Admin Limits, Edit-in-Place, Contacts (✅ complete)
- **Status**: ✅ All plans executed and verified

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
Phase 5-hotfix executed (2 plans, 3 tasks):
- Plan 5-hotfix.1: Admin bypass free-tier + reset user limits from panel + contact @alikhan_amirkhan
- Plan 5-hotfix.2: Fix edit-in-place (TelegramBadRequest "message is not modified" handling)
- 19/19 tests pass, committed as a117d62

## Next Steps
1. `/execute 6` or `/plan 6` — Phase 6: E2E Testing & Launch

## Blockers
- None