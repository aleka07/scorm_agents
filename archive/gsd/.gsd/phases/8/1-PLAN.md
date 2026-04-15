---
phase: 8
plan: 1
wave: 1
---

# Plan 8.1: LLM Heading Classifier + Formula Enrichment

## Objective
Filter non-educational chunks (bibliography, references, acknowledgements) at ingestion time via an LLM heading classifier, and enable Docling formula enrichment for LaTeX conversion of PUA-encoded equations.

## Context
- .gsd/SPEC.md
- .gsd/phases/8/RESEARCH.md
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/docling_client.py
- src/scorm_agents/ingestion/summarizer.py (SKIP_HEADINGS reference)
- src/scorm_agents/clients/llm.py
- src/scorm_agents/config.py

## Tasks

<task type="auto">
  <name>8.1a — LLM heading classifier in pipeline.py</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    Add a new async function `_classify_headings` that:
    1. Extracts unique `headings[0]` from all chunks for a document
    2. Builds a prompt listing all unique headings and asking the LLM to identify which ones do NOT contain educational content (e.g. "References", "Bibliography", "Acknowledgements", "Author Bio", "Index")
    3. Uses `llm.with_structured_output(HeadingClassification, method="json_schema")` where `HeadingClassification` is a Pydantic model with a single field `skip_headings: list[str]`
    4. Wraps the call in try/except — if structured output fails, falls back to standard `ainvoke` + `_parse_json_response` from summarizer
    5. Merges the LLM result with the existing hardcoded `SKIP_HEADINGS` set from summarizer.py

    Define `HeadingClassification` as a Pydantic BaseModel at module level in pipeline.py:
    ```python
    from pydantic import BaseModel, Field

    class HeadingClassification(BaseModel):
        """LLM classification of non-educational headings."""
        skip_headings: list[str] = Field(
            default_factory=list,
            description="Headings that do NOT contain educational content"
        )
    ```

    Add a new function:
    ```python
    async def _classify_headings(
        llm: ChatOpenAI,
        chunks: list[DocumentChunk],
        callbacks: list | None = None,
    ) -> set[str]:
        """Classify document headings via LLM to identify non-educational ones."""
        ...
    ```

    Then in `ingest_documents()`, AFTER chunk collection (after L215 for remote, L254 for local) and BEFORE ChromaDB indexing (L265), add:
    ```python
    # Filter non-educational chunks via LLM heading classifier
    for doc_id, (doc_name, toc_entries, chapters, doc_chunks) in doc_extractions.items():
        skip = await _classify_headings(llm, doc_chunks, callbacks)
        if skip:
            before = len(doc_chunks)
            doc_chunks = [c for c in doc_chunks if not (c.headings and c.headings[0] in skip)]
            doc_extractions[doc_id] = (doc_name, toc_entries, chapters, doc_chunks)
            logger.info("Filtered %d/%d chunks for %s (skip headings: %s)", before - len(doc_chunks), before, doc_name, skip)
    # Rebuild all_chunks after filtering
    all_chunks = []
    for _, (_, _, _, dc) in doc_extractions.items():
        all_chunks.extend(dc)
    ```

    IMPORTANT: The llm instance is created at L283 currently and used for summarization at L284-293. Move the `llm = create_llm(settings, callbacks=callbacks)` call BEFORE the heading classification step. The summarization code can reuse the same llm instance.

    Save `skip_headings` in the EducationalProfile by passing it through to `summarize_document`. Add an optional `skip_headings` parameter to `summarize_document` and store it in the profile's `educational_summary` dict under key `"skip_headings"`.

    Avoid:
    - Do NOT remove the existing SKIP_HEADINGS set in summarizer.py — it serves a different purpose (map-reduce grouping)
    - Do NOT make per-chunk LLM calls — one call per document with ALL unique headings
    - Do NOT block on structured output failure — graceful fallback to empty set
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.pipeline import _classify_headings, HeadingClassification; print('OK')"</verify>
  <done>_classify_headings function exists, HeadingClassification Pydantic model importable, pipeline integrates the filter between chunk collection and ChromaDB indexing</done>
</task>

<task type="auto">
  <name>8.1b — Formula enrichment in docling_client.py</name>
  <files>src/scorm_agents/ingestion/docling_client.py</files>
  <action>
    Add `"convert_do_formula_enrichment": "true"` to the form data dict in `_submit_task()` method (L133-145).

    Place it after the existing `convert_do_picture_description` line:
    ```python
    "convert_do_picture_description": "false",
    "convert_do_formula_enrichment": "true",
    ```

    This follows the exact same `convert_` prefix naming convention confirmed by Docling Serve API docs.

    Avoid:
    - Do NOT change any other parameters
    - Do NOT make this configurable via env var — it should always be on for STEM documents and is a no-op for non-STEM
  </action>
  <verify>uv run python -c "
import inspect
from scorm_agents.ingestion.docling_client import DoclingServeClient
src = inspect.getsource(DoclingServeClient._submit_task)
assert 'convert_do_formula_enrichment' in src, 'Missing formula enrichment param'
print('OK')
"</verify>
  <done>_submit_task sends convert_do_formula_enrichment: "true" in form-data</done>
</task>

## Success Criteria
- [ ] `_classify_headings` function exists and is called during ingestion
- [ ] HeadingClassification Pydantic model with `skip_headings: list[str]` field
- [ ] Fallback to empty set if structured output fails
- [ ] `convert_do_formula_enrichment: "true"` in _submit_task form-data
- [ ] Existing 280 tests still pass
