---
phase: 7
level: 2
researched_at: 2026-03-17
---

# Phase 7 Research — Agentic Retrieval & Anti-Exhaustive-Read

## Questions Investigated

1. How does the Architect agent currently create the ReAct loop, and how to limit iterations?
2. How is `get_chapter_text` currently implemented, and where to add per-document call-count guards?
3. What system prompt changes harden the search-first mandate?
4. How is the Writer currently implemented, and what's the full conversion path to a ReAct agent?
5. How should the Writer's tools (`search_chunks`, `get_chapter_text`) be designed?
6. How to deduplicate chunks whose text overlaps with fetched chapter text?
7. What is the "chapter-read logic duplication" approach and why not share code?

## Findings

### 1. Architect Iteration Limit

The Architect uses `langgraph.prebuilt.create_react_agent()` in `architect/agent.py:169-173`:

```python
agent = create_react_agent(model=llm, tools=tools, prompt=prompt)
result = await agent.ainvoke({"messages": [HumanMessage(content=human_content)]}, config=config)
```

`create_react_agent` does **not** accept a `max_iterations` parameter. Instead, LangGraph uses `recursion_limit` in the **config dict** passed to `ainvoke()`:

```python
config={"recursion_limit": 30}  # ~15 LLM steps (each cycle = LLM call + tool call = 2 steps)
```

Default is 1000 (LangGraph ≥1.0.6). When exceeded, raises `GraphRecursionError`.

**Implementation**: Add `recursion_limit: 30` to the config dict in `run_architect()` (line 182). Catch `GraphRecursionError` and either return partial results or re-raise as a more descriptive error. A value of `30` gives ~15 tool-call cycles, which is more than enough for 1-5 documents (list + summary + TOC per doc + a few searches = ~12 calls).

**Key file**: `architect/agent.py:181-185`

### 2. Per-Document Call-Count Guard for `get_chapter_text`

`get_chapter_text` in `tools.py:128-187` reads a chapter's full markdown from `summaries/{doc_id}/chapters/{chapter}.md`. Currently no rate limiting — the LLM can call it unlimited times per document, leading to "exhaustive reading" behavior (reading every chapter of every document).

**Implementation**: Add a `defaultdict(int)` counter inside the `create_architect_tools` closure. On each `get_chapter_text` call, increment `chapter_read_counts[doc_id]` and reject if it exceeds a configurable limit (default: 5).

```python
chapter_read_counts: dict[str, int] = defaultdict(int)
MAX_CHAPTERS_PER_DOC = 5

@tool
def get_chapter_text(doc_id: str, chapter_title: str) -> str:
    if chapter_read_counts[doc_id] >= MAX_CHAPTERS_PER_DOC:
        return (
            f"⚠️ Limit reached: You have already read {MAX_CHAPTERS_PER_DOC} chapters "
            f"from document '{doc_id}'. Use search_documents(query, doc_id='{doc_id}') "
            f"to find specific information instead."
        )
    chapter_read_counts[doc_id] += 1
    # ... existing logic ...
```

Adding a config setting `architect_max_chapters_per_doc: int = 5` to `Settings` keeps it tunable.

**Key file**: `architect/tools.py:128-187`

### 3. System Prompt Hardening

Current prompt (agent.py:17-82) lists `get_chapter_text` as step 3 without any discouragement. The `search_documents` tool description (tools.py:189-227) says "find specific information" but doesn't contrast it with `get_chapter_text`.

**Changes needed (3 locations)**:

**a) SYSTEM_PROMPT in agent.py — add search-first mandate + few-shot**:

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

**b) `get_chapter_text` docstring in tools.py — add WARNING**:

```
⚠️ WARNING: This tool has HIGH token cost. You are limited to {max} chapter reads
per document. PREFER search_documents() which returns focused, relevant snippets.
Only use this for critical deep-reads when search results are insufficient.
```

**c) `search_documents` docstring in tools.py — make it the recommended primary tool**:

