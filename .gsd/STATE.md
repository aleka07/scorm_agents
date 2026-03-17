# STATE.md — Project Memory

> **Last Updated**: 2026-03-17T18:45
> **Current Phase**: Phase 7 — Planning complete, ready for /execute
> **Status**: 3 plans created (7.1 Architect guards, 7.2 ReAct Writer, 7.3 Tests)

## Current Position
- **Milestone**: v4.0 — RAG Quality Overhaul
- **Phase**: 7 — Agentic Retrieval & Anti-Exhaustive-Read (planned)
- **Status**: Planning complete

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`
- **v2.0** — Telegram Bot Client ✅ (2026-03-12) — archived in `.gsd/milestones/v2.0-telegram-bot/`
- **v3.0** — Smart Pipeline & Interactive Syllabus ✅ (2026-03-17) — archived in `.gsd/milestones/v3.0-smart-pipeline/`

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
Phase 7 planned with 3 plans: 7.1 Architect anti-exhaustive-read (wave 1), 7.2 ReAct Writer Agent (wave 2), 7.3 Tests (wave 2).
Phase 6 still needs /execute before Phase 7.

## Next Steps
1. `/execute 6` — execute Phase 6 (prerequisite for Phase 7)
2. `/execute 7` — execute Phase 7