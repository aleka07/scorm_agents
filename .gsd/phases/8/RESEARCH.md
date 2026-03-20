---
phase: 8
level: 2
researched_at: 2026-03-20
---

# Phase 8 Research — Chunk Quality & LLM Config

## Questions Investigated

1. How to filter non-educational chunks (bibliography, references) at ingestion time?
2. How does Docling Serve formula enrichment work and what is the exact API parameter?
3. What is the correct approach for increasing `llm_max_tokens` and what are the risks?
4. Can we use `with_structured_output` for the heading classifier?

## Findings

### 1. LLM Heading Classifier (Task 8.1)

**Current state**: `summarizer.py` already has a `SKIP_HEADINGS` set (L32-40) that skips chunks with headings matching "references", "bibliography", "table of contents" etc. — BUT only during the _map-reduce grouping phase_, not during ingestion. Chunks with these headings are still indexed in ChromaDB and retrieved by the Writer.

**Proposed approach**: After obtaining chunks from Docling, extract unique `headings[0]` values. Make one LLM call with `with_structured_output(HeadingClassification)` asking the model to classify which headings are NOT educational content (bibliography, author bios, forewords, acknowledgements, etc.). Filter those chunks before ChromaDB indexing.

**LangChain `with_structured_output`**: Verified via Context7 and web search:
```python
from pydantic import BaseModel, Field
from langchain_openai import ChatOpenAI

class HeadingClassification(BaseModel):
    """Classification of document headings."""
    skip_headings: list[str] = Field(
        description="Headings that do NOT contain educational content"
    )

llm = ChatOpenAI(model="...", base_url="...")
structured_llm = llm.with_structured_output(HeadingClassification, method="json_schema")
result = structured_llm.invoke("Which headings are non-educational?...")
```

**vLLM compatibility**: vLLM supports `guided_json` for structured outputs via the OpenAI-compatible API. LangChain's `method="json_schema"` maps to this. Tested with Qwen2.5 series, should work with Qwen3.5-122B.

**Risk**: ADR-031 deferred structured outputs — "Not tested with Qwen3.5-122B". This is a single simple schema (one field: `list[str]`), so the risk is low. We should add a fallback to manual JSON parsing if structured output fails.

**Integration point**: `pipeline.py`, between chunk collection (L196/L233) and ChromaDB indexing (L265). Filter chunks where `headings[0]` is in the LLM-determined skip list. Save `skip_headings` in the document's summary JSON for audit.

