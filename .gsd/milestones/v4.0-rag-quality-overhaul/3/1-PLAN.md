---
phase: 3
plan: 1
wave: 1
---

# Plan 3.1: Map-Reduce Summarizer Core

## Objective
Replace the single-call Hybrid B+C summarizer with a Map-Reduce approach: group chunks by `headings[0]`, run parallel per-heading LLM summaries (Map), then synthesize into a global educational profile (Reduce). This lets the LLM see **all** document content instead of just TOC + 500-char intros.

## Context
- `.gsd/SPEC.md` — Educational profile requirements
- `.gsd/phases/3/RESEARCH.md` — Grouping strategy, prompts, schema, parallelism
- `src/scorm_agents/ingestion/summarizer.py` — Current Hybrid B+C implementation to replace
- `src/scorm_agents/ingestion/chunker.py` — `DocumentChunk` dataclass with `headings: list[str]`

## Tasks

<task type="auto">
  <name>Add HeadingSummary dataclass + chunk grouping</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    Add to `summarizer.py`:

    1. `SKIP_HEADINGS` set: `{"список источников", "библиография", "используемые источники", "references", "bibliography", "содержание", "table of contents"}`

    2. `HeadingSummary` dataclass:
       ```python
       @dataclass
       class HeadingSummary:
           heading: str
           chunk_count: int
           key_topics: list[str]
           definitions: list[dict[str, str]]
           key_facts: list[str]
           summary: str
       ```

    3. `_group_chunks_by_heading(chunks: list[DocumentChunk]) -> dict[str, list[DocumentChunk]]`:
       - Group by `chunk.headings[0]` (or `"__no_heading__"` if empty)
       - Skip headings matching `SKIP_HEADINGS` (case-insensitive, stripped)
       - Return `dict[str, list[DocumentChunk]]`

    Import `DocumentChunk` from `scorm_agents.ingestion.chunker`.
  </action>
  <verify>python -c "from scorm_agents.ingestion.summarizer import HeadingSummary, _group_chunks_by_heading; print('OK')"</verify>
  <done>HeadingSummary dataclass exists, _group_chunks_by_heading correctly groups chunks and skips bibliography headings</done>
</task>

<task type="auto">
  <name>Implement Map phase (parallel per-heading summaries)</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    Add the Map phase functions:

    1. `MAP_SYSTEM_PROMPT` — Russian prompt instructing LLM to extract key_topics, definitions, key_facts, summary from a heading group's concatenated text. Output as JSON.

    2. `_summarize_heading_group(llm, heading, chunks, callbacks) -> HeadingSummary`:
       - Concatenate `chunk.text` for all chunks in the group
       - If concatenated text exceeds ~80K tokens (~320K chars), sub-split and summarize sub-parts, then merge
       - Call LLM with system + user message
       - Parse JSON via existing `_parse_json_response()`
       - Return `HeadingSummary` (with fallback defaults on parse failure)

    3. `_map_heading_summaries(llm, groups, concurrency, callbacks) -> list[HeadingSummary]`:
       - Use `asyncio.Semaphore(concurrency)` to bound parallelism
       - `asyncio.gather()` all heading groups
       - Return list of HeadingSummary
       - Log any individual failures but continue (partial results OK)
  </action>
  <verify>python -c "from scorm_agents.ingestion.summarizer import _map_heading_summaries; print('OK')"</verify>
  <done>Map phase produces HeadingSummary list with bounded parallelism and error tolerance</done>
</task>

<task type="auto">
  <name>Implement Reduce phase + rewrite summarize_document()</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    1. `REDUCE_SYSTEM_PROMPT` — Russian prompt that takes formatted heading summaries and produces educational profile JSON with: target_audience, global_description, core_topics, extractable_skills, key_terms_glossary.

    2. `_reduce_to_profile(llm, doc_name, heading_summaries, callbacks) -> dict`:
       - Format heading summaries as "Раздел: {heading}\nТемы: {topics}\n{summary}" for each
       - One LLM call → parse JSON → return educational_summary dict

    3. Rewrite `summarize_document()`:
       - **New signature**: add `chunks: list[DocumentChunk]` and `concurrency: int = 10` params (after `chapters`, before `summaries_dir`)
       - **Body**: Group chunks → Map → Reduce → build EducationalProfile
       - Add `heading_summaries: list[dict]` field to `EducationalProfile` dataclass (default `field(default_factory=list)`)
       - Set `method = "map_reduce"`
       - Save heading summaries as `{doc_id}_heading_summaries.json` alongside profile JSON
       - Keep `_save_chapters_to_disk()` call (chapters still needed for Architect tools)
       - Keep saving profile JSON to disk (add `heading_summaries` to serialized output)
       - **DO NOT** remove `_format_toc`, `_extract_chapter_intros`, `_build_user_prompt` — keep them for potential fallback but they won't be called in the new code path

    4. Update `_load_existing_summaries()` in ingestion/pipeline.py to handle `heading_summaries` field (optional, default `[]`).
  </action>
  <verify>python -c "from scorm_agents.ingestion.summarizer import summarize_document, EducationalProfile; import inspect; sig = inspect.signature(summarize_document); assert 'chunks' in sig.parameters; assert 'concurrency' in sig.parameters; print('OK')"</verify>
  <done>summarize_document() uses Map-Reduce, profile includes heading_summaries, heading summaries saved as separate JSON index</done>
</task>

## Success Criteria
- [ ] `HeadingSummary` dataclass exists with heading, chunk_count, key_topics, definitions, key_facts, summary
- [ ] `_group_chunks_by_heading()` groups by `headings[0]`, skips bibliography/ToC headings
- [ ] Map phase uses `asyncio.Semaphore` for bounded parallelism
- [ ] Reduce phase produces educational profile JSON compatible with existing consumers
- [ ] `EducationalProfile` has new `heading_summaries` field (additive, backward-compatible)
- [ ] `method` field set to `"map_reduce"`
- [ ] `{doc_id}_heading_summaries.json` saved alongside profile
