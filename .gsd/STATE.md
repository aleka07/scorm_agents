# STATE.md — Project Memory

> **Last Updated**: 2026-03-11T17:35
> **Current Phase**: 5 (complete)
> **Status**: Milestone v1.1 complete — all 5 phases done

## Current Position
- **Milestone**: v1.1 — Observability & UX ✅ Complete
- **Phase**: 5 — Integration Testing & Verification (complete)
- **Status**: All phases verified and complete

## What Is Done
- Phase 1 ✅ Complete: Pipeline transparency / progress visibility
- Phase 2 ✅ Complete: Langfuse integration — all LLM/embedding/tool calls traced
- Phase 3 ✅ Complete: User-defined course goals
  - Plan 3.1 (wave 1): `--goal` CLI flag + `build_system_prompt()` + architect prompt injection
  - Plan 3.2 (wave 2): Interactive goal prompt + 4 unit tests (23 total tests pass)
- Phase 4 ✅ Complete: Light theme for SCORM courses
  - Plan 4.1: CSS design tokens rewritten (warm off-white, deep charcoal text, teal accents)
  - WCAG AA contrast verified programmatically — all color pairs pass 4.5:1
- Phase 5 ✅ Complete: Integration testing & verification
  - Plan 5.1 (wave 1): 6 offline integration tests — all pass (29 total)
  - Plan 5.2 (wave 2): Live E2E with `lets-go.pdf` — 3 modules, 10 lessons, 77 questions, 11m 32s
  - Bug fix: `_from_dict` now handles string objectives from LLM
  - Langfuse traces confirmed in dashboard
  - Light theme ZIP validated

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
1. `/complete-milestone` — Mark milestone v1.1 as complete

## Blockers
- None