**Sources:**
- [LangChain structured outputs docs](https://docs.langchain.com/oss/python/langchain/structured-output)
- [vLLM structured outputs](https://docs.vllm.ai/en/latest/features/structured_outputs/)
- ADR-031 (deferred, but schema is trivial)

**Recommendation**: Use `with_structured_output` with `method="json_schema"` and a fallback to regex JSON parsing. Keep the existing `SKIP_HEADINGS` set as a hardcoded baseline — the LLM classifier adds dynamic filtering on top.

---

### 2. Docling Formula Enrichment (Task 8.2)

**Current state**: `docling_client.py:_submit_task()` (L124-149) sends flat form-data to `/v1/chunk/hybrid/file/async`. Currently does NOT include formula enrichment.

**API parameter**: Verified via Context7 (docling-serve docs) and web search:
- **Docling library** (local): `PdfPipelineOptions.do_formula_enrichment = True`
- **Docling Serve** (remote API): `convert_do_formula_enrichment` as flat form-data string `"true"`

This follows the same naming convention as other parameters we already use:
- `convert_do_ocr: "true"` ✅ (already in our code)
- `convert_do_picture_description: "false"` ✅ (already in our code)
- `convert_do_formula_enrichment: "true"` ← **new**

The Docling Serve usage docs confirm the `convert_` prefix pattern for pipeline options sent as flat form-data.

**Known issues** (from GitHub issues search):
- [Issue #1886](https://github.com/docling-project/docling/issues/1886): Memory leak when `do_formula_enrichment=True` — the `CodeFormula` model causes 100% memory usage. **Mitigation**: We already call `clear_converters()` after each doc batch (ADR-043), which should flush the formula model too.
- [Issue #2374](https://github.com/docling-project/docling/issues/2374): LaTeX spacing bug — characters separated by spaces in output. This is a docling bug, not controllable from our side. May affect chunk quality.
- [Issue #2478](https://github.com/docling-project/docling/issues/2478): Formula enrichment can cause hangs with `document_timeout`. Our async polling handles this naturally (we poll until done or timeout).

**Impact**: PUA characters (\\uf06d, \\uf028 etc.) in PDF formulas will be replaced with LaTeX representations. This improves chunk quality for STEM documents. For non-STEM documents, the parameter is a no-op (no formulas detected).

**Change required**: Add one line to `_submit_task()` form data:
```python
"convert_do_formula_enrichment": "true",
```

**Sources:**
- [Docling enrichments docs](https://docling-project.github.io/docling/usage/enrichments/)
- [Docling Serve usage.md](https://github.com/docling-project/docling-serve/blob/main/docs/usage.md)
- Context7: `/docling-project/docling-serve` and `/docling-project/docling`

**Recommendation**: Add the parameter. Monitor processing time increase on first re-ingest. The `clear_converters()` call should prevent the memory leak issue.

---

### 3. LLM max_tokens + Thinking Mode (Task 8.3)

**Current state**: `config.py` (L30):
```python
llm_max_tokens: int = 8192
llm_enable_thinking: bool = False  # ADR-010
```

**Context from vLLM KI**: The model patterns KI documents that thinking models need at least 8192 `max_tokens` for standard analysis, and up to 32000 for complex orchestration. The `<think>` block can consume 10k+ tokens before the final answer.

**Proposed change**: Increase `llm_max_tokens` from 8192 to 16384. This gives the model more budget for lesson content generation (the longest output task — Writer generates ~3-5k tokens of educational content per lesson). With thinking mode off, 16384 is generous. If thinking mode is ever enabled for specific calls, the budget needs to be even higher — but we can handle that per-call.

**Note on thinking mode**: The roadmap says "thinking mode" but ADR-010 explicitly disabled it. The current `llm_enable_thinking: bool = False` stays as-is. The `max_tokens` increase is independent — it helps even without thinking by allowing longer lesson content.

**Risk**: Higher `max_tokens` means more VRAM for KV cache on vLLM. With Qwen3.5-122B already running, this is a concern. However, `max_tokens` is a per-request limit, not a pre-allocated buffer — vLLM allocates KV cache dynamically.

**Recommendation**: Change `llm_max_tokens` default from 8192 to 16384. Leave `llm_enable_thinking` as `False`. This is a one-line config change.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Heading classifier method | `with_structured_output(method="json_schema")` + fallback | vLLM supports `guided_json`, LangChain wraps it. Simple schema (`list[str]`) minimizes risk. |
| Formula enrichment parameter | `convert_do_formula_enrichment: "true"` in form-data | Matches existing naming convention, confirmed by Docling Serve docs |
| max_tokens value | 8192 → 16384 | More budget for lesson generation without excessive VRAM cost |
| Thinking mode | Leave disabled (ADR-010) | Not part of Phase 8 scope |
| Integration point for heading filter | Between chunk collection and ChromaDB indexing in `pipeline.py` | Filters before indexing = cleaner database |

## Patterns to Follow

- **Flat form-data**: Docling Serve expects `convert_*` parameters as string values in multipart form data (not JSON body)
- **Structured output fallback**: Always have a manual JSON parsing fallback when using `with_structured_output`, in case vLLM rejects the schema
- **Keep hardcoded baselines**: `SKIP_HEADINGS` set in `summarizer.py` stays as a fast filter; LLM classifier adds intelligence on top

## Anti-Patterns to Avoid

- **No per-chunk LLM calls**: Classifying each chunk individually would be N calls. Classifying headings is 1 call for all unique headings (~10-50 headings per document).
- **Don't enable thinking mode globally**: Per ADR-010 and the vLLM KI, thinking mode significantly increases token usage. Only enable per-call if needed.

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| langchain-openai | existing | `with_structured_output` for heading classifier |
| pydantic | existing | `HeadingClassification` schema |

No new dependencies needed — everything uses existing packages.

## Risks

- **`with_structured_output` failure with Qwen3.5-122B**: vLLM's `guided_json` may behave differently with the specific model quant. **Mitigation**: Fallback to standard JSON prompt + `_parse_json_response()`.
- **Formula enrichment memory leak (docling #1886)**: `clear_converters()` should handle it. **Mitigation**: Monitor container memory during re-ingest.
- **Formula enrichment spacing bug (docling #2374)**: LaTeX output may have incorrect spacing. **Mitigation**: Accept as-is; still better than PUA characters. Can post-process LaTeX in future if needed.
- **Processing time increase**: Formula enrichment adds a model pass per page. **Mitigation**: Async polling handles longer processing naturally.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
- [x] Risks documented
- [x] Verified API formats via Context7 and web search
