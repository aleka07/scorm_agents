---
phase: 6
plan: 1
wave: 1
---

# Plan 6.1: Chapter Splitting Fix (BUG-2) + Architect Instruct-Prefix

## Objective
Fix BUG-2: chapters are named "Part 1, Part 2" instead of real document headings. Root cause: `split_markdown_by_chapters()` parses markdown regex for `#` headings — Docling exports markdown without heading markers → fallback `_split_by_sentences()` generates `Part {N}` titles. Fix: new `_chapters_from_chunks()` in `pipeline.py` that groups chunks by `headings[0]` metadata (86/86 chunks already have correct headings).

Also fix task 6.4: `search_documents()` in `architect/tools.py` uses `aembed_query()` without Instruct-prefix.

## Context
- .gsd/SPEC.md
- .gsd/phases/6/RESEARCH.md
- src/scorm_agents/ingestion/pipeline.py
- src/scorm_agents/ingestion/chapter_extractor.py (Chapter dataclass, keep as-is)
- src/scorm_agents/architect/tools.py (search_documents)
- src/scorm_agents/clients/embeddings.py (embed_queries)

## Tasks

<task type="auto">
  <name>Add _chapters_from_chunks() to pipeline.py</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    Add a new function `_chapters_from_chunks()` in pipeline.py (before `ingest_documents`):

    ```python
    from collections import OrderedDict

    def _chapters_from_chunks(chunks: list[DocumentChunk]) -> list[Chapter]:
        """Build chapters from chunk heading metadata (BUG-2 fix).

        Groups chunks by their first heading (headings[0]).
        Falls back to split_markdown_by_chapters() if no chunks have headings.
        """
        grouped: OrderedDict[str, list[str]] = OrderedDict()
        for chunk in chunks:
            heading = chunk.headings[0] if chunk.headings else None
            if heading:
                grouped.setdefault(heading, []).append(chunk.text)

        if not grouped:
            # No chunks have headings — fallback to old method
            full_text = "\n\n".join(c.text for c in chunks)
            return split_markdown_by_chapters(full_text)

        return [
            Chapter(title=heading, content="\n\n".join(texts))
            for heading, texts in grouped.items()
        ]
    ```

    Replace 3 call sites of `split_markdown_by_chapters()`:
    - L184: `chapters = split_markdown_by_chapters(markdown)` → `chapters = _chapters_from_chunks(result.chunks)`
    - L189: `chapters = split_markdown_by_chapters(full_text)` → `chapters = _chapters_from_chunks(result.chunks)`
    - L229: `chapters = split_markdown_by_chapters(markdown)` → `chapters = _chapters_from_chunks(chunks)`

    Keep `split_markdown_by_chapters` import — it's used as fallback inside `_chapters_from_chunks`.
    Keep `export_markdown_from_docling_doc` import — still used on L182/L219 for markdown export (used in summarizer intros).
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.pipeline import _chapters_from_chunks; print('OK')"</verify>
  <done>_chapters_from_chunks() exists and is importable; 3 call sites updated</done>
</task>

<task type="auto">
  <name>Fix Architect search_documents Instruct-prefix (6.4)</name>
  <files>src/scorm_agents/architect/tools.py</files>
  <action>
    In `create_architect_tools()`, change `search_documents()` to use `embed_queries()` instead of `aembed_query()`.

    Current (L216):
    ```python
    query_embedding = await embeddings_client.aembed_query(query)
    ```

    Replace with:
    ```python
    from scorm_agents.clients.embeddings import embed_queries
    query_embeddings = await embed_queries(embeddings_client, [query])
    query_embedding = query_embeddings[0]
    ```

    Note: `embed_queries` import should go at the top of the file. The existing import `from scorm_agents.clients.embeddings import create_embeddings` is already there — add `embed_queries` to it:
    ```python
    from scorm_agents.clients.embeddings import create_embeddings, embed_queries
    ```
  </action>
  <verify>uv run python -c "from scorm_agents.architect.tools import create_architect_tools; print('OK')"</verify>
  <done>search_documents uses embed_queries() with Instruct-prefix</done>
</task>

<task type="auto">
  <name>Add tests for chapter splitting and Instruct-prefix fix</name>
  <files>tests/test_phase6_chapter_writer.py</files>
  <action>
    Create new test file `tests/test_phase6_chapter_writer.py` with:

    1. **TestChaptersFromChunks** (3 tests):
       - `test_chapters_from_chunks_groups_by_heading`: Create mock DocumentChunks with headings → verify chapters have real heading titles (not "Part N")
       - `test_chapters_from_chunks_no_headings_fallback`: Chunks with empty headings → falls back to split_markdown_by_chapters
       - `test_chapters_from_chunks_preserves_order`: Multiple headings → chapters maintain document order (OrderedDict)

    2. **TestArchitectSearchInstruct** (1 test):
       - `test_search_documents_uses_embed_queries`: Verify search_documents calls `embed_queries()` (not `aembed_query()`) — patch embed_queries and confirm it's called with the query wrapped in a list

    Follow the existing test patterns from `test_phase5_retrieval_fixes.py`.
  </action>
  <verify>uv run pytest tests/test_phase6_chapter_writer.py -v</verify>
  <done>4 tests pass covering chapter splitting and Instruct-prefix fix</done>
</task>

## Success Criteria
- [ ] `_chapters_from_chunks()` produces named chapters (not "Part N") from chunk metadata
- [ ] `split_markdown_by_chapters()` only used as fallback (no headings case)
- [ ] `search_documents()` uses `embed_queries()` with Instruct-prefix
- [ ] 4 new tests pass
