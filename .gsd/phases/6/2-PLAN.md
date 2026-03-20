---
phase: 6
plan: 2
wave: 1
---

# Plan 6.2: Deterministic Queries + Query Attribution (ADR-058)

## Objective
Replace the LLM call in `_generate_queries()` with deterministic query construction from lesson title, objectives, and relevant headings. This saves 1 LLM call × N lessons. Also add query→chunk attribution in `_retrieve_and_rerank()` so the Writer generation prompt shows which query found each chunk.

## Context
- .gsd/SPEC.md
- .gsd/phases/6/RESEARCH.md
- src/scorm_agents/writer/agent.py (_generate_queries L41-87, _retrieve_and_rerank L90-202, write_lesson L205-269)

## Tasks

<task type="auto">
  <name>Replace _generate_queries with deterministic construction (6.2)</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    Replace the body of `_generate_queries()` (L41-87). Remove the LLM call entirely.
    The function should no longer be async (remove async/await and @retry_async decorator).
    Remove the `callbacks` parameter since no LLM is used.
    Remove the `settings` parameter since no LLM is used.

    New implementation:
    ```python
    def _generate_queries(
        lesson_title: str,
        objectives: list[str],
        module_title: str,
        course_title: str,
        relevant_headings: list[str] | None = None,
    ) -> list[str]:
        """Generate search queries deterministically from title, objectives, and headings (ADR-058)."""
        queries = [lesson_title]
        for obj in objectives:
            queries.append(obj)
        if relevant_headings:
            for h in relevant_headings:
                queries.append(f"{lesson_title} {h}")
        return queries
    ```

    Update the call in `write_lesson()` to match the new sync signature:
    - Remove `await`
    - Remove `settings` and `callbacks` arguments
    - Keep passing: lesson_title, objectives, module_title, course_title, relevant_headings

    Also remove `from scorm_agents.clients import create_llm` if no longer used (check if write_lesson still uses it — it does for generation, so keep it).
    Remove the `@retry_async` import if `_generate_queries` was the only user.
  </action>
  <verify>uv run python -c "from scorm_agents.writer.agent import _generate_queries; print(_generate_queries('Test', ['obj1'], 'Mod', 'Course'))"</verify>
  <done>_generate_queries is deterministic (no LLM call), returns title + objectives + heading combos</done>
</task>

<task type="auto">
  <name>Add query attribution to _retrieve_and_rerank (6.3)</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    Modify `_retrieve_and_rerank()` to track which query retrieved each chunk. Return type changes from `list[str]` to `list[tuple[str, str]]` where each tuple is `(formatted_text, query_text)`.

    Changes to both reranker and cosine paths:
    - In both dedup dicts, add query tracking: store the first query that retrieved each unique chunk text
    - Reranker path: `all_chunks: dict[str, tuple[list[str], str]]` — (headings, query)
    - Cosine path: `best_chunks: dict[str, tuple[float, list[str], str]]` — (distance, headings, query)

    Update return to include query text alongside each formatted chunk.

    Then in `write_lesson()`, update the chunks_text formatting (around L248-250):
    ```python
    chunks_text = "\n\n---\n\n".join(
        f"[Source {i + 1}] (retrieved by: \"{query}\")\n{text}"
        for i, (text, query) in enumerate(formatted_chunks)
    )
    ```

    Update the empty-chunks check to work with tuples.
  </action>
  <verify>uv run python -c "from scorm_agents.writer.agent import write_lesson; print('OK')"</verify>
  <done>Each chunk in generation prompt shows which query found it; return type is list[tuple[str, str]]</done>
</task>

<task type="auto">
  <name>Add tests for deterministic queries and query attribution</name>
  <files>tests/test_phase6_chapter_writer.py</files>
  <action>
    Add to the existing `tests/test_phase6_chapter_writer.py`:

    3. **TestDeterministicQueries** (2 tests):
       - `test_deterministic_queries_from_objectives`: Call _generate_queries with title + 2 objectives → returns [title, obj1, obj2]
       - `test_deterministic_queries_with_headings`: Call with relevant_headings → includes "title heading" combos

    4. **TestQueryAttribution** (1 test):
       - `test_write_lesson_includes_query_attribution`: Mock _generate_queries (sync) + _retrieve_and_rerank (returns tuples) → verify the LLM prompt contains "retrieved by:" for each source

    5. **TestWriterPipelineUpdated** (1 test):
       - `test_write_lesson_no_llm_for_queries`: Patch create_llm → verify LLM called exactly ONCE (only generation, not queries). This updates the Phase 5 test expectation.

    Follow patterns from test_phase5_retrieval_fixes.py but adapted for new sync _generate_queries.
  </action>
  <verify>uv run pytest tests/test_phase6_chapter_writer.py -v</verify>
  <done>4 new tests pass covering deterministic queries and query attribution</done>
</task>

## Success Criteria
- [ ] `_generate_queries()` is synchronous, makes zero LLM calls
- [ ] `_retrieve_and_rerank()` returns `list[tuple[str, str]]` with query attribution
- [ ] Generation prompt includes `(retrieved by: "query")` for each source
- [ ] Exactly 1 LLM call per lesson (generation only)
- [ ] 4 new tests pass
