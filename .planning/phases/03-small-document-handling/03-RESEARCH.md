# Phase 3: Small Document Handling - Research

**Researched:** 2026-03-31
**Domain:** Document Ingestion - Adaptive Chunking & Complete Preservation Mode
**Confidence:** HIGH

## Summary

This phase implements adaptive document chunking that detects small compliance/safety documents and switches to "complete preservation mode" - ensuring 100% content inclusion with larger chunks (1000 tokens), no heading-based filtering, and zero overlap. This is critical for regulatory documents where every sentence matters.

The implementation spans three main areas:
1. **Document Size Detection**: Hybrid approach using Docling's page count metadata (for PDFs) with word count as universal fallback
2. **Adaptive Chunking Strategy**: Dynamic switching between standard mode (512 tokens, merge_peers=True, heading filter ON) and complete preservation mode (1000 tokens, merge_peers=False, heading filter OFF)
3. **Configuration & Observability**: Environment variable-based configuration with comprehensive logging and metadata tracking

**Primary recommendation**: Implement detection logic in `ingest_documents()` before chunking begins, pass strategy parameters through both local and remote conversion paths, extend `IngestionResult` with detection metadata, and add comprehensive tests with real small documents.

## User Constraints (from CONTEXT.md)

### Locked Decisions (MUST implement)
- **D-01:** Use HYBRID detection — page count when available, word count as fallback
- **D-02:** Page count sourced from Docling document metadata (available for PDFs)
- **D-03:** Word count calculated from extracted text (universal fallback)
- **D-04:** Threshold: 20 pages OR 10000 words (high threshold for aggressive preservation)
- **D-05:** Document is "small" if EITHER threshold is met (page count <20 OR word count <10000)
- **D-06:** Standard mode: max_tokens=512, merge_peers=True, heading filter enabled
- **D-07:** Small doc mode: max_tokens=1000, merge_peers=False, heading filter DISABLED
- **D-10:** ALL parameters configurable via environment variables with SCORM_ prefix
- **D-14:** `SCORM_COMPLETE_PRESERVATION_MODE` — master toggle: "auto" | "always" | "never"
- **D-18:** Detection happens in `ingest_documents()` before calling `chunk_document()`
- **D-19:** Pass strategy flag through to `chunk_document()` and `_convert_and_chunk_sync()`

### the agent's Discretion
- Exact implementation of word counting (include/exclude whitespace, punctuation handling)
- Whether to cache size detection results for re-ingestion
- Log message formatting and additional debug fields

### Deferred Ideas (OUT OF SCOPE)
- Phase 4 (Guidance): Manual override via bot command `/mode preservation`
- Phase 5 (Integration): End-to-end test with small compliance document
- v2 enhancement: Content importance scoring — mark critical sections that MUST be preserved

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| CONT-01 | Detect small documents (<10 pages or <5000 words) | Docling provides `result.input.page_count` and `len(doc.pages)` — use hybrid approach with word count fallback |
| CONT-02 | For small documents: use larger chunks (min 1000 tokens) with 0 overlap | HybridChunker accepts `max_tokens` parameter — pass 1000 for small docs |
| CONT-03 | For small documents: include 100% of content in course | Disable heading filter (skip `_classify_headings()`), set `merge_peers=False` to prevent content loss |
| CONT-04 | Add configuration flag `COMPLETE_PRESERVATION_MODE` | Pydantic Settings with `Literal["auto", "always", "never"]` field |
| CONT-05 | Document threshold is configurable via env var | Add `SCORM_SMALL_DOC_PAGE_THRESHOLD` and `SCORM_SMALL_DOC_WORD_THRESHOLD` to Settings |
| CONT-06 | Add logging for chunking strategy selection | INFO level log: "Document {name}: {pages} pages / {words} words → detected as small, using complete preservation mode" |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Docling | Latest | Document conversion & metadata extraction | Provides `result.input.page_count` and `len(doc.pages)` for PDF page count |
| HybridChunker | Latest | Token-aware document chunking | Already in use, supports `max_tokens` and `merge_peers` parameters |
| pydantic-settings | Latest | Environment-based configuration | Project standard for all config management |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pytest | 7.x+ | Test framework | For unit and integration tests |
| pytest-asyncio | 0.21+ | Async test support | Required for async pipeline tests |

