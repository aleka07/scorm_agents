---
phase: 7
plan: 2
wave: 2
---

# Plan 7.2: ReAct Writer Agent (7B)

## Objective
Convert the Writer from a fixed pipeline (`_generate_queries → _retrieve_and_rerank
→ LLM.ainvoke`) to a LangGraph ReAct agent with retrieval tools. The agent can
iteratively search for information and then produce lesson content, with the same
anti-exhaustive-read guards applied in 7A.

## Context
- .gsd/SPEC.md
- .gsd/phases/7/RESEARCH.md (Findings 4-7)
- src/scorm_agents/writer/agent.py (full file — current fixed pipeline)
- src/scorm_agents/writer/schema.py (LessonContent, ModuleContent, CourseContent)
- src/scorm_agents/architect/tools.py (get_chapter_text pattern to duplicate)
- src/scorm_agents/config.py (Settings — with new writer_* fields from 7.1)

## Tasks

<task type="auto">
  <name>Create writer/tools.py with search_chunks, get_chapter_text, list_available_chapters</name>
  <files>src/scorm_agents/writer/tools.py [NEW]</files>
  <action>
    Create `writer/tools.py` with a `create_writer_tools()` closure function
    (same pattern as `create_architect_tools()`):

    **`create_writer_tools(settings, doc_ids, summaries_dir) -> list`**

    Creates 3 tools with closure-scoped state:
    - `chapter_read_counts: defaultdict(int)` — per-doc chapter read counter
    - `fetched_chapter_texts: list[str]` — text of chapters read so far (for dedup)

    **Tool 1: `search_chunks(query: str, doc_id: str | None = None) -> str`**
    - Docstring: `🔍 PRIMARY TOOL — semantic search for relevant content chunks.`
    - Logic: embed query → VectorStore.query() → dedup against fetched_chapter_texts →
      format with `[Контекст: ...]` heading context
    - Respects `doc_ids` scope, `retrieval_n_results`, `retrieval_similarity_threshold`
    - Filters out chunks whose `.strip()` is a substring of any fetched chapter text
    - Returns formatted text or "No relevant chunks found."

    **Tool 2: `get_chapter_text(doc_id: str, chapter_title: str) -> str`**
    - Docstring: `⚠️ HIGH TOKEN COST — read a full chapter. Use search_chunks() first.`
    - Duplicated logic from `architect/tools.py:128-187` (same file I/O, same truncation)
    - Per-doc call-count guard using `settings.writer_max_chapters_per_doc`
    - On successful read, append text to `fetched_chapter_texts` for dedup
    - Same case-insensitive + fuzzy matching for chapter titles

    **Tool 3: `list_available_chapters(doc_id: str) -> str`**
    - Docstring: `List all chapters available for a document (lightweight TOC lookup).`
    - Reads summary JSON, returns formatted list of chapter titles
    - No counter, no dedup — pure read-only convenience tool

    **Important**: Use `from langchain_core.tools import tool` decorator.
    Do NOT import from architect/tools.py — this is intentionally separate.
  </action>
  <verify>uv run python -c "from scorm_agents.writer.tools import create_writer_tools; print('import OK')"</verify>
  <done>writer/tools.py exists, `create_writer_tools()` returns 3 tool objects</done>
</task>

<task type="auto">
  <name>Convert write_lesson to ReAct agent</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    **Rewrite `write_lesson()`** to use a ReAct agent instead of the fixed pipeline.
    Keep the same function signature for backward compatibility.

    New implementation:
    1. Import `create_react_agent` from `langgraph.prebuilt`
    2. Import `create_writer_tools` from `scorm_agents.writer.tools`
    3. Import `GraphRecursionError` from `langgraph.errors`
    4. Compute `summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"`
    5. Create tools via `create_writer_tools(settings, doc_ids, summaries_dir)`
    6. Build a system prompt for the Writer ReAct agent:
       ```
       You are a Course Content Writer. Your task is to write a comprehensive,
       well-structured lesson based on source documents.

       ## Workflow
       1. Use `search_chunks(query)` to find relevant content (PRIMARY tool)
       2. If needed, use `list_available_chapters(doc_id)` to see what chapters exist
       3. Use `get_chapter_text(doc_id, chapter)` ONLY for critical deep-reads
       4. After gathering enough material, write the lesson content

       ## ⚠️ Search-First Strategy
       ALWAYS use search_chunks() first. Do NOT read chapters exhaustively.

       ## Output Rules
       - Write in Markdown format starting with a level-1 heading
       - Write in the SAME LANGUAGE as the source material
       - Base content ONLY on information found via your tools — do NOT invent
       - Cite sources inline as [Source N]
       - Cover all learning objectives
       - Your FINAL message must be the complete lesson content (no JSON, no tool calls)
       ```
    7. Build human message with lesson title, objectives, module/course context,
       and relevant_headings hint (if provided)
    8. Create agent: `create_react_agent(model=llm, tools=tools, prompt=system_prompt)`
    9. Invoke with `recursion_limit` from `settings.writer_recursion_limit`
    10. Extract last AI message content as lesson text
    11. Catch `GraphRecursionError` and return a minimal LessonContent with error note
    12. Return `LessonContent(title, objectives, content, source_chunks=[])`
        (source_chunks becomes empty since the agent manages retrieval internally)

    **Keep `_generate_queries` and `_retrieve_and_rerank` functions** — don't delete them.
    They may still be useful for testing or fallback. Just stop calling them from
    `write_lesson`.

    **Keep `write_course` unchanged** — it calls `write_lesson()` which has the same signature.
  </action>
  <verify>uv run python -c "
import asyncio
from scorm_agents.writer.agent import write_lesson
print('write_lesson imported OK, signature unchanged')
import inspect
sig = inspect.signature(write_lesson)
params = list(sig.parameters.keys())
assert 'settings' in params
assert 'lesson_title' in params
assert 'relevant_headings' in params
print('Signature verified:', params)
"</verify>
  <done>write_lesson uses create_react_agent; signature unchanged; write_course still works</done>
</task>

## Success Criteria
- [ ] `writer/tools.py` exists with 3 tools: `search_chunks`, `get_chapter_text`, `list_available_chapters`
- [ ] `search_chunks` deduplicates against previously fetched chapter texts
- [ ] `get_chapter_text` enforces per-doc limit using `settings.writer_max_chapters_per_doc`
- [ ] `write_lesson` uses `create_react_agent` + `recursion_limit`
- [ ] `write_lesson` catches `GraphRecursionError` gracefully
- [ ] `write_course` works unchanged (calls `write_lesson` with same interface)
- [ ] Old `_generate_queries` and `_retrieve_and_rerank` functions preserved (not deleted)
