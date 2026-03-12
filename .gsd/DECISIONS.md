# DECISIONS.md — Architecture Decision Records

## ADR-001: LangGraph for Agent Orchestration
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Needed a framework for multi-agent pipeline with conditional flows, parallel execution, and state management.
**Decision**: Use LangGraph with `StateGraph` and `Send` API for parallel lesson processing.
**Rationale**: Proven with existing infrastructure (Qwen3.5-122B via OpenAI-compatible API), excellent support for multi-step pipelines, conditional edges, and subgraphs.

## ADR-002: Two-Stage Retrieval (Embedding + Reranker)
**Date**: 2026-03-10
**Status**: Accepted
**Context**: 4000+ pages across 20+ documents requires precise retrieval to avoid noise.
**Decision**: Qwen3-Embedding-8B for initial vector retrieval (top-50), Qwen3-Reranker-8B for re-ranking (top-10).
**Rationale**: Embedding-only retrieval insufficient for large corporate doc collections with overlapping terminology. Cross-encoder reranker adds ~200ms but massively improves precision.

## ADR-003: Docling for Document Processing
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Need to process PDF, DOCX, PPTX while preserving structure.
**Decision**: Use Docling `DocumentConverter` + `HierarchicalChunker`.
**Rationale**: Best-in-class layout understanding, structure preservation, LangChain integration, handles multiple formats natively.

## ADR-004: Adaptive Summarization
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Documents range from 10 to 200+ pages. Need summaries for Architect Agent.
**Decision**: Single-shot for docs ≤ ~50 pages, map-reduce for larger docs.
**Rationale**: Avoids unnecessary overhead for small docs while safely handling those exceeding LLM context window (131K tokens).

## ADR-005: SCORM 1.2 (not 2004)
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Target LMS is Chamilo, which only supports SCORM 1.2.
**Decision**: SCORM 1.2 with `imsmanifest.xml`, per-lesson SCOs, and `cmi.core.*` data model.
**Rationale**: Chamilo does not support SCORM 2004. SCORM 1.2 is simpler and universally supported.

## ADR-006: Qwen3-Embedding-8B for Embeddings
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Need multilingual embedding model with strong Russian support.
**Decision**: Qwen3-Embedding-8B served via separate vLLM instance.
**Rationale**: State-of-the-art MTEB multilingual score (70.58), 100+ languages, served via OpenAI-compatible `/v1/embeddings` endpoint.

---

## Phase 1 Decisions

### ADR-007: Async-First Client Wrappers
**Date**: 2026-03-10
**Status**: Accepted
**Context**: SPEC mandates asyncio throughout; clients will be used in async LangGraph nodes and parallel processing.
**Decision**: All client wrappers are async from day one.
**Rationale**: Avoids painful sync-to-async retrofit. LangChain wrappers support async natively.

### ADR-008: LangChain Wrappers for LLM/Embeddings + Custom Reranker Client
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Need LangGraph-compatible clients. Reranker uses non-standard `/v1/score` endpoint.
**Decision**: Use `ChatOpenAI` and `OpenAIEmbeddings` from `langchain-openai` for LLM and embeddings. Build a custom async `httpx` client for the reranker.
**Rationale**: LangChain wrappers are LangGraph-compatible out of the box. Reranker's `/v1/score` API is vLLM-specific and not covered by any LangChain integration.

### ADR-009: .env Configuration with pydantic-settings
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Need a configuration system for service endpoints and settings.
**Decision**: `.env` file with `pydantic-settings` for configuration.
**Rationale**: Simple, 12-factor compliant, widely understood. Sufficient for MVP.

### ADR-010: Thinking Mode Disabled by Default
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Qwen3 supports `/no_think` to disable chain-of-thought. Writer/Assessment agents need structured output, not thinking traces.
**Decision**: Thinking mode disabled by default in LLM client configuration. Can be enabled per-call if needed.
**Rationale**: Reduces token usage and latency. Architect Agent may enable it selectively for complex reasoning.

### ADR-011: Phase-Scoped Dependencies
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Full dependency set (docling, chromadb, etc.) is heavy and not needed for Phase 1.
**Decision**: Install only Phase 1 dependencies: `langchain-openai`, `langgraph`, `typer`, `pydantic-settings`, `httpx`.
**Rationale**: Faster setup, smaller environment, clearer dependency tracking per phase.

### ADR-012: Service Infrastructure Endpoints
**Date**: 2026-03-10
**Status**: Accepted
**Context**: Three vLLM services needed. User provided Docker launch commands.
**Decision**: Default endpoints:
- LLM: `http://192.168.8.7:8000/v1` (Qwen3.5-122B)
- Embedding: `http://192.168.8.7:8001/v1` (Qwen3-Embedding-8B, `--runner pooling`)
- Reranker: `http://192.168.8.7:8002/v1` (Qwen3-Reranker-8B, `--runner pooling`)
**Rationale**: All services run on the same host via Docker with `--network host`, different ports. Health check on startup to verify availability.

---

## Phase 12 Decisions

### ADR-013: Lower Single-Shot Summarization Threshold to 30k Tokens
**Date**: 2026-03-12
**Status**: Accepted
**Context**: Current `SINGLE_SHOT_THRESHOLD = 100_000` tokens (~300-400 pages). Phase 12 rewrites summarization with educational extraction (concepts, skills, definitions). Three problems with one-shotting large inputs:
1. **Lost in the Middle effect** — LLMs with >100k context windows lose detail from middle sections. Beginning and end are recalled well, but mid-document content (often the core material) gets generalized or omitted.
2. **TTFT & vLLM load** — A single 100k-token prompt causes ~30-40s prefill delay and risks OOM on concurrent requests.
3. **Map-Reduce with Docling chapters is strictly better** — Phase 12 adds native TOC extraction. 15 chapters × 5-7k tokens each = 15 parallel requests that hit vLLM's continuous batching sweet spot, produce complete per-chapter extraction, and finish faster than a single huge prompt.
**Decision**: Lower `SINGLE_SHOT_THRESHOLD` to `30_000` tokens (~100 pages). Everything above triggers Map-Reduce.
**Rationale**: 30k tokens is well within the "no middle loss" zone. Small docs (presentations, brochures, short manuals) still get fast single-shot processing. Large books and specs get the superior Map-Reduce path with Docling-native chapter boundaries.

### ADR-014: Chapter-Based Map-Reduce via Docling H1
**Date**: 2026-03-12
**Status**: Accepted
**Context**: Current `_split_by_size` does blind `text[i:i+max_chars]` slicing that can break mid-sentence.
**Decision**: For Map-Reduce, split by Docling H1 (chapter-level) headings extracted from the native TOC. Chapters that exceed the single-shot threshold themselves are split at H2 level. Each chunk is a logically complete section.
**Rationale**: Docling already parses document hierarchy. Using real chapter boundaries means the LLM always gets a complete, coherent section — no broken sentences, no lost context between arbitrary cuts. Each parallel Map request contains ~5-7k tokens (a single chapter), which is ideal for precise educational extraction.

