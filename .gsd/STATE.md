# STATE.md — Project Memory

> **Last Updated**: 2026-03-16T13:50
> **Current Phase**: Phase 16 complete — ready for next phase
> **Status**: Phase 16 executed and verified ✅

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 16 — GPU-Accelerated Docling Serve Integration (completed)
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
Phase 16 (GPU-Accelerated Docling Serve Integration) executed successfully:
- 2 plans executed: 16.1 (config + client + pipeline, wave 1), 16.2 (tests + regression, wave 2)
- `docling_client.py` created with async submit→poll→fetch flow via httpx
- `pipeline.py` updated: remote GPU path when URL set, local CPU fallback on empty/unhealthy
- 12/12 Phase 16 tests pass, including live integration test (306 chunks, 130s)
- Full regression: 156 passed, 1 pre-existing e2e failure, zero new failures

## Next Steps
1. `/plan 11` — Plan Phase 11: Interactive Syllabus Configuration & Editing
2. Plan remaining phases (12-15) for v3.0

## Blockers
- None