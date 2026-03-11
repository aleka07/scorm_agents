# STATE.md — Project Memory

> **Last Updated**: 2026-03-11T15:40
> **Current Phase**: 3 (planned)
> **Status**: Phase 3 plans created — ready for execution

## Current Position
- **Milestone**: v1.1 — Observability & UX
- **Phase**: 3 — User-Defined Course Goals / Topic Guidance
- **Status**: 📋 PLANNED — 2 plans, 2 waves, 4 tasks

## What Is Done
- Phase 1 ✅ Complete: Pipeline transparency / progress visibility
- Phase 2 ✅ Complete: Langfuse integration — all LLM/embedding/tool calls traced
- Phase 3 📋 Planned:
  - Plan 3.1 (wave 1): `--goal` CLI flag + architect agent prompt injection (2 tasks)
  - Plan 3.2 (wave 2): Interactive goal prompt + 4 unit tests (2 tasks)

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

## Next Steps
1. `/execute 3` — Execute Phase 3 (both waves)
2. `/verify 3` — Verify with real pipeline run

## Blockers
- None
