---
phase: 7
plan: 1
wave: 1
---

# Plan 7.1: Architect Anti-Exhaustive-Read (7A)

## Objective
Harden the Architect agent against exhaustive document reading by adding iteration
limits, per-document chapter-read guards, and search-first prompt guidance. This
directly addresses the behavior where the LLM reads every chapter of every document
instead of using semantic search.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 7A description)
- .gsd/phases/7/RESEARCH.md (Findings 1-3)
- src/scorm_agents/architect/agent.py (lines 17-82 system prompt, 169-185 agent creation)
- src/scorm_agents/architect/tools.py (lines 128-187 get_chapter_text, 189-227 search_documents)
- src/scorm_agents/config.py (Settings class)

## Tasks

<task type="auto">
  <name>Add config settings for chapter limits and recursion</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    Add 3 new settings to the `Settings` class:
    ```python
    # Agent iteration limits (ADR-050)
    architect_recursion_limit: int = 30        # ~15 tool cycles per invocation
    architect_max_chapters_per_doc: int = 5    # per-doc chapter read limit
    writer_recursion_limit: int = 20           # ~10 tool cycles per lesson
    writer_max_chapters_per_doc: int = 3       # per-doc chapter read limit (Writer)
    ```
    Place them after the `default_mastery_score` line, grouped under an
    `# Agent guardrails` comment.
  </action>
  <verify>uv run python -c "from scorm_agents.config import Settings; s = Settings(); print(s.architect_recursion_limit, s.architect_max_chapters_per_doc, s.writer_recursion_limit, s.writer_max_chapters_per_doc)"</verify>
  <done>Settings load without error; defaults are 30, 5, 20, 3</done>
</task>

<task type="auto">
  <name>Harden Architect system prompt + tool docstrings</name>
  <files>src/scorm_agents/architect/agent.py, src/scorm_agents/architect/tools.py</files>
  <action>
    **agent.py — SYSTEM_PROMPT** (lines 17-82):
    Add a `## ⚠️ CRITICAL: Search-First Strategy` section BEFORE the `## Output` section.
    Content:
    ```
    ## ⚠️ CRITICAL: Search-First Strategy

    You MUST use `search_documents(query)` as your PRIMARY information-gathering tool.
    Do NOT read documents chapter-by-chapter — this wastes tokens and time.

    ✅ CORRECT workflow:
    1. list_documents() → get summaries + TOCs
    2. search_documents("specific topic") for details
    3. get_chapter_text() ONLY for 1-2 critical chapters you can't find via search

    ❌ WRONG workflow:
    - Reading every chapter of every document
    - Using get_chapter_text() more than 3-5 times total
    ```

    **tools.py — `get_chapter_text` docstring** (line 130-139):
    Replace the docstring with:
    ```
    """Get the full text of a specific chapter from a document.

    ⚠️ WARNING: HIGH TOKEN COST. You are limited to a few chapter reads
    per document. PREFER search_documents() which returns focused, relevant
    snippets. Only use this for critical deep-reads when search results
    are insufficient.

    Args:
        doc_id: Document identifier from list_documents().
        chapter_title: Chapter title as shown in the TOC.

    Returns the chapter markdown content (truncated to ~8000 chars if very long).
    """
    ```

    **tools.py — `search_documents` docstring** (line 190-200):
    Replace the docstring with:
    ```
    """🔍 PRIMARY TOOL for information gathering — use this FIRST.

    Fast, focused semantic search across ingested documents. Returns the
    most relevant content chunks. Always prefer this over get_chapter_text().

    Args:
        query: Natural language search query.
        doc_id: Optional — restrict search to a single document.

    Returns JSON list of matching chunks with text, doc_name, and headings.
    """
    ```

    Do NOT change function signatures or behavior, only docstrings/prompt text.
  </action>
  <verify>uv run python -c "from scorm_agents.architect.tools import create_architect_tools; from scorm_agents.config import Settings; t = create_architect_tools(Settings()); print([tool.description[:60] for tool in t])"</verify>
  <done>get_chapter_text docstring contains "WARNING" and "HIGH TOKEN COST"; search_documents docstring contains "PRIMARY TOOL"; system prompt contains "Search-First Strategy"</done>
</task>

<task type="auto">
  <name>Add per-document chapter-read guard + recursion_limit</name>
  <files>src/scorm_agents/architect/tools.py, src/scorm_agents/architect/agent.py</files>
  <action>
    **tools.py — `create_architect_tools()`**:
    1. Add `from collections import defaultdict` to imports at top of file
    2. Inside `create_architect_tools()`, BEFORE the tool definitions, add:
       ```python
       chapter_read_counts: dict[str, int] = defaultdict(int)
       max_chapters = settings.architect_max_chapters_per_doc
       ```
    3. Inside `get_chapter_text()`, BEFORE the scope check (line 141), add:
       ```python
       if chapter_read_counts[doc_id] >= max_chapters:
           return (
               f"⚠️ Limit reached: You have already read {max_chapters} chapters "
               f"from document '{doc_id}'. Use search_documents(query, doc_id='{doc_id}') "
               f"to find specific information instead."
           )
       chapter_read_counts[doc_id] += 1
       ```

    **agent.py — `run_architect()`**:
    1. At line 181, update the config dict to include `recursion_limit`:
       ```python
       config = {"callbacks": callbacks, "recursion_limit": settings.architect_recursion_limit} if callbacks else {"recursion_limit": settings.architect_recursion_limit}
       ```
    2. Add `from langgraph.errors import GraphRecursionError` to imports
    3. Wrap the `agent.ainvoke()` call in a try/except that catches
       `GraphRecursionError` and raises `ValueError("Architect exceeded iteration limit ...")` for clearer error messaging.
  </action>
  <verify>uv run python -c "
from collections import defaultdict
from scorm_agents.architect.tools import create_architect_tools
from scorm_agents.config import Settings
s = Settings()
tools = create_architect_tools(s)
chap = [t for t in tools if t.name == 'get_chapter_text'][0]
print('OK: tools created with chapter guard')
"</verify>
  <done>get_chapter_text rejects calls after limit; run_architect passes recursion_limit in config</done>
</task>

## Success Criteria
- [ ] `Settings` has 4 new fields: `architect_recursion_limit`, `architect_max_chapters_per_doc`, `writer_recursion_limit`, `writer_max_chapters_per_doc`
- [ ] Architect system prompt contains search-first mandate with ✅/❌ examples
- [ ] `get_chapter_text` docstring warns about high token cost
- [ ] `search_documents` docstring marks it as PRIMARY tool
- [ ] `get_chapter_text` enforces per-doc call limit (returns guidance text, not exception)
- [ ] `run_architect` passes `recursion_limit` in config and catches `GraphRecursionError`
