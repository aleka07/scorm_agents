---
phase: 5
plan: 2
wave: 1
---

# Plan 5.2: Writer Pipeline + Cleanup (5.2d, 5.2e, 5.2f)

## Objective
Replace the unpredictable ReAct Writer agent with a deterministic 3-step pipeline
using existing proven helpers, save chunks for inspection, and clean up deleted tools.

## Context
- `.gsd/DECISIONS.md` (ADR-057)
- `.gsd/milestones/v5.0-retrieval-quality/5/RESEARCH.md`
- `src/scorm_agents/writer/agent.py`
- `src/scorm_agents/writer/tools.py` (DELETE target)
- `src/scorm_agents/config.py`
- `src/scorm_agents/ingestion/pipeline.py`

## Tasks

<task type="auto">
  <name>5.2d — Chunk saving to data/chunks/</name>
  <files>src/scorm_agents/ingestion/pipeline.py</files>
  <action>
    After `convert_and_chunk()` returns chunks in the pipeline, add a chunk-saving step:
    
    ```python
    import json
    
    def _save_chunks(chunks: list[DocumentChunk], doc_id: str, chunks_dir: Path) -> None:
        """Save chunks as JSON for inspection (5.2d)."""
        chunks_dir.mkdir(parents=True, exist_ok=True)
        chunks_file = chunks_dir / f"{doc_id}_chunks.json"
        serialized = [
            {"text": c.text, "headings": c.headings, "chunk_index": c.chunk_index}
            for c in chunks
        ]
        with open(chunks_file, "w", encoding="utf-8") as f:
            json.dump(serialized, f, ensure_ascii=False, indent=2)
        logger.info("Saved %d chunks to %s", len(serialized), chunks_file)
    ```
    
    Call `_save_chunks(chunks, doc_id, Path(settings.output_dir).parent / "data" / "chunks")`
    after chunking but before ChromaDB ingestion.
    
    Match the pattern from `step1_ingest.py:save_chunks()`.
  </action>
  <verify>grep -c "save_chunks" src/scorm_agents/ingestion/pipeline.py</verify>
  <done>After conversion, chunks are saved as `data/chunks/{doc_id}_chunks.json` with `text`, `headings`, `chunk_index` per entry.</done>
</task>

<task type="auto">
  <name>5.2e — Replace ReAct Writer with deterministic pipeline</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    **Rewrite `write_lesson()`** to use the existing `_generate_queries()` + `_retrieve_and_rerank()`:
    
    1. Remove these imports:
       - `from langgraph.errors import GraphRecursionError`
       - `from langgraph.prebuilt import create_react_agent`
       - `from scorm_agents.writer.tools import create_writer_tools`
       - `from langchain_core.messages import HumanMessage`
    
    2. Add import: `from scorm_agents.clients.embeddings import embed_queries`
    
    3. Replace `WRITER_SYSTEM_PROMPT` (ReAct-specific) with a new generation-only prompt:
       ```python
       GENERATION_PROMPT = """\
       You are a Course Content Writer. Write a comprehensive, well-structured lesson
       based EXCLUSIVELY on the provided source chunks. 
       
       Rules:
       - Write in Markdown format starting with a level-1 heading
       - Write in the SAME LANGUAGE as the source material
       - Base content ONLY on the provided chunks — do NOT invent facts
       - Cover all learning objectives
       - Cite sources inline as [Source N]
       """
       ```
    
    4. Rewrite `write_lesson()`:
       ```python
       async def write_lesson(settings, lesson_title, objectives, module_title, 
                              course_title, doc_ids=None, relevant_headings=None,
                              callbacks=None):
           # Step 1: Generate search queries
           queries = await _generate_queries(
               settings, lesson_title, objectives, module_title, course_title,
               relevant_headings=relevant_headings, callbacks=callbacks)
           
           # Step 2: Retrieve + rank chunks  
           formatted_chunks = await _retrieve_and_rerank(
               settings, queries, lesson_title, doc_ids, callbacks=callbacks)
           
           if not formatted_chunks:
               return LessonContent(title=lesson_title, objectives=objectives,
                   content=f"# {lesson_title}\n\n*No relevant content found.*\n",
                   source_chunks=[])
           
           # Step 3: Generate lesson content
           llm = create_llm(settings, callbacks=callbacks)
           chunks_text = "\n\n---\n\n".join(
               f"[Source {i+1}]\n{c}" for i, c in enumerate(formatted_chunks))
           
           prompt = f"""{GENERATION_PROMPT}
           
           Lesson: {lesson_title}
           Module: {module_title}
           Course: {course_title}
           Objectives:
           {chr(10).join(f"- {o}" for o in objectives)}
           
           Source material:
           {chunks_text}"""
           
           config = {"callbacks": callbacks} if callbacks else {}
           response = await llm.ainvoke(prompt, config=config)
           
           return LessonContent(title=lesson_title, objectives=objectives,
               content=response.content, source_chunks=[])
       ```
    
    5. Fix `_retrieve_and_rerank()` L132: replace
       `await embeddings_client.aembed_documents(queries)` with
       `await embed_queries(embeddings_client, queries)`
    
    6. `write_course()` remains unchanged — it calls `write_lesson()`.
    
    CRITICAL: Keep `_generate_queries()` and `_retrieve_and_rerank()` exactly as-is
    (except L132 fix). They are proven code.
  </action>
  <verify>python -c "from scorm_agents.writer.agent import write_lesson; print('OK')"</verify>
  <done>`write_lesson()` is a 3-step deterministic pipeline: generate queries → retrieve chunks → generate content. Exactly 2 LLM calls per lesson. No ReAct agent, no tools, no recursion.</done>
</task>

<task type="auto">
  <name>5.2f — Delete writer/tools.py + config cleanup</name>
  <files>
    src/scorm_agents/writer/tools.py (DELETE)
    src/scorm_agents/config.py
  </files>
  <action>
    1. **Delete** `src/scorm_agents/writer/tools.py` entirely.
    
    2. **config.py**: Remove 2 settings from `Settings`:
       - `writer_recursion_limit: int = 50`
       - `writer_max_chapters_per_doc: int = 5`
    
    3. Verify no other files import from `scorm_agents.writer.tools`:
       ```
       grep -r "writer.tools" src/ tests/
       ```
       Expected: only `tests/test_phase7_agentic_retrieval.py` (handled in Plan 5.3)
       and `src/scorm_agents/writer/agent.py` (already removed in 5.2e).
  </action>
  <verify>test ! -f src/scorm_agents/writer/tools.py && python -c "from scorm_agents.config import Settings; s = Settings(); assert not hasattr(s, 'writer_recursion_limit'); print('OK')"</verify>
  <done>`writer/tools.py` deleted. `writer_recursion_limit` and `writer_max_chapters_per_doc` removed from Settings. No dangling imports.</done>
</task>

## Success Criteria
- [ ] Chunks saved as `data/chunks/{doc_id}_chunks.json` during ingestion
- [ ] `write_lesson()` uses `_generate_queries()` → `_retrieve_and_rerank()` → `llm.ainvoke()`
- [ ] No import of `create_react_agent`, `GraphRecursionError`, or `create_writer_tools` in `agent.py`
- [ ] `writer/tools.py` deleted
- [ ] `writer_recursion_limit` and `writer_max_chapters_per_doc` removed from Settings
- [ ] `_retrieve_and_rerank()` uses `embed_queries()` instead of `aembed_documents()`
