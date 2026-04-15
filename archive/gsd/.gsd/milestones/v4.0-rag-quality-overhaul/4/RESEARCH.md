---
phase: 4
level: 2
researched_at: 2026-03-17
---

# Phase 4 Research — Architect–Writer Integration

## Questions Investigated

1. How does the Architect Agent produce its output, and where should `relevant_headings` be added?
2. How does the Writer receive lesson data, and where should heading-aware query generation be injected?
3. What metadata is already stored in ChromaDB for headings, and should we use hard filtering or soft augmentation?
4. How to handle fallback when the Architect LLM omits `relevant_headings`?
5. What existing test patterns can we follow?

## Findings

### 1. Architect Output Flow

The Architect Agent is a LangGraph ReAct agent (`architect/agent.py`). Its `SYSTEM_PROMPT` instructs the LLM to output a JSON block with `title`, `description`, `modules[].lessons[]`. Each lesson currently supports `title`, `description`, `objectives[]`, and `source_doc_ids[]`.

The JSON example in the prompt (lines 49–68) is the **only** place the LLM learns about available fields. Adding `relevant_headings` to this example is sufficient — no structured output enforcement exists (ADR-031 deferred).

The JSON is parsed by `_parse_course_structure()` → `CourseStructure.from_json()` → `_from_dict()`, which builds `Lesson` dataclass instances. The `_from_dict()` method uses `l.get("relevant_headings", [])` pattern — adding the new field with a default is trivially backward-compatible.

**Key file**: `architect/schema.py:20-26` — `Lesson` dataclass.

### 2. Writer Data Flow

`write_course()` iterates over `structure.modules[].lessons[]` and calls `write_lesson()` per lesson. Currently passes: `lesson.title`, `objectives`, `module.title`, `structure.title`, `doc_ids`.

`write_lesson()` calls `_generate_queries()` with the same args. The generated queries drive `_retrieve_and_rerank()` for ChromaDB search.

**Integration point**: Pass `lesson.relevant_headings` through `write_course()` → `write_lesson()` → `_generate_queries()`. Inject headings into the query generation prompt to bias queries toward relevant document sections.

**Key files**:
- `writer/agent.py:262-316` — `write_course()`
- `writer/agent.py:184-259` — `write_lesson()`
- `writer/agent.py:25-66` — `_generate_queries()`

### 3. Hard Filter vs Soft Augmentation (ADR-047)

ChromaDB stores `headings` as a JSON string in chunk metadata (`pipeline.py:217`). Each chunk's headings list represents its position in the document hierarchy (e.g., `["Глава 3", "3.2 Цифровые двойники"]`).

**Option A (Hard filter)**: Add `{"headings": {"$contains": ...}}` to ChromaDB `where` clause. Problem: ChromaDB doesn't support `$contains` on JSON strings, and heading text from Architect (e.g., "Глава 3: Цифровые двойники") won't exactly match metadata (e.g., `["Цифровые двойники"]`).

**Option B (Soft augmentation — SELECTED per ADR-047)**: Inject heading names into `_generate_queries()` prompt. The LLM generates queries mentioning those headings, which naturally retrieve chunks from those sections via semantic similarity. Works with approximate heading names. No ChromaDB changes needed.

**Recommendation**: Follow ADR-047 — Option B.

### 4. Fallback Strategy (ADR-048)

The Architect LLM is not guaranteed to output `relevant_headings` (no structured outputs). The same risk exists for `source_doc_ids` (ADR-042) — solved with silent fallback to global behavior.

**Decision**: If `relevant_headings` is empty/missing, `_generate_queries()` uses its current prompt (title + objectives only). No error, no warning.

### 5. Test Patterns

`test_phase13_rag_context_isolation.py` provides the model:
- `TestPerLessonDocIds` tests: schema field existence, `_from_dict` parsing, pipeline routing with per-lesson values, and fallback to global.
- Uses `unittest.mock.patch` to intercept `write_lesson` calls in `write_course`.
- Directly tests `_generate_queries` by mocking the LLM and inspecting the prompt.

Phase 4 tests should mirror this structure:
1. Schema: `Lesson` has `relevant_headings` with default `[]`
2. Parsing: `_from_dict` correctly parses the field
3. Prompt injection: `_generate_queries()` includes headings in the prompt when present
4. Fallback: prompt does NOT mention headings when the field is empty
5. Pipeline routing: `write_course` passes `relevant_headings` through to `write_lesson`
6. Architect prompt: JSON example includes `relevant_headings` field

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Filtering approach | Soft query augmentation (ADR-047) | Hard filtering is brittle with inexact heading names; soft augmentation leverages LLM flexibility |
| Fallback when absent | Silent — use current behavior (ADR-048) | Follows established pattern (ADR-042 for `source_doc_ids`) |
| Prompt injection point | `_generate_queries()` | This is where search strategy is determined; heading hints here guide the entire retrieval pipeline |

## Patterns to Follow

- **ADR-042 / source_doc_ids pattern**: Add optional field to `Lesson` with `field(default_factory=list)`, parse with `.get("key", [])` in `_from_dict`, silent fallback in Writer
- **JSON example approach**: Architect learns available fields from the JSON example in `SYSTEM_PROMPT` — no structured output needed
- **Test pattern**: Mirror `TestPerLessonDocIds` structure for schema + parsing + pipeline routing tests

## Anti-Patterns to Avoid

- **Hard `where` clause on headings**: ChromaDB doesn't support substring/fuzzy matching on JSON metadata strings. Would require exact string match which the Architect LLM cannot guarantee.
- **Modifying `_retrieve_and_rerank` internals**: The heading augmentation should happen at query generation level, not at the retrieval level. Retrieval already has `[Контекст:]` heading display (ADR-041).
- **Warning/error on missing headings**: Would create noise for valid single-doc courses where headings add minimal value.

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| (none) | — | No new dependencies. All changes are in existing Python modules. |

## Risks

- **LLM compliance**: Architect may not consistently populate `relevant_headings`, especially for simple courses. Mitigated by ADR-048 (silent fallback).
- **Over-constraining queries**: If headings are too specific, generated queries might miss broader context. Mitigated by prompt wording: "Focus on" (not "ONLY search for").
- **Prompt size growth**: Adding headings to `_generate_queries` prompt increases token count. Minimal risk — typically 3-5 heading strings (~50 tokens total).

## Ready for Planning

- [x] Questions answered
- [x] Approach selected (Soft Query Augmentation, ADR-047)
- [x] Dependencies identified (none new)
- [x] Fallback strategy defined (ADR-048)
- [x] Test patterns identified
