---
phase: 4
plan: 1
wave: 1
---

# Plan 4.1: Writer Agent — Multi-Query RAG Content Generation

## Objective
Build the Writer Agent that generates grounded lesson content using multi-query retrieval, Qwen3-Reranker-8B re-ranking, and LLM content generation. Each lesson gets its own RAG retrieval based on its title + objectives.

## Context
- .gsd/SPEC.md — REQ-12 (writer), REQ-13 (multi-query RAG), REQ-14 (reranker)
- src/scorm_agents/clients/reranker.py — Existing `RerankerClient`
- src/scorm_agents/clients/embeddings.py — `create_embeddings()`
- src/scorm_agents/clients/llm.py — `create_llm()`
- src/scorm_agents/ingestion/store.py — `VectorStore.query()`
- src/scorm_agents/architect/schema.py — `CourseStructure`, `Lesson`, `Module`
- src/scorm_agents/config.py — `Settings`

## Tasks

<task type="auto">
  <name>Create writer schema (lesson content data model)</name>
  <files>src/scorm_agents/writer/__init__.py, src/scorm_agents/writer/schema.py</files>
  <action>
    Create `src/scorm_agents/writer/` package with:

    **schema.py** — Dataclass models for writer output:
    - `LessonContent`: title, objectives (list[str]), content (str — markdown body), source_chunks (list[str] — citations from retrieval)
    - `ModuleContent`: title, lessons (list[LessonContent])
    - `CourseContent`: title, description, modules (list[ModuleContent])
    - Include `to_dict()` and `from_dict()` classmethods following the same pattern as `CourseStructure`
    - `CourseContent` should have a `to_json()` method for serialization

    **__init__.py** — Re-export `write_course` function (to be created in task 2).
  </action>
  <verify>python -c "from scorm_agents.writer.schema import LessonContent, ModuleContent, CourseContent; print('Schema OK')"</verify>
  <done>LessonContent, ModuleContent, CourseContent dataclasses importable and can be instantiated.</done>
</task>

<task type="auto">
  <name>Implement writer agent with multi-query retrieval and reranker</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    Create `agent.py` with async `write_lesson()` and `write_course()` functions:

    **`write_lesson(settings, lesson, module_title, course_title, doc_ids) -> LessonContent`**:
    1. Generate 3-5 query variations from lesson title + objectives + module context using LLM
       - Prompt: "Generate 3-5 search queries to find information about: {lesson.title}. Objectives: {objectives}. Context: this is part of module '{module_title}' in course '{course_title}'. Output ONLY a JSON list of query strings."
    2. Embed all queries via `create_embeddings(settings).aembed_documents(queries)`
    3. For each query embedding, search VectorStore with `n_results=50` (with doc_ids scope if available)
    4. Deduplicate results by chunk text
    5. Rerank all unique chunks with `RerankerClient.rerank(query=lesson.title, documents=chunks, top_n=10)`
    6. Build a grounded content generation prompt:
       - System: "You are a course content writer. Write a comprehensive lesson based ONLY on the provided source material. Do NOT invent information. Write in the SAME LANGUAGE as the source material. Write in Markdown format."
       - User: Include lesson title, objectives, and all reranked source chunks as numbered references
    7. Call LLM to generate lesson content (markdown)
    8. Return `LessonContent` with the generated content and source chunk texts as citations

    **`write_course(settings, structure, on_progress, doc_ids) -> CourseContent`**:
    - Iterate through all modules and lessons sequentially (parallelism deferred to Plan 4.3)
    - Call `write_lesson()` for each lesson
    - Pass `on_progress` callback for CLI display
    - Return assembled `CourseContent`

    **Important patterns to follow**:
    - Use `async/await` consistently (clients are async)
    - Use `RerankerClient` as async context manager (`async with`)
    - Truncate chunks to ≤8000 tokens before reranking (SPEC constraint)
    - Log intermediate steps via `on_progress` callback
    - Do NOT use LangGraph here — this is a pure async function, not a graph
  </action>
  <verify>python -c "from scorm_agents.writer.agent import write_lesson, write_course; print('Agent OK')"</verify>
  <done>write_lesson and write_course are importable. write_lesson implements multi-query RAG with reranker pipeline. write_course assembles full course content sequentially.</done>
</task>

## Success Criteria
- [ ] `LessonContent`, `ModuleContent`, `CourseContent` dataclasses exist and serialize
- [ ] `write_lesson()` implements full multi-query RAG pipeline: query generation → embed → search → dedupe → rerank → generate
- [ ] `write_course()` iterates through course structure and calls `write_lesson()` for each lesson
- [ ] Reranker integration uses existing `RerankerClient` from `clients/reranker.py`
- [ ] Source chunk truncation respects ≤8000 token limit for reranker