### Version verification:
```bash
# Verify Docling capabilities
python -c "from docling.document_converter import DocumentConverter; print('Docling available')"
python -c "from docling.chunking import HybridChunker; print('HybridChunker available')"

# Verify pydantic-settings
python -c "from pydantic_settings import BaseSettings; print('pydantic-settings available')"
```

## Architecture Patterns

### Recommended Integration Flow
```
ingest_documents()
  ├── Document Discovery
  ├── Smart Skip Check
  ├── FOR each document:
  │   ├── detect_document_size()  ← NEW: hybrid detection
  │   │   ├── Get page_count from result.input.page_count (PDFs)
  │   │   ├── OR calculate word_count from extracted text
  │   │   └── Return detection metadata
  │   ├── Determine chunking strategy (standard vs complete_preservation)
  │   ├── Log detection decision
  │   └── Pass strategy to conversion
  ├── Convert & Chunk (local or remote path)
  │   └── Apply strategy parameters (max_tokens, merge_peers)
  ├── Store chunks with metadata (chunking_strategy field)
  └── Return IngestionResult with detection metadata
```

### Detection Logic Pattern
```python
def detect_document_size(
    doc_result,
    doc_text: str,
    settings: Settings
) -> tuple[bool, str, dict]:
    """
    Returns: (is_small, detection_method, metadata_dict)
    """
    # Method 1: Page count from Docling metadata (PDFs)
    pages = None
    if hasattr(doc_result, 'input') and hasattr(doc_result.input, 'page_count'):
        pages = doc_result.input.page_count
    elif hasattr(doc_result, 'document') and hasattr(doc_result.document, 'pages'):
        pages = len(doc_result.document.pages)
    
    # Method 2: Word count from extracted text (fallback)
    words = len(doc_text.split())  # Simple whitespace split
    
    # Detection logic: OR condition
    is_small = False
    method = "none"
    
    if pages is not None and pages < settings.small_doc_page_threshold:
        is_small = True
        method = "page_count"
    elif words < settings.small_doc_word_threshold:
        is_small = True
        method = "word_count"
    
    metadata = {
        "pages": pages,
        "words": words,
        "page_threshold": settings.small_doc_page_threshold,
        "word_threshold": settings.small_doc_word_threshold,
    }
    
    return is_small, method, metadata
```

### Strategy Selection Pattern
```python
def select_chunking_strategy(
    settings: Settings,
    is_small: bool
) -> tuple[int, bool, bool]:
    """
    Returns: (max_tokens, merge_peers, use_heading_filter)
    """
    mode = settings.complete_preservation_mode
    
    if mode == "always":
        use_preservation = True
    elif mode == "never":
        use_preservation = False
    else:  # auto
        use_preservation = is_small
    
    if use_preservation:
        return (
            settings.small_doc_chunk_tokens,  # 1000
            False,  # merge_peers
            False,  # use_heading_filter
        )
    else:
        return (
            settings.chunk_max_tokens,  # 512
            settings.chunk_merge_peers,  # True
            True,  # use_heading_filter
        )
```

### Anti-Patterns to Avoid
- **Detection AFTER chunking**: Page count and word count must be calculated BEFORE chunking begins, not after
- **Hardcoded thresholds**: Don't hardcode 20 pages/10000 words — use settings with defaults
- **Modifying global state**: Don't store detection state globally; pass strategy as parameters
- **Skipping detection in remote path**: Both local (CPU) and remote (Docling Serve) paths must use same detection logic

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Document page count | Custom PDF parser | Docling's `result.input.page_count` | Docling already extracts accurate PDF metadata |
| Word counting | Complex regex/tokenizer | Python `str.split()` | Simple whitespace split is sufficient for threshold detection |
| Chunking strategy | Custom chunker logic | HybridChunker with parameters | Already handles token limits, peer merging, heading context |
| Configuration management | Manual env var parsing | pydantic-settings | Type validation, defaults, env_prefix handling |
| Metadata storage | Custom database schema | ChromaDB metadata fields | Already used for doc_id, doc_name — add chunking_strategy |

