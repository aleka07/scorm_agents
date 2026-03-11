---
phase: 1
plan: 1
wave: 1
---

# Plan 1.1: Progress Module — Structured Events + Console Reporter

## Objective
Create a reusable `progress` module that defines typed progress events and a rich console reporter. This is the foundation that all pipeline stages will emit structured updates through — replacing ad-hoc `typer.echo` calls with a formal event system.

## Context
- .gsd/SPEC.md
- src/scorm_agents/config.py
- src/scorm_agents/cli.py (current output patterns)
- src/scorm_agents/pipeline.py (current `on_progress` callback)

## Tasks

<task type="auto">
  <name>Create progress event types</name>
  <files>src/scorm_agents/progress.py [NEW]</files>
  <action>
    Create `src/scorm_agents/progress.py` with:

    1. An `enum StageType` with values: `INGESTION`, `ARCHITECT`, `CONTENT_GENERATION`, `ASSESSMENT`, `PACKAGING`
    2. A `@dataclass ProgressEvent` with fields:
       - `stage: StageType` — which pipeline stage
       - `status: str` — one of "started", "progress", "completed", "error"
       - `message: str` — human-readable description
       - `detail: dict | None` — structured data (lesson name, token count, timing, etc.)
       - `timestamp: float` — time.time() auto-set
       - `elapsed: float | None` — elapsed time for "completed" events
    3. A `ProgressCallback = Callable[[ProgressEvent], None]` type alias
    4. A helper `create_stage_tracker(stage: StageType, callback: ProgressCallback)` that returns a context-manager-like object or simple helper functions (`start()`, `update(msg, detail)`, `complete(detail)`) that auto-calculate elapsed time

    Keep it dependency-free (stdlib only) — no `rich` dependency. The reporter is separate.
  </action>
  <verify>python -c "from scorm_agents.progress import ProgressEvent, StageType, ProgressCallback; print('OK')"</verify>
  <done>Module imports clean, ProgressEvent and StageType are accessible, StageTracker can be instantiated</done>
</task>

<task type="auto">
  <name>Create console reporter</name>
  <files>src/scorm_agents/progress.py</files>
  <action>
    Add a `ConsoleReporter` class to the same `progress.py` module:

    1. `ConsoleReporter` implements `ProgressCallback` protocol
    2. On "started" events: prints a header banner (e.g. `═══ Stage: Document Ingestion ═══`)
    3. On "progress" events: prints indented updates with emoji prefixes
    4. On "completed" events: prints ✅ with elapsed time
    5. On "error" events: prints ❌ with error message
    6. Internally tracks per-stage start times for elapsed calculation
    7. Has a `summary()` method that prints a final table of all stages with timing

    Use only `typer.echo` (or plain `print`) for output — no external deps.
    Use the same emoji patterns currently in cli.py for consistency.
  </action>
  <verify>python -c "from scorm_agents.progress import ConsoleReporter; r = ConsoleReporter(); print('OK')"</verify>
  <done>ConsoleReporter callable with ProgressEvent, prints formatted output to stdout</done>
</task>

## Success Criteria
- [ ] `ProgressEvent` dataclass with all fields defined
- [ ] `StageType` enum covers all 5 pipeline stages
- [ ] `ConsoleReporter` produces readable, structured output
- [ ] No new external dependencies added
- [ ] Module importable without side effects
