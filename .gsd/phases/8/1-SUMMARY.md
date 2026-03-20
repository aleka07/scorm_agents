## Plan 8.1 Summary

### Tasks Completed
- **8.1a — LLM heading classifier**: Added `HeadingClassification` Pydantic model and `_classify_headings()` async function in `pipeline.py`. Integrates between chunk collection and ChromaDB indexing. Uses `with_structured_output` with fallback to hardcoded `SKIP_HEADINGS`. Per-document skip_headings tracked and passed to `summarize_document`.
- **8.1b — Formula enrichment**: Added `convert_do_formula_enrichment: "true"` to `_submit_task()` form data in `docling_client.py`.

### Files Modified
- `src/scorm_agents/ingestion/pipeline.py` — HeadingClassification model, _classify_headings function, pipeline integration
- `src/scorm_agents/ingestion/docling_client.py` — formula enrichment parameter
- `src/scorm_agents/ingestion/summarizer.py` — skip_headings parameter added to summarize_document
