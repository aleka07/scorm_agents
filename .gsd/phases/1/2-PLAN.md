---
phase: 1
plan: 2
wave: 2
---

# Plan 1.2: Wire Progress Reporting into Pipeline & CLI

## Objective
Replace all ad-hoc `typer.echo` progress output in the CLI with the structured `ConsoleReporter` from Plan 1.1. Thread `ProgressCallback` through every pipeline stage so each emits typed events: per-document ingestion steps, per-lesson content generation, per-lesson assessment, and packaging. The CLI becomes a thin shell that delegates output to the reporter.

## Context
- .gsd/SPEC.md
- src/scorm_agents/progress.py (created in Plan 1.1)
- src/scorm_agents/cli.py
- src/scorm_agents/pipeline.py
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/writer/agent.py
- src/scorm_agents/assessment/agent.py
- src/scorm_agents/scorm/packager.py

## Tasks

<task type="auto">
  <name>Thread ProgressCallback through pipeline stages</name>
  <files>
    src/scorm_agents/pipeline.py
    src/scorm_agents/ingestion/pipeline.py
    src/scorm_agents/scorm/packager.py
  </files>
  <action>
    1. **ingestion/pipeline.py**: Replace the internal `log()` helper with calls to `ProgressCallback`.
       - Emit `started` on enter, `progress` for each document conversion/embedding/summary step, `completed` on exit with timing and counts
       - Include `detail` dicts: `{"doc_name": ..., "chunks": N}` for conversion, `{"total_chunks": N}` for embedding, etc.
       - Keep the `on_progress` parameter but change type from `Callable[[str], None]` to `ProgressCallback`

    2. **pipeline.py**: Instrument `process_lesson` and `run_pipeline`.
       - `run_pipeline` accepts `ProgressCallback` (not `Callable[[str], None]`)
       - Before each lesson, emit `progress` with `{"lesson": title, "module": module_title, "status": "writing"}`
       - After write_lesson completes, emit `progress` with `{"lesson": title, "status": "assessment"}`
       - After assessment completes, emit `progress` with `{"lesson": title, "status": "done"}`
       - On completion, emit `completed` with `{"total_lessons": N, "total_questions": N}`
       - Thread the callback through PipelineState and LessonState TypedDicts

    3. **scorm/packager.py**: Add optional `on_progress: ProgressCallback` parameter.
       - Emit `started` on entry
       - Emit `progress` for manifest generation, static copy, and each HTML render
       - Emit `completed` with `{"zip_path": ..., "size_mb": ..., "total_scos": N}`
  </action>
  <verify>
    uv run python -c "
from scorm_agents.pipeline import run_pipeline
from scorm_agents.ingestion.pipeline import ingest_documents
from scorm_agents.scorm.packager import package_course
import inspect
# Verify on_progress parameter exists in all three
assert 'on_progress' in inspect.signature(run_pipeline).parameters
assert 'on_progress' in inspect.signature(ingest_documents).parameters
assert 'on_progress' in inspect.signature(package_course).parameters
print('OK: all accept on_progress')
"
  </verify>
  <done>All three pipeline functions accept `on_progress: ProgressCallback`, signatures verified</done>
</task>

<task type="auto">
  <name>Rewrite CLI to use ConsoleReporter</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    1. Replace the inline `progress()` closure with a `ConsoleReporter` instance
    2. Remove all stage-specific `typer.echo` calls in `create()` — the reporter handles formatting
    3. Keep initial config echo (docs, output, mastery) as-is (those aren't stage progress)
    4. Pass `reporter` (or `reporter.handle`) to each pipeline call as `on_progress`
    5. After all stages, call `reporter.summary()` to print the final timing table
    6. Keep error handling (`except IngestionError`, etc.) — on error, emit an error event to the reporter before raising `typer.Exit`
    7. The `package` command and `health` command remain unchanged (they don't use the pipeline)

    Expected output format:
    ```
    📄 Documents: ./docs
    📦 Output: ./output
    🎯 Mastery: 70%

    ═══ Stage 1/4: Document Ingestion ═══
      📄 Converting: policy.pdf
        → 142 chunks
      📄 Converting: handbook.docx
        → 89 chunks
      🔢 Embedding 231 chunks...
      📊 Indexing in ChromaDB...
      📝 Generating summaries...
    ✅ Ingestion complete (45.2s) — 2 docs, 231 chunks

    ═══ Stage 2/4: Course Structure Design ═══
      🤖 Architect Agent analyzing documents...
    ✅ Structure approved (12.3s) — 3 modules, 8 lessons

    ═══ Stage 3/4: Content & Assessment ═══
      ✏️  Writing: Module 1 > Introduction (1/8)
      ✅ Written + assessed: Introduction
      ✏️  Writing: Module 1 > Safety Rules (2/8)
      ...
    ✅ Content complete (3m 24s) — 8 lessons, 32 questions

    ═══ Stage 4/4: SCORM Packaging ═══
      📦 Generating imsmanifest.xml
      🎨 Rendering 8 lesson pages...
      📦 Creating ZIP...
    ✅ Package complete (2.1s) — course.zip (1.42 MB)

    ════════════════════════════════════
     Pipeline Summary
    ════════════════════════════════════
     Ingestion      45.2s
     Architecture   12.3s
     Content        3m 24s
     Packaging       2.1s
     ────────────────────
     Total          4m 24s
    ════════════════════════════════════

    🎉 Done! Upload course.zip to your LMS.
    ```
  </action>
  <verify>uv run scorm-agents create --help</verify>
  <done>CLI `create` command uses ConsoleReporter, --help runs clean, no plain echo for stage output</done>
</task>

<task type="auto">
  <name>Add unit test for progress module</name>
  <files>tests/test_progress.py [NEW]</files>
  <action>
    Create `tests/test_progress.py` with tests:
    1. `test_progress_event_creation` — verify ProgressEvent populates all fields
    2. `test_stage_tracker_lifecycle` — verify start/update/complete flow with timing
    3. `test_console_reporter_captures_events` — use a mock to verify ConsoleReporter receives and formats events
    4. `test_summary_includes_all_stages` — verify summary prints timing for all completed stages

    These are pure unit tests that require no external services.
  </action>
  <verify>uv run pytest tests/test_progress.py -v</verify>
  <done>All tests pass, progress module verified in isolation</done>
</task>

## Success Criteria
- [ ] All pipeline stages emit structured ProgressEvents
- [ ] CLI `create` output matches the expected format (structured, per-stage, with timing)
- [ ] CLI `create --help` runs cleanly (no import errors from new module)
- [ ] Unit tests pass for the progress module
- [ ] No regressions in existing E2E test (uv run pytest tests/test_e2e_pipeline.py)
