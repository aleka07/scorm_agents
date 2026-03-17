# STATE.md — Project Memory

> **Last Updated**: 2026-03-17T08:31
> **Current Phase**: Phase 14 complete ✅
> **Status**: V3.0 Verification & Launch — all checks passed

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 14 — V3.0 Verification & Launch (complete ✅)
- **Status**: All phases verified and complete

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
SCORM_LANGFUSE_HOST=http://192.168.0.196:3000
SCORM_LANGFUSE_ENABLED=true
```

## Langfuse Infrastructure
- Web UI: http://192.168.0.196:3000 (langfuse/langfuse:3)
- Worker: localhost:3030 (langfuse/langfuse-worker:3)
- ClickHouse: localhost:8123/9000
- Postgres: localhost:5432
- Redis: localhost:6379
- MinIO: localhost:9090
- Login: admin@example.com (created during setup)

## Environment Notes
- Always use `uv` for virtual environments and running commands

## Last Session Summary
Phase 14 (V3.0 Verification & Launch) completed:
- Full regression: 212 passed, 2 pre-existing failures
- Systemd service: active/running (PID 2061264), auto-restart, journal logging
- Summary JSON: correct v3.0 structure (297 TOC entries, educational_summary, 16 chapters)
- Docling Serve: healthy, config correct (reranker off, retrieval_top_n=15)

## Next Steps
1. `/complete-milestone` — mark v3.0 milestone as complete and archive
2. Plan next milestone (v4.0)

## Blockers
- None