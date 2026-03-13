# STATE.md — Project Memory

> **Last Updated**: 2026-03-13T12:15
> **Current Phase**: 10 — Systemd Service Packaging (Complete)
> **Status**: Phase 10 complete, ready for Phase 11

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 10 — Systemd Service Packaging (completed)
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
Phase 10 (Systemd Service Packaging) executed successfully. 2 plans, 4 tasks completed.
- deploy/scorm-agents.service — systemd unit with auto-restart, journal logging, security hardening
- deploy/scorm-agents.env.example — systemd-compatible env template (24 SCORM_ variables)
- deploy/manage.sh — operator script with install/start/stop/restart/status/logs/uninstall
- tests/test_phase10_service.py — 16 tests, all passing
- Full regression: 144 passed, 1 pre-existing e2e failure

## Next Steps
1. `/plan 11` — Plan Phase 11: Interactive Syllabus Configuration & Editing

## Blockers
- None