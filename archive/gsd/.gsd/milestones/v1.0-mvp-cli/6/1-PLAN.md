---
phase: 6
plan: 1
wave: 1
---

# Plan 6.1: Error Handling & Progress Reporting

## Objective
Add robust error handling and improved progress reporting to the CLI pipeline so that failures are reported clearly and the user can see timing and stage progress during long-running runs.

## Context
- .gsd/SPEC.md
- src/scorm_agents/cli.py
- src/scorm_agents/pipeline.py
- src/scorm_agents/config.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/writer/agent.py
- src/scorm_agents/assessment/agent.py

## Tasks

<task type="auto">
  <name>Create error hierarchy and retry utility</name>
  <files>src/scorm_agents/errors.py</files>
  <action>
    Create a new `errors.py` module with:
    - `ScormAgentsError(Exception)` — base error
    - `IngestionError(ScormAgentsError)` — document processing failures
    - `LLMError(ScormAgentsError)` — LLM/embedding/reranker call failures
    - `PackagingError(ScormAgentsError)` — SCORM packaging failures
    - `ConfigError(ScormAgentsError)` — configuration/connectivity issues
    - `retry_async(fn, max_retries=3, backoff=1.0)` — async retry decorator with exponential backoff for transient errors (httpx.ConnectError, httpx.TimeoutException, etc.)
    
    Wire the retry decorator into `write_lesson()` and `generate_lesson_assessment()` LLM calls.
    
    Do NOT wrap every function — only the LLM/embedding API calls that may transiently fail.
  </action>
  <verify>uv run python -c "from scorm_agents.errors import ScormAgentsError, LLMError, retry_async; print('OK')"</verify>
  <done>errors.py importable, retry_async is an async decorator</done>
</task>

<task type="auto">
  <name>Add error handling and timing to CLI</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    Wrap each stage in the `create` command with try/except using the error hierarchy:
    - Stage 1 (Ingestion): catch `IngestionError`, show which document failed
    - Stage 2 (Architect): catch `LLMError`, show connection issue
    - Stage 3 (Pipeline): catch `LLMError`, show which lesson failed
    - Stage 4 (Packaging): catch `PackagingError`, show template error
    - Top-level catch for `ScormAgentsError` with user-friendly message
    
    Add `time.time()` stage timing:
    - Print elapsed time after each stage: "Stage 1 completed in 42.3s"
    - Print total elapsed at the end: "Total pipeline time: 5m 32s"
    
    Add a `--verbose` flag that sets logging to DEBUG level.
    
    Do NOT add rich/tqdm — keep using plain typer.echo (consistent with existing style).
  </action>
  <verify>uv run scorm-agents create --docs /nonexistent/path 2>&1 | grep "❌"</verify>
  <done>CLI shows user-friendly errors, stage timing displayed, --verbose flag works</done>
</task>

## Success Criteria
- [ ] Import `from scorm_agents.errors import *` works
- [ ] CLI shows clear error when docs directory doesn't exist
- [ ] CLI shows timing for each stage
- [ ] `--verbose` flag enables debug logging
- [ ] Existing test `uv run pytest tests/test_scorm_packaging.py` still passes
