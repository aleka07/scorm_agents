---
phase: 13
plan: 2
wave: 1
---

# Plan 13.2: Heading Context in Chunks + Per-Lesson doc_id Routing

## Objective
Two RAG precision improvements: (1) Format retrieved chunks with heading context `[Контекст: {headings}]` prefix before sending to Writer LLM — gives better semantic anchoring (ADR-041). (2) Add `source_doc_ids` to the `Lesson` schema so the Architect can specify which document(s) each lesson draws from, with silent fallback to all docs (ADR-042).

## Context
- .gsd/phases/13/RESEARCH.md (Task 13.2 + Task 13.3 findings)
- src/scorm_agents/writer/agent.py (lines 67-142: `_retrieve_and_rerank`, lines 176: chunk formatting)
- src/scorm_agents/ingestion/store.py (lines 49-71: `VectorStore.query` — no `include` param)
- src/scorm_agents/architect/schema.py (lines 19-25: `Lesson` dataclass)
- src/scorm_agents/architect/agent.py (SYSTEM_PROMPT JSON schema)
- src/scorm_agents/pipeline.py (lines 56-82: `distribute_lessons`)

## Tasks

<task type="auto">
  <name>Add heading context to retrieved chunks (ADR-041)</name>
  <files>
    src/scorm_agents/ingestion/store.py
    src/scorm_agents/writer/agent.py
  </files>
  <action>
    ### 1. VectorStore.query — add `include` parameter

    In `ingestion/store.py`, update `VectorStore.query()` (line 49):
    - Add `include: list[str] | None = None` parameter
    - If provided, add to `kwargs`:
      ```python
      if include:
          kwargs["include"] = include
      ```
    This is backward-compatible — callers that don't pass `include` get current ChromaDB default behavior.

    ### 2. Cosine-ranked path — request + use metadata

    In `writer/agent.py`, `_retrieve_and_rerank()`, cosine path (lines 121-142):

    a. Change `best_dist: dict[str, float]` to track metadata too:
       ```python
       # text -> (best_distance, headings_list)
       best_chunks: dict[str, tuple[float, list[str]]] = {}
       ```

    b. Request metadata from VectorStore:
       ```python
       results = store.query(
           query_embeddings=[qe],
           n_results=50,
           where=where,
           include=["documents", "metadatas", "distances"],
       )
       ```

    c. Extract headings from metadata during dedup:
       ```python
       documents = results.get("documents", [[]])[0]
       distances = results.get("distances", [[]])[0]
       metadatas = results.get("metadatas", [[]])[0]
       for doc_text, dist, meta in zip(documents, distances, metadatas):
           if doc_text and (doc_text not in best_chunks or dist < best_chunks[doc_text][0]):
               headings_raw = (meta or {}).get("headings", "[]")
               try:
                   headings = json.loads(headings_raw)
               except (json.JSONDecodeError, TypeError):
                   headings = []
               best_chunks[doc_text] = (dist, headings)
       ```

    d. Format chunks with heading context before returning:
       ```python
       ranked = sorted(best_chunks.items(), key=lambda x: x[1][0])
       top_n = settings.retrieval_top_n
       formatted = []
       for text, (_dist, headings) in ranked[:top_n]:
           if headings:
               heading_ctx = " > ".join(headings)
               formatted.append(f"[Контекст: {heading_ctx}]\n{text}")
           else:
               formatted.append(text)
       return formatted
       ```

    This keeps the return type as `list[str]` — no caller changes needed (Option B from RESEARCH.md).

    ### 3. Reranker path — also request metadata (future-proofing)

    In the reranker path (lines 89-120):

    a. Change `all_chunks: dict[str, str]` to `all_chunks: dict[str, list[str]]` (text -> headings)
    b. Request metadata: add `include=["documents", "metadatas", "distances"]` to `store.query`
    c. Track headings during dedup:
       ```python
       for doc_text, meta in zip(
           results.get("documents", [[]])[0],
           results.get("metadatas", [[]])[0],
       ):
           if doc_text and doc_text not in all_chunks:
               headings_raw = (meta or {}).get("headings", "[]")
               try:
                   headings = json.loads(headings_raw)
               except (json.JSONDecodeError, TypeError):
                   headings = []
               all_chunks[doc_text] = headings
       ```
    d. After reranking, format with heading context:
       ```python
       formatted = []
       for r in results:
           text = unique_texts[r.index]
           headings = all_headings[r.index]
           if headings:
               heading_ctx = " > ".join(headings)
               formatted.append(f"[Контекст: {heading_ctx}]\n{text}")
           else:
               formatted.append(text)
       return formatted
       ```
  </action>
  <verify>
    grep -n "Контекст\|headings\|include" src/scorm_agents/writer/agent.py src/scorm_agents/ingestion/store.py
    # Should show heading context formatting in writer/agent.py and include param in store.py
  </verify>
  <done>Both cosine and reranker paths request metadata from ChromaDB, format chunks with `[Контекст: H1 > H2]` prefix when headings are available. VectorStore.query accepts optional `include` param.</done>