**Key insight:** The existing architecture already supports parameterized chunking — we just need to add detection logic to choose the right parameters.

## Runtime State Inventory

This phase involves code/config changes only — no external runtime state to inventory.

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | ChromaDB chunks will have new `chunking_strategy` metadata field | Code edit: Update metadata dict in `store.add_chunks()` |
| Live service config | Docling Serve API unchanged | None — existing endpoints support max_tokens/merge_peers |
| OS-registered state | None | None — no OS-level registrations |
| Secrets/env vars | New env vars for configuration | Code edit: Add to Settings class, document in .env.example |
| Build artifacts | None | None — pure code changes |

## Common Pitfalls

### Pitfall 1: Inconsistent Detection Between Local and Remote Paths
**What goes wrong:** Detection logic implemented only in local path (CPU) but not in remote path (Docling Serve), causing different behavior based on which converter is used.

**Why it happens:** The pipeline has two conversion paths (local via `create_converter()` and remote via `DoclingServeClient`). Detection added to only one path causes inconsistency.

**How to avoid:** 
- Add detection logic in `ingest_documents()` BEFORE the `if use_remote:` branch
- Calculate document size from the file path first (page count via quick PDF header read or word count via text extraction)
- Pass the pre-determined strategy to both paths

**Warning signs:** Tests pass locally but fail in production with Docling Serve; different chunk counts for same document depending on deployment.

### Pitfall 2: Word Count Accuracy for Non-Latin Scripts
**What goes wrong:** Simple `split()` counting works poorly for languages without whitespace (e.g., Chinese, Japanese) or produces inflated counts for highly inflected languages.

**Why it happens:** `str.split()` relies on whitespace, which may not accurately reflect "words" in all languages.

**How to avoid:**
- Russian and Kazakh (target languages) use whitespace between words — `split()` is adequate
- For this phase, simple `split()` is acceptable per discretion area
- Document the limitation: word count is approximate threshold, not precise measurement

**Warning signs:** Russian documents with 9500 words counted as 12000 due to punctuation attachment; documents near threshold behaving inconsistently.

### Pitfall 3: Heading Filter Bypass Not Applied
**What goes wrong:** Small documents still have educational sections filtered out because `_classify_headings()` runs regardless of preservation mode.

**Why it happens:** The heading classification happens in a loop over all documents, not checking if each document is in preservation mode.

**How to avoid:**
- Track `doc_chunking_strategy` per document in `doc_extractions` dict
- Skip `_classify_headings()` for documents in complete preservation mode
- OR run classification but don't apply filtering for preservation docs

**Warning signs:** Small compliance document missing References or Appendix sections in generated course.

### Pitfall 4: Metadata Not Stored with Chunks
**What goes wrong:** Can't verify which strategy was used for each document after ingestion completes.

**Why it happens:** Forgetting to add `chunking_strategy` field to ChromaDB metadata.

**How to avoid:**
- Extend metadata dict in `store.add_chunks()` call
- Include both `chunking_strategy` ("standard" | "complete_preservation") and `detected_as_small` (bool)

**Warning signs:** Tests can't verify preservation mode was applied; debugging requires re-running ingestion.

## Code Examples

### Verified patterns from official sources:

#### 1. Docling Page Count Extraction
```python
# Source: Context7 /docling-project/docling
from docling.document_converter import DocumentConverter

converter = DocumentConverter()
result = converter.convert("document.pdf")

# Method 1: Input metadata (most reliable for PDFs)
page_count = result.input.page_count

# Method 2: Document pages (works for all formats that have page info)
doc = result.document
page_count = len(doc.pages) if hasattr(doc, 'pages') else None
```

