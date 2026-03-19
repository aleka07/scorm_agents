# STATE.md — Project Memory

> **Last Updated**: 2026-03-19T17:18
> **Current Phase**: 4 — Metric Reporting & CI (planning complete)
> **Status**: Ready for execution

## Current Position
- **Milestone**: v5.0 — Retrieval Quality Evaluation
- **Phase**: 4 — Metric Reporting & CI (planned)
- **Status**: Ready for execution

## Plans Created
- **1.1**: Golden Dataset Generation Script & Infrastructure (wave 1) ✅
- **1.2**: Golden Dataset Population & Validation (wave 2) ✅
- **2.1**: Metrics Module & Evaluation Harness (wave 1) ✅
- **2.2**: Pytest Integration & Evaluation Test (wave 2) ✅
- **3.1**: Baseline Runner Script & Report Generation (wave 1) ✅
- **3.2**: Execute Baseline & Validate Report (wave 2) ✅
- **4.1**: Enhanced Report Generation with Per-Query Breakdown (wave 1)
- **4.2**: CI Pytest Integration & Threshold Gates (wave 2)

## Completed Milestones
- **v1.0** — MVP CLI ✅ (2026-03-11) — archived in `.gsd/milestones/v1.0-mvp-cli/`
- **v1.1** — Observability & UX ✅ (2026-03-11) — archived in `.gsd/milestones/v1.1-observability-ux/`
- **v2.0** — Telegram Bot Client ✅ (2026-03-12) — archived in `.gsd/milestones/v2.0-telegram-bot/`
- **v3.0** — Smart Pipeline & Interactive Syllabus ✅ (2026-03-17) — archived in `.gsd/milestones/v3.0-smart-pipeline/`
- **v4.0** — RAG Quality Overhaul ✅ (2026-03-19) — archived in `.gsd/milestones/v4.0-rag-quality-overhaul/`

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
Phase 4 (Metric Reporting & CI) planned. 2 plans created across 2 waves.
- Plan 4.1: Enhanced report generation — extract reporting module, per-query breakdown in Markdown
- Plan 4.2: CI pytest integration — threshold gates, structural validation, regression detection

## Next Steps
1. `/execute 4` — run all plans