</task>

<task type="auto">
  <name>Per-lesson doc_id routing through pipeline (ADR-042)</name>
  <files>
    src/scorm_agents/architect/schema.py
    src/scorm_agents/architect/agent.py
    src/scorm_agents/pipeline.py
  </files>
  <action>
    ### 1. Lesson schema — add `source_doc_ids` field

    In `architect/schema.py`, `Lesson` dataclass (line 19-25):
    - Add after `description`: `source_doc_ids: list[str] = field(default_factory=list)`
    - In `_from_dict()`, update Lesson construction (around line 117):
      ```python
      Lesson(
          title=l.get("title", ""),
          objectives=objs,
          description=l.get("description", ""),
          source_doc_ids=l.get("source_doc_ids", []),
      )
      ```

    ### 2. Architect system prompt — document source_doc_ids

    In `architect/agent.py`, find the SYSTEM_PROMPT JSON output schema section.
    - Add `"source_doc_ids": ["doc-stem-1"]` to the lesson example in the JSON schema
    - Add a rule: "For each lesson, optionally include `source_doc_ids` — a list of document IDs (stem names from `list_documents()`) indicating which document(s) this lesson draws from. If a lesson uses all documents, use an empty array `[]`."

    ### 3. Pipeline — use per-lesson doc_ids with fallback

    In `pipeline.py`, `distribute_lessons()` (lines 56-82):
    - Add per-lesson doc_id routing (line 75):
      ```python
      # Per-lesson doc_id routing (ADR-042): use lesson-specific IDs if specified
      lesson_doc_ids = (
          lesson.source_doc_ids if hasattr(lesson, 'source_doc_ids') and lesson.source_doc_ids
          else state["doc_ids"]
      )
      ```
    - Replace `"doc_ids": state["doc_ids"]` with `"doc_ids": lesson_doc_ids` in the Send payload
  </action>
  <verify>
    python -c "from scorm_agents.architect.schema import Lesson; l = Lesson(title='Test', source_doc_ids=['doc1']); print(l.source_doc_ids)"
    # Should print: ['doc1']
    python -c "from scorm_agents.architect.schema import Lesson; l = Lesson(title='Test'); print(l.source_doc_ids)"
    # Should print: []
  </verify>
  <done>Lesson schema has `source_doc_ids`. Architect JSON schema documents it. Pipeline passes per-lesson doc_ids to Writer when specified, falling back to global doc_ids (ADR-042).</done>
</task>

## Success Criteria
- [ ] VectorStore.query accepts optional `include` parameter
- [ ] Writer produces `[Контекст: ...]` prefixed chunks when headings available
- [ ] Chunks without headings have no prefix (no empty `[Контекст: ]`)
- [ ] `Lesson` dataclass has `source_doc_ids: list[str]` field with default `[]`
- [ ] `_from_dict()` parses `source_doc_ids` from dict
- [ ] Pipeline routes per-lesson doc_ids when Architect specifies them
- [ ] Fallback to global doc_ids when `source_doc_ids` is empty