#### 2. HybridChunker Configuration
```python
# Source: src/scorm_agents/ingestion/chunker.py (existing code)
from docling.chunking import HybridChunker

# Standard mode
chunker_standard = HybridChunker(
    tokenizer="Qwen/Qwen3-Embedding-8B",
    max_tokens=512,
    merge_peers=True,
)

# Complete preservation mode
chunker_preservation = HybridChunker(
    tokenizer="Qwen/Qwen3-Embedding-8B",
    max_tokens=1000,
    merge_peers=False,  # Don't merge peers — keep all chunks separate
)
```

#### 3. Pydantic Settings with Literal Type
```python
# Source: Context7 /pydantic/pydantic-settings
from typing import Literal
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SCORM_",
        case_sensitive=False,
    )
    
    # Existing fields...
    
    # NEW: Small document handling
    complete_preservation_mode: Literal["auto", "always", "never"] = "auto"
    small_doc_page_threshold: int = 20
    small_doc_word_threshold: int = 10000
    small_doc_chunk_tokens: int = 1000
```

#### 4. IngestionResult Extension
```python
# Source: src/scorm_agents/ingestion/pipeline.py (to be extended)
from dataclasses import dataclass, field
from typing import Literal

@dataclass
class IngestionResult:
    total_documents: int
    total_chunks: int
    summaries: list[EducationalProfile]
    # NEW FIELDS:
    small_doc_detection: dict[str, dict] = field(default_factory=dict)
    # Format: {doc_id: {"detected_as_small": bool, "method": str, "pages": int|None, "words": int}}
```

#### 5. Detection Integration in Pipeline
```python
# Source: Pattern from src/scorm_agents/ingestion/pipeline.py
async def ingest_documents(...):
    # ... existing code ...
    
    for file_path in new_files:
        # NEW: Detection before conversion
        doc_id = file_path.stem
        
        # Quick text extraction for word count
        # (For PDFs: use pdfinfo or PyPDF2 for fast page count)
        # (For DOCX/PPTX: extract text and count words)
        
        is_small, method, metadata = detect_document_size(...)
        
        # Select strategy
        max_tokens, merge_peers, use_filter = select_chunking_strategy(settings, is_small)
        
        # Log decision
        logger.info(
            "Document %s: %s pages / %s words → %s",
            file_path.name,
            metadata.get("pages", "N/A"),
            metadata["words"],
            "complete preservation mode" if is_small else "standard mode"
        )
        
        # Pass strategy to conversion
        if use_remote:
            result = await client.convert_and_chunk(
                file_path,
                max_tokens=max_tokens,
                merge_peers=merge_peers,
            )
        else:
            result, chunks = await asyncio.to_thread(
                _convert_and_chunk_sync,
                converter,
                file_path,
                max_tokens,
                merge_peers,
            )
        
        # Store detection metadata
        doc_extractions[doc_id] = (doc_name, toc_entries, chapters, chunks, is_small, method)
    
    # Skip heading filter for preservation mode docs
    for doc_id, (doc_name, toc_entries, chapters, chunks, is_small, method) in doc_extractions.items():
        if is_small:
            # Skip classification for small docs
            continue
        # ... existing classification code ...
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Fixed chunk size for all docs | Adaptive chunking based on doc size | Phase 3 | Compliance docs now preserve 100% content |
| Heading filter always on | Optional heading filter | Phase 3 | TOC/References kept for small docs |
| merge_peers always True | merge_peers=False for preservation | Phase 3 | No content loss from aggressive merging |

**Deprecated/outdated:**
- None — this is a new feature

## Open Questions

1. **Word Count Accuracy for Mixed Content**
   - What we know: Russian/Kazakh use whitespace separation — `split()` is adequate
   - What's unclear: Documents with tables, code blocks, or mixed content may have inflated word counts
   - Recommendation: Document that word count is approximate; thresholds should have buffer (e.g., 10000 vs strict 10000)

2. **PDF Page Count for Scanned PDFs**
   - What we know: `result.input.page_count` works for programmatic PDFs
   - What's unclear: Scanned/image-based PDFs may not have reliable page metadata
   - Recommendation: Fall back to word count for any PDF where page count is unavailable or suspicious (e.g., page_count == 0)

3. **Performance Impact of Pre-Chunking Text Extraction**
   - What we know: We need text to count words before chunking
   - What's unclear: Double text extraction (once for counting, once for chunking) may slow ingestion
   - Recommendation: For PDFs, use fast metadata-only extraction for page count; defer word count to chunk text if page count unavailable

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Docling | Page count extraction | ✓ | Latest | Word count only |
| PyPDF2/pdfinfo | Fast PDF page count (optional) | ✓ | — | Use Docling |
| pytest | Testing | ✓ | 7.x | — |
| pytest-asyncio | Async testing | ✓ | 0.21+ | — |
| Real small documents | Testing CONT-04 | ✓ | tests/fixtures/ | Create synthetic docs |

**Missing dependencies with no fallback:**
- None

**Missing dependencies with fallback:**
- None

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 7.x with pytest-asyncio |
| Config file | pytest.ini (implicit) |
| Quick run command | `pytest tests/test_small_document_handling.py -x -v` |
| Full suite command | `pytest tests/ -k "small or chunk or ingest" --tb=short` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| CONT-01 | Detect small documents | unit | `pytest tests/test_small_document_handling.py::TestDocumentSizeDetection -x` | ❌ Wave 0 |
| CONT-02 | Use larger chunks for small docs | integration | `pytest tests/test_small_document_handling.py::TestChunkingStrategy -x` | ❌ Wave 0 |
| CONT-03 | 100% content preservation | integration | `pytest tests/test_small_document_handling.py::TestContentPreservation -x` | ❌ Wave 0 |
| CONT-04 | Configuration flag works | unit | `pytest tests/test_small_document_handling.py::TestConfiguration -x` | ❌ Wave 0 |
| CONT-05 | Thresholds configurable | unit | `pytest tests/test_small_document_handling.py::TestConfigurableThresholds -x` | ❌ Wave 0 |
| CONT-06 | Logging for strategy selection | unit | `pytest tests/test_small_document_handling.py::TestLogging -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_small_document_handling.py -x`
- **Per wave merge:** `pytest tests/ -k "small" --tb=short`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_small_document_handling.py` — covers CONT-01 through CONT-06
- [ ] Test fixtures: small PDF (<20 pages) and small DOCX (<10000 words)
- [ ] Configuration tests for env var handling

