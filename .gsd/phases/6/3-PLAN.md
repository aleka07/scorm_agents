---
phase: 6
plan: 3
wave: 2
---

# Plan 6.3: Docker Build Verify & Live E2E Smoke Test

## Objective
Validate that the Docker image builds successfully and the full pipeline works end-to-end against live infrastructure. This is the final verification gate before declaring the bot launch-ready.

## Context
- `Dockerfile` — multi-stage build
- `docker-compose.yml` — bot service definition
- `tests/test_e2e_pipeline.py` — existing CLI E2E test
- `.gsd/STATE.md` — environment config

## Tasks

<task type="auto">
  <name>Docker build and image validation</name>
  <files>Dockerfile, docker-compose.yml</files>
  <action>
    1. Run `docker compose build` and verify it succeeds
    2. Run a quick container with `--entrypoint bash` to verify:
       - Python packages installed correctly
       - `scorm-agents` CLI entry point available
       - Source code present at expected paths
    3. Verify the image doesn't contain dev dependencies (pytest etc.)
    
    Do NOT start the actual bot (requires BOT_TOKEN) — just validate the image is correct.
  </action>
  <verify>docker compose build 2>&1 | tail -5</verify>
  <done>Docker image builds successfully; entry point and dependencies verified</done>
</task>

<task type="checkpoint:human-verify">
  <name>Live E2E smoke test via Telegram</name>
  <files>tests/test_e2e_pipeline.py</files>
  <action>
    With the bot running (already running in terminal), perform a manual smoke test:
    
    1. Open Telegram, go to @digitalegiz_lms_bot
    2. Send `/start` — verify welcome + contact request (or menu if already registered)
    3. Tap "📚 Создать курс" — verify upload instructions
    4. Upload a small test PDF (< 5 pages)
    5. Tap "✅ Готово" — verify job enqueued, progress messages appear
    6. Wait for completion — verify ZIP delivered
    7. Tap "📊 Мои курсы" — verify course appears in history
    8. Tap download button — verify re-download works
    9. Send `/help` — verify help text
    10. Send a free-text message — verify LLM responds
    
    Also run the existing CLI E2E test:
    ```bash
    uv run pytest tests/test_e2e_pipeline.py -v -m e2e
    ```
  </action>
  <verify>Manual verification + screenshot of completed flow</verify>
  <done>Full flow works: registration → upload → generation → delivery → re-download</done>
</task>

## Success Criteria
- [ ] Docker image builds successfully
- [ ] Image contains correct packages and entry point
- [ ] Live bot responds to all commands correctly
- [ ] Full flow (upload → generation → delivery) works end-to-end
- [ ] "My Courses" shows history and re-download works
