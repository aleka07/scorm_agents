# STATE.md — Project Memory

> **Last Updated**: 2026-03-16T23:05
> **Current Phase**: Phase 13 complete ✅
> **Status**: Ready for Phase 14

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 13 — RAG Context Isolation (complete ✅)
- **Status**: Verified — all tests pass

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
Phase 13 executed — RAG Context Isolation complete:
- Plan 13.1 (wave 1): Assessment grounding (ADR-040) + Docling cache clear (ADR-043) — commit 83a6665
- Plan 13.2 (wave 1): Heading context (ADR-041) + per-lesson doc_id routing (ADR-042) — commit 7acaade
- Plan 13.3 (wave 2): 12 tests + full regression (213 passed) — commit b8fdb4a
- Deviation: Fixed 3 Phase 12.5 tests (missing metadatas in mocks)

## Next Steps
1. `/plan 14` or `/execute 14` — Phase 14: V3.0 Verification & Launch

## Blockers
- None