**Note:** Real documents exist in `tests/fixtures/ru/sample_ru.docx` and `tests/fixtures/kk/sample_kk.pdf` — verify if these meet "small" criteria or create additional fixtures.

## Sources

### Primary (HIGH confidence)
- **Context7 /docling-project/docling** — Page count via `result.input.page_count` and `len(doc.pages)`
- **Context7 /pydantic/pydantic-settings** — BaseSettings configuration with env_prefix and Literal types
- **src/scorm_agents/ingestion/chunker.py** — HybridChunker usage with max_tokens and merge_peers
- **src/scorm_agents/ingestion/pipeline.py** — Ingestion flow and integration points
- **src/scorm_agents/config.py** — Existing Settings patterns

### Secondary (MEDIUM confidence)
- **Existing test patterns in tests/** — Test structure and fixture usage
- **03-CONTEXT.md** — User decisions and constraints
- **REQUIREMENTS.md** — CONT-01 through CONT-06 requirements

### Tertiary (LOW confidence)
- None — all findings verified with primary sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — Docling and pydantic-settings are established project dependencies
- Architecture: HIGH — Clear integration points identified in existing code
- Pitfalls: MEDIUM-HIGH — Based on existing code patterns and common async/conversion issues

**Research date:** 2026-03-31
**Valid until:** 60 days (stable dependencies)

## Files to Modify (from CONTEXT.md)

1. `src/scorm_agents/config.py` — Add 4 new Settings fields
2. `src/scorm_agents/ingestion/pipeline.py` — Add detection logic, pass strategy to chunker
3. `src/scorm_agents/ingestion/chunker.py` — Accept and apply strategy parameters
4. `.env.example` — Document new environment variables
5. `tests/test_small_document_handling.py` — New comprehensive test file
