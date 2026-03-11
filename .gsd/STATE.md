# STATE.md — Project Memory

> **Last Updated**: 2026-03-11T18:45
> **Current Phase**: 2 (completed)
> **Status**: All tasks verified

## Current Position
- **Milestone**: v2.0 — Telegram Bot Client
- **Phase**: 2 — LLM Conversational Layer (completed)
- **Status**: 2 plans executed, 5 tasks complete, live-tested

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
Phase 2 executed successfully. 2 plans, 5 tasks across 2 waves.
- Wave 1: `bot/agent.py` (stream_response), `handlers/conversation.py` (streaming handler), main.py wiring, BotSettings LLM config
- Wave 2: ConversationStates, routing guards, 9 unit tests
- Fix: model name corrected to full vLLM path, Settings extra='ignore'
- Live test: bot streams LLM responses in Telegram ✅

## Next Steps
1. `/plan 3` — Plan Phase 3 (Document Upload & Pipeline Integration)
2. `/execute 3` — Execute Phase 3

## Blockers
- None