# STATE.md — Project Memory

> **Last Updated**: 2026-03-16T20:48
> **Current Phase**: Phase 12.5 added ✅
> **Status**: Ready for planning (/plan 12.5)

## Current Position
- **Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
- **Phase**: 12.5 — Debug: Reranker Bypass & Re-ingestion (added, not yet planned)
- **Status**: Phase added to ROADMAP, ADRs 034-035 created, awaiting /plan 12.5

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
Phase 12.5 (Debug: Reranker Bypass & Re-ingestion) created:
- ADR-034: Bypass reranker (optional, default off) — cosine-ranked retrieval_top_n=15
- ADR-035: Re-ingest old-format documents through Phase 12 pipeline
- Phase 13 updated: 4→3 tasks (reranker_top_n moved to 12.5), depends on 12.5
- Chunk analysis: 3/740 = 0.4% noise — ingestion filtering not needed

## Next Steps
1. `/plan 12.5` — Create execution plans for Phase 12.5

## Blockers
- None