---
phase: 3
level: 3
researched_at: 2026-03-17
---

# Phase 3 Research — Hierarchical Summarization

## Questions Investigated

1. How should chunks be grouped by heading, and what edge cases exist (no heading, very large groups, skip-worthy groups)?
2. What is the optimal parallelism strategy for ~120 concurrent LLM map calls?
3. What should the Map prompt produce, and what schema should `HeadingSummary` use?
4. What should the Reduce prompt produce, and how does the output integrate with the current `EducationalProfile` dataclass?
5. How should we change `summarize_document()` signature and the pipeline call site?
6. Should heading summaries be saved for future query expansion, and in what format?

---

## Findings

### 1. Chunk Grouping by Heading

**Current data model**: `DocumentChunk` has `headings: list[str]` — hierarchical heading path from Docling's `HybridChunker`. Example: `["Chapter 1", "Section 1.2", "Subsection 1.2.1"]`.

**Grouping key**: `chunk.headings[0]` (top-level heading). For chunks with no headings, use `"__no_heading__"` as sentinel.

**Stats from proposal** (`digital_twin_book.pdf`):
- ~120 unique heading groups
- Largest group: 108 chunks ("Определение ЦД и эволюция термина")
- Average group: ~16 chunks

**Edge cases to handle**:

| Case | Strategy |
|------|----------|
| `headings == []` | Group under `"__no_heading__"`; include in map but down-weight in reduce |
| Group with < 3 chunks | Merge with adjacent group (same parent heading) or include as-is (small prompt cost) |
| Very large group (> 50 chunks) | Concatenated text may exceed context window; sub-split at ~80K tokens, map each sub-split, then merge sub-summaries |
| Skip-worthy headings | Auto-skip groups matching patterns: "Список источников", "Библиография", "Используемые источники", "References", "Bibliography" |

**Implementation**: Simple `defaultdict(list)` grouping in `summarizer.py`:

```python
from collections import defaultdict

SKIP_HEADINGS = {"список источников", "библиография", "используемые источники", 
                 "references", "bibliography", "содержание", "table of contents"}

def _group_chunks_by_heading(chunks: list[DocumentChunk]) -> dict[str, list[DocumentChunk]]:
    groups: dict[str, list[DocumentChunk]] = defaultdict(list)
    for chunk in chunks:
        key = chunk.headings[0] if chunk.headings else "__no_heading__"
        if key.lower().strip() in SKIP_HEADINGS:
            continue
        groups[key].append(chunk)
    return dict(groups)
```

**Key decision**: Use `headings[0]` (not full heading path) for grouping. More granular grouping (e.g., `headings[:2]`) produces too many tiny groups. `headings[0]` gives ~120 groups which is ideal for parallelism.

---

### 2. Parallelism Strategy for Map Phase

**Problem**: ~120 heading groups × 1 LLM call each. Sequential would take ~120 × 5s = 10 min. Need parallel, but can't fire all 120 simultaneously — vLLM continuous batching handles concurrency well, but we should bound it to avoid request queue blowup.

**Approach**: `asyncio.Semaphore` with concurrency limit.

```python
SUMMARIZE_CONCURRENCY = 10  # config field

async def _map_heading_summaries(
    llm: ChatOpenAI,
    groups: dict[str, list[DocumentChunk]],
    concurrency: int = 10,
    callbacks: list | None = None,
) -> list[HeadingSummary]:
    sem = asyncio.Semaphore(concurrency)
    
    async def process_group(heading: str, chunks: list[DocumentChunk]):
        async with sem:
            return await _summarize_heading_group(llm, heading, chunks, callbacks)
    
    tasks = [process_group(h, cs) for h, cs in groups.items()]
    return await asyncio.gather(*tasks)
```

**Config field**: Add `summarize_concurrency: int = 10` to `Settings`. This allows tuning based on vLLM GPU capacity.

**Estimated performance**: 
- ~120 groups / 10 concurrency = 12 batches
- ~5 sec per LLM call = ~60 sec total map phase
- + 1 reduce call (~10 sec) = ~70 sec total
- vs. current ~5 sec (single call, but poor quality)

