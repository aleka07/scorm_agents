---
phase: 2
plan: 2
wave: 2
---

# Plan 2.2: Instrument Pipeline with Langfuse Tracing

## Objective
Wire the Langfuse `CallbackHandler` through every LLM call site in the pipeline so that all LLM generations, retrieval queries, tool calls, and reranking operations produce Langfuse traces. Expose the trace URL in CLI output for easy access to the Langfuse dashboard.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 2 description)
- src/scorm_agents/tracing.py — from Plan 2.1
- src/scorm_agents/config.py — Settings with Langfuse fields
- src/scorm_agents/cli.py — main `create` command
- src/scorm_agents/clients/llm.py — `create_llm()`
- src/scorm_agents/clients/embeddings.py — `create_embeddings()`
- src/scorm_agents/clients/reranker.py — `RerankerClient`
- src/scorm_agents/architect/agent.py — `run_architect()`
- src/scorm_agents/writer/agent.py — `write_lesson()`
- src/scorm_agents/assessment/agent.py — `generate_lesson_assessment()`
- src/scorm_agents/ingestion/pipeline.py — `ingest_documents()`
- src/scorm_agents/ingestion/summarizer.py — `summarize_document()`
- src/scorm_agents/pipeline.py — LangGraph `run_pipeline()`

## Tasks

<task type="auto">
  <name>Instrument LLM/embedding client factories + agent call sites</name>
  <files>
    src/scorm_agents/clients/llm.py
    src/scorm_agents/clients/embeddings.py
    src/scorm_agents/architect/agent.py
    src/scorm_agents/writer/agent.py
    src/scorm_agents/assessment/agent.py
    src/scorm_agents/ingestion/summarizer.py
    src/scorm_agents/ingestion/pipeline.py
    src/scorm_agents/pipeline.py
  </files>
  <action>
    **Strategy**: Thread the `CallbackHandler` from CLI → pipeline → agent call sites.

    1. **`create_llm()`** — Add optional `callbacks: list | None = None` parameter. Pass to `ChatOpenAI(..., callbacks=callbacks)`.

    2. **`create_embeddings()`** — Same pattern: accept `callbacks`, pass to `OpenAIEmbeddings(..., callbacks=callbacks)`.

    3. **`ingest_documents()`** — Accept `langfuse_handler` parameter. Pass callbacks to `create_llm()` and `create_embeddings()`. Thread to `summarize_document()`.

    4. **`summarize_document()`** — Accept optional `callbacks` parameter. Pass to `llm.ainvoke(messages, config={"callbacks": callbacks})` for all LLM calls (single-shot and map-reduce).

    5. **`run_architect()`** — Accept optional `callbacks` parameter. Pass to `create_llm(settings, callbacks=callbacks)`. Pass to `agent.ainvoke(..., config={"callbacks": callbacks})`.

    6. **`write_lesson()`** — Accept optional `callbacks` parameter. Pass to `create_llm(settings, callbacks=callbacks)` and to all `llm.ainvoke()` calls including query generation and content generation.

    7. **`generate_lesson_assessment()`** — Same pattern as write_lesson.

    8. **`run_pipeline()`** — Accept optional `callbacks` parameter. Thread through `LessonState` (add `callbacks` field) so `process_lesson` can forward to writer/assessment agents.

    **Do NOT**: Make callbacks global state. Always thread explicitly.
    **Why**: Explicit threading is testable and avoids hidden coupling.
  </action>
  <verify>pytest tests/ -v</verify>
  <done>
    - Every LLM call receives callbacks when provided
    - Pipeline works unchanged when callbacks is None
    - Existing tests still pass
  </done>
</task>

<task type="auto">
  <name>Wire CLI and expose trace URL</name>
  <files>
    src/scorm_agents/cli.py
  </files>
  <action>
    In the `create` command:

    1. Import `get_langfuse_handler`, `get_trace_url` from `scorm_agents.tracing`.
    2. Early in the command: `handler = get_langfuse_handler(settings)`.
    3. Build `callbacks = [handler] if handler else None`.
    4. Pass `callbacks` to `ingest_documents()`, `run_architect()` (via `_interactive_architect_loop`), and `run_pipeline()`.
    5. After pipeline completes, call `trace_url = get_trace_url(handler)`. If not None, print: `🔗 Langfuse trace: {trace_url}`.
    6. If handler exists, call `handler.flush()` before exiting to ensure all events are sent.

    Also add a `--langfuse / --no-langfuse` CLI flag that overrides `settings.langfuse_enabled`.
  </action>
  <verify>scorm-agents create --help | grep langfuse</verify>
  <done>
    - CLI accepts --langfuse flag
    - Langfuse handler created and threaded when enabled
    - Trace URL printed after run
    - handler.flush() called at exit
  </done>
</task>

<task type="auto">
  <name>Write tests for tracing integration</name>
  <files>
    tests/test_tracing.py [NEW]
  </files>
  <action>
    Create `tests/test_tracing.py` with:

    1. `test_handler_none_when_disabled` — Settings with `langfuse_enabled=False` → returns None
    2. `test_handler_created_when_enabled` — Settings with `langfuse_enabled=True` + mock keys → returns CallbackHandler (mock langfuse import if not installed)
    3. `test_trace_url_none_when_no_handler` — `get_trace_url(None)` → None
    4. `test_callbacks_threaded_through_pipeline` — Mock `create_llm` and verify `callbacks` kwarg is passed when handler is not None
    5. `test_pipeline_works_without_langfuse` — Verify `callbacks=None` does not break any function signatures
  </action>
  <verify>pytest tests/test_tracing.py -v</verify>
  <done>All tracing tests pass</done>
</task>

## Success Criteria
- [ ] All LLM calls, embedding calls, and reranking calls are instrumented with Langfuse callback
- [ ] CLI prints trace URL when Langfuse is enabled
- [ ] Pipeline works identically when `LANGFUSE_ENABLED=false` (graceful degradation)
- [ ] All existing tests pass
- [ ] New tracing tests pass
