---
phase: 13
plan: 2
wave: 1
---

# Plan 13.2: Heading Context in Chunks + Per-Lesson doc_id Routing

## Objective
Two changes that improve RAG precision (ADR-030, ADR-033): (1) Format reranked chunks with their heading context (`[Контекст: {headings}]\n{text}`) before sending to Writer LLM — gives the model better semantic anchoring, and (2) add `source_doc_ids` to the `Lesson` schema so the Architect can specify which document(s) each lesson draws from, then pass per-lesson doc_ids through the pipeline to Writer Agent.

## Context
- .gsd/DECISIONS.md (ADR-030: per-lesson doc_id routing, ADR-033: heading context)
- src/scorm_agents/writer/agent.py (lines 67-120: `_retrieve_and_rerank`, lines 153-155: chunk formatting)
- src/scorm_agents/ingestion/store.py (lines 49-71: `VectorStore.query` — returns documents + metadatas by default)
- src/scorm_agents/architect/schema.py (lines 19-25: `Lesson` dataclass)
- src/scorm_agents/architect/agent.py (lines 49-68: JSON output schema in system prompt)
- src/scorm_agents/pipeline.py (lines 38-49: `LessonState`, lines 56-82: `distribute_lessons`)

## Tasks

<task type="auto">
  <name>Add heading context to reranked chunks</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    1. Modify `_retrieve_and_rerank()` to return chunks WITH metadata:
       - Change return type from `list[str]` to `list[dict]` where each dict has `{"text": str, "headings": list[str]}`
       - When collecting chunks from VectorStore query results, also collect `metadatas`:
         ```python
         results = store.query(
             query_embeddings=[qe],
             n_results=50,
             where=where,
         )
         for doc_text, meta in zip(
             results.get("documents", [[]])[0],
             results.get("metadatas", [[]])[0],
         ):
             if doc_text and doc_text not in all_chunks:
                 headings_raw = meta.get("headings", "[]") if meta else "[]"
                 try:
                     headings = json.loads(headings_raw)
                 except (json.JSONDecodeError, TypeError):
                     headings = []
                 all_chunks[doc_text] = {"text": doc_text, "headings": headings}
         ```
       - Update reranker code to use `chunk["text"]` for truncation
       - Return `[all_chunk_list[r.index] for r in results]` preserving the dict format

    2. Update `write_lesson()` to format chunks with heading context:
       - Replace plain `[Source N]:\n{chunk}` formatting (lines 154-156) with:
         ```python
         def _format_chunk(i: int, chunk: dict) -> str:
             headings = chunk.get("headings", [])
             heading_ctx = " > ".join(headings) if headings else ""
             prefix = f"[Контекст: {heading_ctx}]\n" if heading_ctx else ""
             return f"[Source {i+1}]:\n{prefix}{chunk['text']}"
         ```
       - Update `source_chunks` storage (line 196) to extract text from dicts:
         `source_chunks=[c["text"][:500] for c in source_chunks]`
       - Guard the no-sources check (line 144): update comparison for dict format
  </action>
  <verify>
    grep -n "Контекст\|headings" src/scorm_agents/writer/agent.py
    # Should show heading context formatting in write_lesson
  </verify>
  <done>Reranked chunks include `[Контекст: H1 > H2]` prefix when headings are available. Writer LLM sees structured heading context.</done>
</task>

<task type="auto">
  <name>Per-lesson doc_id routing through pipeline</name>
  <files>
    src/scorm_agents/architect/schema.py
    src/scorm_agents/architect/agent.py
    src/scorm_agents/pipeline.py
  </files>
  <action>
    1. In `architect/schema.py`:
       - Add `source_doc_ids: list[str] = field(default_factory=list)` to `Lesson` dataclass (after `description`)
       - Update `_from_dict()` to parse `source_doc_ids` from JSON:
         ```python
         Lesson(
             title=l.get("title", ""),
             objectives=objs,
             description=l.get("description", ""),
             source_doc_ids=l.get("source_doc_ids", []),
         )
         ```

    2. In `architect/agent.py`:
       - Update the JSON output schema in SYSTEM_PROMPT (around line 58) to include `source_doc_ids`:
         ```json
         {
           "title": "Lesson Title",
           "description": "Brief lesson description",
           "source_doc_ids": ["doc-stem-1"],
           "objectives": [{"text": "Learner will be able to ..."}]
         }
         ```
       - Add a Rule explaining source_doc_ids: "For each lesson, include `source_doc_ids` — a list of document IDs (stem names from `list_documents()`) that the lesson content should draw from. If a lesson uses all documents, set to an empty array."

    3. In `pipeline.py`:
       - Update `LessonState` (line 48): no change needed — `doc_ids` already exists
       - Update `distribute_lessons()` (lines 61-79): for each lesson, check if `lesson.source_doc_ids` is non-empty; if so, use it instead of the global `state["doc_ids"]`:
         ```python
         lesson_doc_ids = lesson.source_doc_ids if lesson.source_doc_ids else state["doc_ids"]
         ```
       - Pass `lesson_doc_ids` to the Send payload's `doc_ids` key
  </action>
  <verify>
    python -c "from scorm_agents.architect.schema import Lesson; l = Lesson(title='Test', source_doc_ids=['doc1']); print(l.source_doc_ids)"
    # Should print: ['doc1']
  </verify>
  <done>Lesson schema has `source_doc_ids`. Architect JSON schema documents it. Pipeline passes per-lesson doc_ids to Writer when specified, falling back to global doc_ids.</done>
</task>

## Success Criteria
- [ ] Writer produces `[Контекст: ...]` prefixed chunks when headings available
- [ ] `Lesson` dataclass has `source_doc_ids: list[str]` field
- [ ] Pipeline routes per-lesson doc_ids when Architect specifies them
- [ ] Fallback to global doc_ids when `source_doc_ids` is empty
