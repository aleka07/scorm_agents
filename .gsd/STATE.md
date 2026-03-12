# STATE.md — Project Memory

> **Last Updated**: 2026-03-12T10:32
> **Current Phase**: 4-hotfix (completed)
> **Status**: RAG chunking hotfix verified

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 4-hotfix — RAG Chunking Hotfix (completed)
- **Status**: 2 plans executed and verified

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
Phase 4-hotfix (RAG Chunking Fix) executed and verified:
- Plan 4h.1: Upgraded HierarchicalChunker → HybridChunker (max_tokens=1024, merge_peers=True, contextualize())
- Plan 4h.2: Wired reranker_top_n (10 → 20) from settings into writer agent
- Verification: 321 chunks from lets-go.pdf, avg 216 words (was ~10-20), contextual headings present

## Next Steps
1. `/plan 4` — Plan Phase 4: Course Delivery & Free Tier
2. `/execute 4` — Execute Phase 4

## Blockers
- None