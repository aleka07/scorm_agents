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

---

## Phase 16 Decisions

### ADR-015: Async Chunk+Convert Endpoint via Docling Serve
**Date**: 2026-03-16 (updated after API testing)
**Status**: Accepted
**Context**: Phase 16 replaces local CPU Docling with GPU-accelerated Docling Serve (`http://192.168.0.196:5001`, v1.14.3). Two strategies: (A) single chunk+convert call, or (B) convert remotely then chunk locally. API testing revealed the sync endpoint has a server-side `DOCLING_SERVE_MAX_SYNC_WAIT=120` limit — any PDF >120s processing time gets HTTP 504. Must use the **async** flow.
**Decision**: Option A with **async endpoint**: `POST /v1/chunk/hybrid/file/async` → poll `GET /v1/status/poll/{task_id}?wait=30` → fetch `GET /v1/result/{task_id}`. Returns `ChunkedDocumentResultItem[]` with `text`, `headings`, `chunk_index`.
**Rationale**: One logical operation replaces both `converter.py` and `chunker.py`. Async flow has no timeout limit. Tested with 6.8MB PDF — 306 chunks, 99.8s, 100% heading coverage. See `.gsd/research/phase16-docling-serve-api-test.md`.

### ADR-016: No Local Fallback
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Could implement try-remote-else-local fallback for resilience, but adds complexity.
**Decision**: Hard dependency on Docling Serve. No local fallback. If the service is down, the pipeline fails with a clear error.
**Rationale**: Keeps implementation simple. Docling Serve runs on the same LAN as the bot. The service is stable and can be restarted if needed.

### ADR-017: Qwen3-Embedding-8B Tokenizer for Remote Chunking
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Docling Serve defaults to `sentence-transformers/all-MiniLM-L6-v2` tokenizer for chunk size calculation. Our embedding model is `Qwen/Qwen3-Embedding-8B`.
**Decision**: Pass `chunking_tokenizer="Qwen/Qwen3-Embedding-8B"` in every chunk request.
**Rationale**: Ensures chunk token counts match our embedding model's tokenization, producing optimally-sized chunks for RAG.

### ADR-018: OCR Enabled on Docling Serve
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Local Docling had OCR disabled. Docling Serve runs GPU-accelerated OCR (easyocr by default).
**Decision**: Leave OCR enabled (server default `convert_do_ocr=true`).
**Rationale**: GPU-accelerated OCR is fast and improves quality for scanned PDFs. No performance penalty on GPU.

### ADR-019: Keep docling Python Package Installed
**Date**: 2026-03-16
**Status**: Accepted
**Context**: With Option A, local `docling` imports in `converter.py` and `chunker.py` are no longer used. Could remove the ~2GB package.
**Decision**: Keep `docling` in `pyproject.toml` for now. Do not remove the dependency yet.
**Rationale**: May need it for future local development/testing. Can be removed in a follow-up cleanup phase.

### ADR-020: Manual API Testing Before Code Changes
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Need to verify Docling Serve API works correctly with actual test files before writing integration code.
**Decision**: Before any code changes, manually test the `/v1/chunk/hybrid/file` endpoint with a user-provided test file. Verify response format, chunk quality, and heading extraction.
**Rationale**: Empirical validation prevents building on untested assumptions about the API response format.

---

## Phase 11 Decisions

### ADR-021: Simple Pre-Configuration Before Pipeline
**Date**: 2026-03-16
**Status**: Accepted
**Context**: ROADMAP proposed three configuration modes (AI decide / Manual / Mix) with a full NL editing loop. User wants simplicity.
**Decision**: Simple pre-configuration step RIGHT AFTER upload, BEFORE the pipeline runs. Bot asks two questions: (1) course duration in hours (default: 2), (2) number of sections/modules. These parameters are passed to the Architect Agent, which uses them as constraints when generating the `CourseStructure`. No "3-mode" flow.
**Rationale**: Users want quick, predictable setup — not a complex configuration wizard. Two questions + sensible defaults = fast path to generation.

### ADR-022: Progressive Syllabus Display
**Date**: 2026-03-16
**Status**: Accepted
**Context**: CourseStructure can have many modules/lessons/objectives. Full dump in one Telegram message is overwhelming.
**Decision**: Show compact view first (module titles + lesson count per module). User can tap "Show details" per module to expand lesson titles and objectives.
**Rationale**: Keeps the initial message scannable while allowing drill-down when needed.

### ADR-023: Preserve Syllabus State on Navigation
**Date**: 2026-03-16
**Status**: Accepted
**Context**: User may navigate away (/menu) during syllabus review and come back later.
**Decision**: Persist the syllabus configuration state (user preferences + generated structure) in the database. If user returns to the upload/course flow, restore the pending syllabus instead of starting over. Do NOT clear state on navigation.
**Rationale**: Consistent with how pending uploads already survive navigation (Phase 8 pattern).

### ADR-024: No Approval Gate — Informational Syllabus Display
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Considered adding an "approve/edit" step after architect generates the syllabus. Would require pausing the pipeline, NL editing loop, and timeout handling.
**Decision**: Show the generated syllabus in Telegram as an informational message (progressive format per ADR-022), then continue straight to content generation without pausing for approval. No editing loop, no approval button.
**Rationale**: Keeps the pipeline simple and fast. User already set their constraints (hours, sections) upfront. If the result is bad, they can regenerate. Avoids all complexity of suspended jobs, NL editing, and AFK timeouts.