```
🔍 PRIMARY TOOL for information gathering. Use this FIRST before get_chapter_text().
Fast, focused, and returns the most relevant content chunks.
```

### 4. Writer Agent Conversion (7B)

The Writer is currently a **fixed pipeline** (`writer/agent.py`):

```
_generate_queries() → _retrieve_and_rerank() → LLM.ainvoke() → LessonContent
```

Flow: `write_lesson()` generates 3-5 queries, embeds/retrieves/dedupes/reranks chunks, then builds a system+user prompt and calls the LLM once.

**Conversion to ReAct agent** requires:

1. Create `writer/tools.py` (NEW file) with `search_chunks()` and `get_chapter_text()` tools
2. Rewrite `write_lesson()` to create a `create_react_agent()` with those tools
3. The agent's system prompt tells it to find information for a lesson, then output the content
4. `write_course()` calls `write_lesson()` per lesson (no change to outer loop)
5. Add `recursion_limit` in config (same pattern as Architect)

**Critical design**: The ReAct Writer agent must eventually **output the lesson content**, not just search. Its system prompt must instruct it to:
1. Use tools to gather source material
2. Then produce a final Markdown lesson as its last message
3. Never output JSON — just Markdown text

Output parsing: the last AI message's `.content` becomes the lesson `content` field.

**Key files**: `writer/agent.py` (rewrite), `writer/tools.py` (NEW)

### 5. Writer Tool Design

**`search_chunks(query: str, doc_id: str | None = None) -> str`**:
- Wraps existing `_retrieve_and_rerank()` logic (embed query → ChromaDB search → dedup → rerank/cosine)
- Returns formatted chunk text with `[Контекст: ...]` heading context
- Respects `doc_ids` scope from lesson's `source_doc_ids`
- This is the Writer's **primary** retrieval tool

**`get_chapter_text(doc_id: str, chapter_title: str) -> str`**:
- Duplicate of Architect's `get_chapter_text` (same logic: read from `summaries/{doc_id}/chapters/{chapter}.md`, truncate at 8000 chars)
- **Intentionally duplicated** — not shared with Architect tools, per ROADMAP design decision
- Same per-doc call-count guard (max 3-5) and WARNING docstring
- Requires access to summaries directory (passed via closure, same as Architect)

**`list_available_chapters(doc_id: str) -> str`** (new convenience tool):
- Returns TOC for a specific document so the Writer knows what chapters exist
- Lightweight — just reads the summary JSON and formats the TOC
- Allows the Writer to make informed decisions about which chapters to deep-read

### 6. Chunk Deduplication Strategy

When the Writer agent both searches chunks AND reads a full chapter, there will be overlap — searched chunks may be substrings of chapter text.

**Strategy**: After the agent finishes tool-calling, in post-processing before final content generation… WAIT — the ReAct agent generates content inside the loop, not in a separate step. So deduplication must happen **inside the `search_chunks` tool**: if the agent has previously read a chapter, newly retrieved chunks whose text is a substring of that chapter's text should be dropped.

**Implementation**: Maintain a set of `fetched_chapter_texts` in the tool closure. In `search_chunks`, filter results:

```python
def is_duplicate(chunk_text: str) -> bool:
    return any(chunk_text.strip() in chapter for chapter in fetched_chapter_texts)
```

This is O(n*m) but with small n (≤5 chapters) and m (≤15 chunks) it's negligible.

### 7. Code Duplication Decision

The ROADMAP explicitly states: "Chapter-read logic duplicated from Architect tools (not shared)".

