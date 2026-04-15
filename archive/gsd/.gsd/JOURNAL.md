# JOURNAL.md — Development Log

## 2026-03-11: TODO Items — ConnectTimeout, Langfuse, Noisy Logs
- `config.py`: Added `llm_timeout: float = 300.0` for parallel fan-out
- `clients/llm.py`: Pass `request_timeout` + `max_retries=3` to ChatOpenAI; pop `callbacks` from overrides
- `writer/agent.py`: `_generate_queries()` now passes `config={"callbacks": callbacks}` to `ainvoke()`
- `cli.py`: Suppress noisy loggers (rapidocr, asyncio, httpx, httpcore, docling.pipeline)
- Langfuse default-on: confirmed already working — `langfuse_enabled=True` + keys in `.env`
- All 23 tests pass

## 2026-03-10: TODO Items — Smart Ingestion + Scoped Tools
- `store.py`: Added `has_document(doc_id)` method (metadata query, limit=1)
- `pipeline.py`: Smart skip — checks ChromaDB + summary file before processing each doc
- `tools.py`: `create_architect_tools(settings, doc_ids=None)` — filters all 4 tools by scope
- `agent.py`: Passes `doc_ids` through to tools
- `cli.py`: Derives `doc_ids = [f.stem for f in discover_documents(docs)]` and passes to architect
- Verified: `has_document()` correct, scoped/unscoped tools create properly, pipeline imports clean

## 2026-03-10: Project Initialized
- Ran `/new-project` workflow
- Deep questioning phase: documented requirements for SCORM course agent system
- Researched: Docling, Qwen3-Embedding-8B, Qwen3-Reranker-8B, RAG architectures, Chamilo SCORM 1.2
- Finalized SPEC.md
- Created ROADMAP.md with 6 phases
- Key architecture: LangGraph multi-agent pipeline with two-stage RAG retrieval
