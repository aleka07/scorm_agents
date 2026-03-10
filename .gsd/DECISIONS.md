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
