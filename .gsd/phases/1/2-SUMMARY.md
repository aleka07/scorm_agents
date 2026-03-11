# Plan 1.2 Summary: Wire Progress Reporting into Pipeline & CLI

## Completed
- `src/scorm_agents/ingestion/pipeline.py` — Replaced `Callable[[str], None]` with `ProgressCallback`; replaced `log()` helper with `StageTracker` calls emitting structured events with detail dicts
- `src/scorm_agents/pipeline.py` — Changed `on_progress` to `ProgressCallback`; added `StageTracker` for content generation stage with timing and question counts
- `src/scorm_agents/scorm/packager.py` — Added `on_progress: ProgressCallback` parameter; emits events for manifest, render, ZIP steps with size/SCO detail
- `src/scorm_agents/cli.py` — Replaced all ad-hoc `typer.echo` stage output with `ConsoleReporter` instance; removed `_format_elapsed` (now in `progress.py`); calls `reporter.summary()` for final timing table
- `tests/test_progress.py` [NEW] — 8 unit tests covering ProgressEvent creation, StageTracker lifecycle, context manager, error handling, ConsoleReporter formatting, and summary table

## Verification
```
$ uv run python -c "from scorm_agents.pipeline import run_pipeline; from scorm_agents.ingestion.pipeline import ingest_documents; from scorm_agents.scorm.packager import package_course; import inspect; assert 'on_progress' in inspect.signature(run_pipeline).parameters; assert 'on_progress' in inspect.signature(ingest_documents).parameters; assert 'on_progress' in inspect.signature(package_course).parameters; print('OK: all accept on_progress')"
OK: all accept on_progress

$ uv run scorm-agents create --help
Usage: scorm-agents create [OPTIONS]
  --docs, --output, --config, --mastery-score, --verbose, --help

$ uv run pytest tests/test_progress.py -v
8 passed in 0.08s
```