**Rationale**: The Architect's `get_chapter_text` and Writer's version have different:
- Call-count limits (may differ)
- Error messages/warnings (different agent context)
- Scope filtering (Architect uses `doc_ids` from `create_architect_tools`, Writer uses per-lesson `source_doc_ids`)
- Future evolution (Writer may add chunk-text deduplication, Architect won't)

**Decision**: Copy the chapter-reading logic from `architect/tools.py:128-187` into `writer/tools.py`. This is ~60 lines of straightforward file I/O — small enough that duplication is better than a shared utility with overloaded concerns.

## Decisions Made

| Decision | Choice | Rationale |
|----------|--------|-----------|
| Iteration limiting mechanism | `recursion_limit` in config dict | LangGraph's native mechanism; no custom counter needed |
| Architect recursion_limit | 30 (~15 tool cycles) | 1-5 docs × (summary + TOC + 1-2 searches) = ~12 calls typical |
| Writer recursion_limit | 20 (~10 tool cycles) | Per-lesson: 3-5 searches + 0-2 chapter reads + final output |
| Chapter read guard | `defaultdict(int)` counter in closure | Stateful per-invocation; resets each run |
| Max chapters per doc (Architect) | 5 | Enough for targeted reading, prevents exhaustive sweep |
| Max chapters per doc (Writer) | 3 | Writer needs fewer chapters per lesson than Architect needs per course |
| Writer tool code sharing | Duplicated, not shared | Different scopes, limits, error messages; ~60 lines of simple I/O |
| Chunk dedup | Substring check in `search_chunks` against fetched chapters | O(n*m) with small data; handles the overlap case |
| Config setting for limits | `architect_max_chapters_per_doc`, `writer_max_chapters_per_doc` | Tunable; follows existing `Settings` pattern |

## Patterns to Follow

- **Architect tools closure pattern**: All state (counters, scope) lives in the `create_*_tools()` closure — no global state
- **Config in `Settings`**: New limits follow the `pydantic-settings` pattern in `config.py`
- **System prompt few-shot examples**: Same approach as Architect's workflow section (numbered steps with emoji)
- **Error as guidance**: When chapter limit is reached, return a helpful message suggesting `search_documents` instead of a hard error
- **`recursion_limit` in config**: Passed at `ainvoke()` time, not baked into the agent graph

## Anti-Patterns to Avoid

- **`max_iterations` parameter on `create_react_agent`**: Does not exist in LangGraph; use `recursion_limit` in config
- **Shared tools module**: Don't create a `shared_tools.py` — different agents need different scoping and guardrails
- **Hard stopping on limit**: Don't raise exceptions for chapter limit — return guidance text and let the agent adapt
- **Global mutable state**: Don't use module-level counters; use closure-scoped state per invocation
- **Pre-loading all chunks**: Don't pre-fetch chunks before the agent runs — let the agent discover what it needs

## Dependencies Identified

| Package | Version | Purpose |
|---------|---------|---------|
| langgraph | (existing) | `create_react_agent`, `recursion_limit` — already in deps |
| langchain-core | (existing) | `@tool` decorator — already in deps |
| (none new) | — | No new packages needed |

## Risks

- **LLM may still over-read**: Even with prompt hardening + call limits, the LLM may try to read 5 chapters from each of 5 docs = 25 chapter reads. Mitigated by per-doc limit (5) + recursion_limit (30 steps total).
- **Writer ReAct output quality**: Converting from a fixed pipeline (where sources are carefully assembled into a prompt) to a free-form agent may produce lower quality content initially. Mitigated by detailed system prompt, explicit output format instructions, and search-focused guidance.
- **Dedup false positives**: A chunk might coincidentally be a substring of chapter text from a different section. Risk is low — chunks include heading context and structure that makes false matches unlikely.
- **Recursion limit too low**: If the LLM needs more iterations, `GraphRecursionError` will crash the pipeline. Mitigated by reasonable defaults (30 for Architect, 20 for Writer) and config override capability.
- **Performance regression**: ReAct Writer will make multiple LLM calls (search planning, content generation) instead of one. Each lesson may take 2-3× longer. Acceptable tradeoff for better content quality.

## Ready for Planning

- [x] Questions answered
- [x] Approach selected (recursion_limit + per-doc guards + ReAct Writer)
- [x] Dependencies identified (none new)
- [x] Tool design specified
- [x] Deduplication strategy defined
- [x] Anti-patterns documented