---

### 3. Map Prompt and HeadingSummary Schema

**Map prompt** (per heading group):

```
Проанализируй следующий раздел документа.

Раздел: "{heading}"
Содержание:
{concatenated chunk texts}

Извлеки в JSON:
{
  "key_topics": ["тема 1", "тема 2", ...],
  "definitions": [{"term": "...", "definition": "..."}],
  "key_facts": ["факт 1", "факт 2"],
  "summary": "2-3 предложения о содержании раздела"
}
```

**Language handling**: The prompt should be in the same language as the document (currently Russian). Since the existing writer prompt already has a `language_instruction` pattern (`writer/agent.py`), we should use a similar approach. For now, the Russian prompt is fine — the system is primarily used with Russian documents.

**HeadingSummary dataclass**:

```python
@dataclass
class HeadingSummary:
    heading: str
    chunk_count: int
    key_topics: list[str]
    definitions: list[dict[str, str]]  # [{"term": "...", "definition": "..."}]
    key_facts: list[str]
    summary: str
```

**Context window concern**: For the largest group (108 chunks × ~512 tokens = ~55K tokens), this fits within Qwen3.5-122B's 131K context. If a group somehow exceeds ~80K tokens, sub-split and summarize in two passes, then merge.

**JSON parsing**: Reuse the existing `_parse_json_response()` function already in `summarizer.py`.

---

### 4. Reduce Prompt and EducationalProfile Integration

**Reduce prompt**:

```
На основе анализа разделов документа "{doc_name}", создай educational profile.

Разделы и их ключевые темы:
{formatted heading summaries — heading: summary + topics}

Выдай JSON:
{
  "target_audience": "...",
  "global_description": "...",
  "core_topics": [...],
  "extractable_skills": [...],
  "key_terms_glossary": [{"term": "...", "definition": "..."}]
}
```

**Output integration**: The reduce output produces the same 4 fields as the current `EducationalProfile.educational_summary` dict, **plus** a new `key_terms_glossary` field. This is additive — no breaking change.

**EducationalProfile changes**:
- Add `heading_summaries: list[dict]` field (serialized `HeadingSummary` list)
- Change `method: str` from `"hybrid_bc"` to `"map_reduce"`
- `chapters` field remains unchanged (still saved for chapter-based tools in Architect Agent)

---

### 5. Signature Change for summarize_document()

**Current signature**:
```python
async def summarize_document(
    llm, doc_id, doc_name, toc_entries, chapters, summaries_dir, callbacks=None
) -> EducationalProfile
```

**New signature** — add `chunks` parameter:
```python
async def summarize_document(
    llm, doc_id, doc_name, toc_entries, chapters, chunks, summaries_dir,
    concurrency=10, callbacks=None
) -> EducationalProfile
```

**Pipeline call site change** (`pipeline.py:227-233`):
- Currently builds `doc_extractions: dict[str, tuple[str, list[TocEntry], list[Chapter]]]`
- Need to also track `list[DocumentChunk]` per doc  
- Both the remote and local paths already have `all_chunks` but as a flat list. Need per-doc chunk mapping:

```python
# In pipeline.py, alongside doc_extractions:
doc_chunks: dict[str, list[DocumentChunk]] = defaultdict(list)
# In the convert loop, after all_chunks.extend(chunks):
doc_chunks[doc_id] = chunks  # or result.chunks for remote path
```

Then pass `doc_chunks[doc_id]` to `summarize_document()`.

---

### 6. Heading Summaries Persistence (Query Expansion Bonus)

**Format**: Save `{doc_id}_heading_summaries.json` alongside the educational profile in `summaries_dir`:

```json
{
  "doc_id": "digital_twin_book",
  "heading_count": 118,
  "summaries": [
    {
      "heading": "Определение ЦД и эволюция термина",
      "chunk_count": 108,
      "key_topics": ["определение цифрового двойника", "эволюция термина"],
      "definitions": [{"term": "Цифровой двойник", "definition": "..."}],
      "key_facts": ["факт 1"],
      "summary": "..."
    }
  ]
}
```

