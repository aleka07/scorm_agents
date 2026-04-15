# Plan 2.3 Summary: Adaptive Summarization

## What Was Done
Created `src/scorm_agents/ingestion/summarizer.py` with:
- `DocumentSummary` dataclass (doc_id, doc_name, summary, toc, method)
- `summarize_document()` — auto-selects single-shot (≤100K tokens) vs map-reduce
- Map-reduce: parallel section summarization via `asyncio.gather`, then reduce
- Language-preserving prompts (critical for Russian/multilingual docs)
- `_parse_summary_response()` splits structured LLM output into summary + TOC

## Verification
```
$ uv run python -c "from scorm_agents.ingestion.summarizer import DocumentSummary, summarize_document, SINGLE_SHOT_THRESHOLD; print(f'Threshold: {SINGLE_SHOT_THRESHOLD} tokens'); print('Summarizer OK')"
Threshold: 100000 tokens
Summarizer OK
```
