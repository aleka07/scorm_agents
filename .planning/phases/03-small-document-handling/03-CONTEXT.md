# Phase 3: Small Document Handling - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Implement adaptive document chunking that detects small compliance/safety documents and switches to complete preservation mode with larger chunks (1000 tokens), no heading-based filtering, and 100% content inclusion. Small documents are defined as: <20 pages OR <10000 words.

Scope: Document ingestion layer only — detection logic, adaptive chunking strategy, and configuration. Does NOT include UI changes or bot integration (covered in Phase 4).

</domain>

<decisions>
## Implementation Decisions

### Document Size Detection
- **D-01:** Use HYBRID detection approach — page count when available, word count as fallback
- **D-02:** Page count sourced from Docling document metadata (available for PDFs)
- **D-03:** Word count calculated from extracted text (universal fallback for all formats)
- **D-04:** Threshold: 20 pages OR 10000 words (user-selected high threshold for aggressive preservation)
- **D-05:** Document is "small" if EITHER threshold is met (page count <20 OR word count <10000)

### Chunking Strategy for Small Documents
- **D-06:** Standard mode: max_tokens=512, merge_peers=True, heading filter enabled
- **D-07:** Small doc mode (complete preservation):
  - max_tokens=1000 (SCORM_SMALL_DOC_CHUNK_TOKENS)
  - merge_peers=False (no peer merging to preserve all content)
  - heading filter DISABLED (keep all sections including TOC, References, Appendix)
- **D-08:** Strategy selection happens during ingestion, before chunking begins
- **D-09:** No overlap between chunks (overlap=0) in complete preservation mode

### Configuration
- **D-10:** ALL parameters configurable via environment variables with SCORM_ prefix
- **D-11:** `SCORM_SMALL_DOC_PAGE_THRESHOLD` — page count threshold (default: 20)
- **D-12:** `SCORM_SMALL_DOC_WORD_THRESHOLD` — word count threshold (default: 10000)
- **D-13:** `SCORM_SMALL_DOC_CHUNK_TOKENS` — chunk size for small docs (default: 1000)
- **D-14:** `SCORM_COMPLETE_PRESERVATION_MODE` — master toggle: "auto" | "always" | "never"
  - "auto" — detect and switch automatically (default)
  - "always" — always use complete preservation mode
  - "never" — never use complete preservation (standard chunking for all docs)

### Logging and Observability
- **D-15:** Add metadata fields to IngestionResult dataclass:
  - `detected_as_small: bool` — whether document triggered small doc mode
  - `detection_method: Literal["page_count", "word_count", "none"]` — which method was used
  - `chunking_strategy: Literal["standard", "complete_preservation"]` — which strategy applied
- **D-16:** Log at INFO level when small document detected: "Document {name}: {pages} pages / {words} words → detected as small, using complete preservation mode"
- **D-17:** Include chunking metrics in IngestionResult for testing: total_chunks, strategy_used

### Integration Points
- **D-18:** Detection happens in `ingest_documents()` before calling `chunk_document()`
- **D-19:** Pass strategy flag through to `chunk_document()` and `_convert_and_chunk_sync()`
- **D-20:** Strategy metadata flows through to stored chunks (metadata field `chunking_strategy`)

### Testing Strategy
- **D-21:** Test with real small documents from `tests/fixtures/` (compliance/safety documents)
- **D-22:** Verify 100% content preservation: compare input word count vs. sum of chunk text lengths
- **D-23:** Test both detection methods: PDF with page metadata, DOCX without (word count only)

### the agent's Discretion
- Exact implementation of word counting (include/exclude whitespace, punctuation handling)
- Whether to cache size detection results for re-ingestion
- Log message formatting and additional debug fields

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — CONT-01 through CONT-06 requirements
- `.planning/ROADMAP.md` — Phase 3 scope and dependencies

### Existing Ingestion Implementation
- `src/scorm_agents/ingestion/chunker.py` — HybridChunker wrapper, chunk_document() function
- `src/scorm_agents/ingestion/pipeline.py` — ingest_documents() orchestrator
- `src/scorm_agents/config.py` — Settings class with existing chunk_max_tokens, chunk_merge_peers

### Related Decisions (Prior Phases)
- Phase 1: D-12 through D-14 — Configuration via Pydantic Settings with SCORM_ prefix
- Phase 2: D-01 — YAML-based configuration structure (apply same pattern if needed)

### Code Conventions
- `.planning/codebase/CONVENTIONS.md` — Python 3.12, Pydantic patterns, logging
- `.planning/codebase/ARCHITECTURE.md` — Ingestion layer architecture

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Settings class** (`config.py`): Add new fields following existing pattern
- **HybridChunker** (`chunker.py`): Already supports max_tokens and merge_peers parameters
- **IngestionResult** (`pipeline.py`): Extend dataclass with strategy metadata fields
- **Progress tracker** (`pipeline.py`): Use for logging detection decisions

### Established Patterns
- **Configuration**: Pydantic Settings with env_prefix="SCORM_"
- **Chunking**: chunk_document() receives max_tokens and merge_peers parameters
- **Logging**: Module-level logger, INFO level for operational decisions
- **Dataclasses**: IngestionResult for structured return values

### Integration Points
- **pipeline.py:165** — ingest_documents() entry point, add detection logic here
- **pipeline.py:60-71** — _convert_and_chunk_sync() — pass strategy parameters
- **chunker.py:19-25** — chunk_document() — accept strategy override parameters
- **config.py:44-46** — Add small doc settings adjacent to existing chunk settings

### Files to Modify
1. `src/scorm_agents/config.py` — Add small document settings (4 new fields)
2. `src/scorm_agents/ingestion/pipeline.py` — Add detection logic, pass strategy to chunker
3. `src/scorm_agents/ingestion/chunker.py` — Accept and apply strategy parameters
4. Tests — New test file for small document detection and preservation

</code_context>

<specifics>
## Specific Requirements

### Environment Variables
```bash
# Small Document Detection
SCORM_SMALL_DOC_PAGE_THRESHOLD=20        # Page count threshold
SCORM_SMALL_DOC_WORD_THRESHOLD=10000     # Word count threshold

# Chunking Strategy for Small Docs
SCORM_SMALL_DOC_CHUNK_TOKENS=1000        # Chunk size in tokens

# Master Toggle
SCORM_COMPLETE_PRESERVATION_MODE=auto    # auto | always | never
```

### IngestionResult Extension
```python
@dataclass
class IngestionResult:
    total_documents: int
    total_chunks: int
    summaries: list[EducationalProfile]
    # NEW FIELDS:
    small_doc_detection: dict[str, dict]  # doc_id -> {detected_as_small, method, strategy}
```

### Detection Logic Pseudocode
```python
if settings.complete_preservation_mode == "always":
    use_complete_preservation = True
elif settings.complete_preservation_mode == "never":
    use_complete_preservation = False
else:  # auto
    pages = get_page_count(doc_metadata)  # None if unavailable
    words = count_words(extracted_text)
    
    is_small = (pages is not None and pages < threshold_pages) or \
               (words < threshold_words)
    use_complete_preservation = is_small
```

</specifics>

<deferred>
## Deferred Ideas

### Reviewed Todos (not folded)
None — discussion stayed within phase scope.

### Future Phase Ideas
- **Phase 4 (Guidance)**: Manual override via bot command `/mode preservation` (GUID series)
- **Phase 5 (Integration)**: End-to-end test with small compliance document
- **v2 enhancement**: Content importance scoring — mark critical sections that MUST be preserved

</deferred>

---

*Phase: 03-small-document-handling*
*Context gathered: 2026-03-31*
