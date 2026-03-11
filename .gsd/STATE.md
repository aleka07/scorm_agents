# STATE.md — Project Memory

> **Last Updated**: 2026-03-11T17:10
> **Current Phase**: 5 (planning)
> **Status**: Phase 5 planned — 2 plans created

## Current Position
- **Milestone**: v1.1 — Observability & UX
- **Phase**: 5 — Integration Testing & Verification (planning complete)
- **Status**: 2 plans created, ready for execution

## What Is Done
- Phase 1 ✅ Complete: Pipeline transparency / progress visibility
- Phase 2 ✅ Complete: Langfuse integration — all LLM/embedding/tool calls traced
- Phase 3 ✅ Complete: User-defined course goals
  - Plan 3.1 (wave 1): `--goal` CLI flag + `build_system_prompt()` + architect prompt injection
  - Plan 3.2 (wave 2): Interactive goal prompt + 4 unit tests (23 total tests pass)
- Phase 4 ✅ Complete: Light theme for SCORM courses
  - Plan 4.1: CSS design tokens rewritten (warm off-white, deep charcoal text, teal accents)
  - WCAG AA contrast verified programmatically — all color pairs pass 4.5:1
- Phase 5 📋 Planned:
  - Plan 5.1 (wave 1): V1.1 integration test suite — 6 offline tests
  - Plan 5.2 (wave 2): Live E2E pipeline with `--langfuse` + `--goal` + visual verification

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

## Next Steps
1. `/execute 5` — Execute Phase 5

## Blockers
- None