**Future use**: Phase 4 (Architect–Writer heading pass-through) can load these summaries. The Architect Agent can search them to identify which headings are relevant for each lesson, enabling two-stage retrieval (heading-level → chunk-level) as described in the proposal.

**Decision**: Save heading summaries JSON now (it's a side-effect of the map phase, costs nothing extra). Phase 4+ will consume them.

Also embed heading summaries into the `EducationalProfile` JSON output so it's all in one file:

```json
{
  "doc_id": "...",
  "doc_name": "...",
  "native_toc": [...],
  "educational_summary": {...},
  "heading_summaries": [...],
  "chapters": {...},
  "method": "map_reduce"
}
```

---

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Grouping key | `chunk.headings[0]` | Top-level heading gives ~120 groups — ideal granularity |
| Skip headings | Pattern-match bibliographies, ToC | These contribute nothing to educational profile |
| Concurrency | `asyncio.Semaphore(10)`, configurable | Balances throughput vs. vLLM request queue pressure |
| Map output | `HeadingSummary` dataclass with topics, definitions, facts, summary | Structured for both reduce and future query expansion |
| Reduce output | Same `educational_summary` dict + `key_terms_glossary` | Backward compatible with current profile consumers |
| Large group handling | Sub-split at ~80K tokens, merge sub-summaries | Prevents context window overflow for extreme cases |
| Heading summaries | Saved in profile JSON + separate index file | Zero-cost side-product; enables Phase 4 two-stage retrieval |
| Signature change | Add `chunks` + `concurrency` params to `summarize_document()` | Minimal pipeline change; chunks already available in pipeline |
| Config | Add `summarize_concurrency: int = 10` to Settings | Env-overridable via `SCORM_SUMMARIZE_CONCURRENCY` |

## Patterns to Follow

- **Semaphore-bounded gather**: Always use `asyncio.Semaphore` for fan-out LLM calls; never fire unbounded
- **Structured JSON extraction**: Continue reusing `_parse_json_response()` for all LLM JSON parsing
- **Additive schema changes**: New fields in `EducationalProfile`, never remove existing fields
- **Config-driven parallelism**: Concurrency limits in `config.py` with `SCORM_` env prefix

## Anti-Patterns to Avoid

- **Unbounded asyncio.gather**: Don't fire 120 concurrent LLM requests; vLLM handles batching but HTTP connection pools have limits
- **String-based heading matching**: Don't hardcode skip patterns as substring matches — use case-insensitive exact match on stripped heading
- **Ignoring large groups**: Don't assume all groups fit in context; always check concatenated token count
- **Breaking EducationalProfile consumers**: The Architect Agent's `get_document_summary()` tool reads `educational_summary` from the profile JSON — must remain compatible

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none)  | —       | No new dependencies. Uses existing `langchain_openai`, `asyncio`, `dataclasses` |

## Risks

- **LLM latency**: 120 groups × 5 sec each at concurrency 10 = ~60 sec. For very large documents with 200+ groups, could reach ~2 min. Acceptable given current pipeline is ~30 min total.
- **JSON parse failures**: Map phase makes ~120 JSON parse attempts. Even 5% failure rate = 6 missing heading summaries. Mitigation: log failures, use partial results in reduce (the reduce prompt is tolerant of missing data).
- **Context overflow for largest groups**: The digital_twin_book largest group (108 chunks × 512 tokens ≈ 55K tokens) fits. But a document with a single flat heading could produce a group with 1000+ chunks. Mitigation: sub-split with a hard limit.
- **Backward compatibility**: `_load_existing_summaries()` in pipeline.py reads profile JSON and constructs `EducationalProfile`. New fields (`heading_summaries`) must be optional with defaults. The `dataclass` already uses `field(default_factory=list)` pattern — consistent.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected
- [x] Dependencies identified
