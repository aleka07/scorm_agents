# Plan 2.4 Summary: Ingestion Orchestrator & CLI Integration

## What Was Done

### pipeline.py
Created `src/scorm_agents/ingestion/pipeline.py` with:
- `IngestionResult` dataclass (total_documents, total_chunks, summaries)
- `ingest_documents()` — full orchestration: discover → convert → chunk → embed → store → summarize
- Sequential Docling conversion (CPU-bound), async embedding + summarization
- Summaries saved as JSON to `data/summaries/` for Architect Agent
- Progress callback for CLI display

### cli.py
Updated `create` command:
- Validates docs directory exists before proceeding
- Runs `ingest_documents()` with progress output
- Reports ingestion results (doc count, chunk count, summary method per doc)

### ingestion/__init__.py
Updated public API with: `ingest_documents`, `IngestionResult`, `DocumentSummary`

## Verification
```
$ uv run python -c "from scorm_agents.ingestion.pipeline import ingest_documents, IngestionResult; print('Pipeline OK')"
Pipeline OK

$ uv run scorm-agents create --help
Usage: scorm-agents create [OPTIONS]
  --docs PATH, --output PATH, --config PATH, --mastery-score INTEGER
```
