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

---

## Phase 12 Discussion Decisions

### ADR-025: Retrieve Full DoclingDocument from Docling Serve
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Phase 16 switched to Docling Serve with `include_converted_doc=false` — only chunks returned. Phase 12 needs the full DoclingDocument for native TOC extraction and `export_to_markdown()`.
**Decision**: Set `include_converted_doc=true` in the Docling Serve request. Parse the returned DoclingDocument to extract native TOC (heading hierarchy) and full markdown text.
**Rationale**: The full DoclingDocument provides 100% accurate TOC (no LLM hallucination) and structured markdown export — both critical for Phase 12's educational extraction pipeline.

### ADR-026: Chapter Splitting Fallback Chain
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Not all PDFs have structured headings (especially scanned documents). Need a robust fallback when Docling doesn't find H1 headings.
**Decision**: Fallback chain: H1 chapters → H2 sections → sentence-boundary-aware text splitting (not blind char slicing).
**Rationale**: Ensures every document gets reasonable chapter boundaries regardless of structure quality.

### ADR-027: Summary Format Migration — No Backward Compatibility
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Phase 12 changes summary JSON from `{summary, toc}` (text) to `{native_toc, educational_summary}` (structured). Architect tools read the old format.
**Decision**: Replace the format entirely. No backward compatibility layer. Update architect tools to read the new structure.
**Rationale**: Pipeline regenerates all data on each run — no persistent old-format data to support. Clean break is simpler.

### ADR-028: Hybrid B+C Summarization — TOC + Chapter Intros, Not Full Map-Reduce
**Date**: 2026-03-16
**Status**: Accepted (supersedes ADR-013/014 approach)
**Context**: Original Phase 12 plan (ADR-013/014) called for full Map-Reduce: split by H1 chapters, LLM extracts concepts/skills from each chapter (15+ LLM calls), then reduce to global profile. Research showed simpler approaches exist (K-means clustering, rolling chain). User pointed out that feeding full document text to LLM is wasteful.
**Decision**: Hybrid approach:
  1. **TOC** — extracted from DoclingDocument (zero LLM cost, 100% accurate)
  2. **Chapter markdown** — split full markdown by H1 headings, save each chapter to disk
  3. **One LLM call** — send TOC + first 2-3 paragraphs of each chapter → LLM generates educational profile (target_audience, core_topics, extractable_skills)
  4. **Architect reads chapters on demand** — via new `get_chapter_text()` tool (see ADR-029)
**Rationale**: 1 LLM call vs 16. Same quality — TOC is exact, educational profile captures themes. Deep reading delegated to Architect Agent who decides which chapters to read in full. Best of both worlds: cheap summarization + accurate Architect planning.

### ADR-029: New Architect Tool — get_chapter_text()
**Date**: 2026-03-16
**Status**: Accepted
**Context**: With hybrid B+C approach, Architect gets TOC + educational profile but may need full chapter content for detailed course planning. Previously had no way to read specific document sections.
**Decision**: Add `get_chapter_text(doc_id, chapter_title)` tool to Architect Agent. Returns the full markdown of a specific chapter (~3-7k tokens). Chapters are stored as individual `.md` files during ingestion, split from the full DoclingDocument markdown by H1 headings.
**Rationale**: Architect is a ReAct agent — it can decide which chapters to read in full based on the TOC and educational profile. This replaces the need for the summarizer to process every chapter via LLM. Moves deep reading from batch processing (summarizer) to on-demand (Architect).

---

## Phase 13 Discussion Decisions

### ADR-030: Per-Lesson doc_id Routing via Architect
**Date**: 2026-03-16
**Status**: Accepted (revised after discussion)
**Context**: Users can upload multiple documents on different topics (e.g., SQL book + HR manual). Without per-lesson filtering, Writer Agent searches ALL docs and reranker may pick irrelevant chunks.
**Decision**: Add `source_doc_ids: list[str]` to `Lesson` schema. Architect Agent specifies which document(s) each lesson draws from. Pipeline passes per-lesson doc_ids to Writer Agent instead of global doc_ids.
**Rationale**: With doc_id filtering, reranked chunks are guaranteed to come from the relevant document(s). Combined with heading context (ADR-033), this dramatically reduces noise for multi-doc courses.

### ADR-031: No Structured Outputs (Pydantic with_structured_output) — Deferred
**Date**: 2026-03-16
**Status**: Deferred
**Context**: Phase 13 ROADMAP included using `llm.with_structured_output()` for Assessment and Architect JSON. This requires vLLM's `guided_json` / `tool_choice` support with Qwen3.5-122B. Not tested.
**Decision**: Skip structured outputs in Phase 13. Keep current JSON parsing (manual `json.loads()` + fence stripping + retry). Can revisit after testing Qwen structured output compatibility with vLLM.
**Rationale**: Risk of breaking working pipeline for untested feature. Current JSON parsing with retry is reliable enough. Structured outputs can be a separate future phase after empirical validation.

### ADR-032: Reranker top_n Default 15, Configurable via Env
**Date**: 2026-03-16
**Status**: Accepted (revised: 8 → 15)
**Context**: Current `reranker_top_n=20` sends ~40K tokens of context to Writer LLM. 8 was considered but may be too few for broad topics. With per-lesson doc_id filtering (ADR-030), chunks are already more focused.
**Decision**: Change default from 20 to 15. Keep configurable via `SCORM_RERANKER_TOP_N` environment variable (already works via pydantic-settings).
**Rationale**: 15 chunks (~30K tokens) from the **right document** (via doc_id filter) is better than 20 chunks from all docs. Sweet spot between focus and coverage.

### ADR-033: Split Phase 13 Into Independent Tasks
**Date**: 2026-03-16
**Status**: Accepted (revised scope — 3 tasks after Phase 12.5)
**Context**: Phase 13 combines multiple tasks. Each is independent and testable separately.
**Decision**: Split into independent plans within Phase 13. Three tasks (revised from four): (1) assessment grounding in lesson text only, (2) heading context in retrieved chunks, (3) per-lesson doc_id routing via Architect. Structured outputs deferred (ADR-031). Reranker_top_n reduction moved to Phase 12.5 (ADR-034).
**Rationale**: Smaller tasks = easier to test, debug, and verify. Each change can be verified in isolation.

---

## Phase 12.5 Decisions

### ADR-034: Bypass Reranker — Embedding-Only Retrieval (Default Off)
**Date**: 2026-03-16
**Status**: Accepted (supersedes ADR-002 two-stage retrieval as default; supersedes ADR-032 top_n tuning)
**Context**: DEBUG.md analysis of `digital_twin_book.pdf` showed 19/20 sources irrelevant for lesson generation. Root cause: reranker scores semantically-close-but-topically-irrelevant chunks (bios, forewords) high. ADR-002 justified reranker for "4000+ pages across 20+ docs" but actual use is 1-3 docs. Qwen3-Embedding-8B (MTEB 70.58) cosine similarity is sufficient for single-doc retrieval. Chunk analysis showed only 3/740 (0.4%) are noise — problem is retrieval precision, not data quality.
**Decision**: Make reranker optional via `SCORM_RERANKER_ENABLED` env toggle (default: `false`). When off, Writer Agent uses cosine-ranked top-N directly from ChromaDB. New `retrieval_top_n=15` setting. Reranker code stays in codebase for future re-enablement.
**Rationale**: Simplifies pipeline (one fewer vLLM instance), saves ~16GB VRAM, reduces latency. Cosine similarity with doc_id filtering (Phase 13) is sufficient. Keeps door open to re-enable if multi-doc use cases demand it.

### ADR-035: Re-ingest Old-Format Documents
**Date**: 2026-03-16
**Status**: Accepted
**Context**: `digital_twin_book.pdf` was ingested before Phase 12 (old `map_reduce` summarization). Its `summary.json` lacks the `chapters` key, causing `get_chapter_text` to return "No chapters available" — Architect Agent can't deep-read chapters for course planning.
**Decision**: Phase 12.5 includes re-ingestion of test documents through the Phase 12 pipeline (Docling Serve + chapter extraction). Delete old `summary.json` + ChromaDB data for affected docs, then re-run ingestion.
**Rationale**: Phase 12 fundamentally changed the summary format (ADR-027: no backward compatibility). Old docs must be re-ingested to use new Architect tools (`get_chapter_text`, structured TOC).

### ADR-036: Cosine-Ranked Retrieval Without Reranker
**Date**: 2026-03-16
**Status**: Accepted
**Context**: With reranker bypassed (ADR-034), need a ranking strategy for the deduplicated chunks returned by multi-query ChromaDB retrieval.
**Decision**: Keep `n_results=50` per query (unchanged). Capture ChromaDB `distances` alongside `documents`. During deduplication, keep the **best** (smallest) distance for each unique chunk. After dedup, sort by distance ascending and return top `retrieval_top_n` (default: 15). Single function with if/else in `_retrieve_and_rerank()` (Option A).
**Rationale**: 50 per query maximizes candidate pool — dedup is cheap. Cosine distance from Qwen3-Embedding-8B (MTEB 70.58) is sufficient for single/few-doc retrieval. Option A minimizes code surface.

### ADR-037: Re-ingestion Strategy — Delete and Re-run
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Old-format documents (pre-Phase 12) need re-ingestion. Could build a CLI command or do one-time manual cleanup.
**Decision**: One-time manual operation: delete old ChromaDB data + old `summary.json` for affected doc(s), then re-run the full ingestion pipeline. No new CLI command.
**Rationale**: Only `digital_twin_book.pdf` needs re-ingestion currently. Building a CLI for a one-time op is overengineering.

### ADR-038: Health Check Shows Reranker as "Disabled"
**Date**: 2026-03-16
**Status**: Accepted
**Context**: `cli.py` health check pings the reranker endpoint. With reranker off by default, the check would fail.
**Decision**: When `reranker_enabled=false`, show reranker status as "⏭ Disabled" instead of pinging the endpoint.
**Rationale**: Avoids false alarms in health checks.

### ADR-039: Noise Filtering at Ingestion — Deferred
**Date**: 2026-03-16
**Status**: Deferred
**Context**: DEBUG.md identified book metadata, author bios, and forewords in ChromaDB. Analysis showed only 3/740 chunks (0.4%) are noise.
**Decision**: Do not add ingestion-level noise filtering in Phase 12.5. Revisit if noise becomes a measurable problem after Phase 13 `doc_id` routing.
**Rationale**: 0.4% noise rate doesn't justify the complexity. Phase 13's per-lesson doc_id routing will solve the bigger problem (cross-document contamination).

---

## Phase 13 Discussion Decisions (2026-03-16)

### ADR-040: Keep source_chunks for Audit, Remove from Assessment Prompt
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Assessment LLM receives raw `source_chunks` (noisy RAG chunks) alongside lesson content. DEBUG.md showed 19/20 chunks irrelevant — assessment questions test noise, not lesson material.
**Decision**: Keep `source_chunks` field in `LessonContent` for audit/traceability. Remove `source_chunks` from the assessment prompt entirely — feed ONLY `lesson_content.content` (the already-generated markdown).
**Rationale**: The generated lesson content is already filtered and coherent. Assessment should test what the lesson teaches, not random RAG noise. Keeping the field allows debugging retrieval quality without polluting assessment generation.

### ADR-041: Heading Context Format — `[Контекст: ...]` Prefix
**Date**: 2026-03-16
**Status**: Accepted
**Context**: ChromaDB stores `headings` as JSON metadata per chunk (pipeline.py L210). Writer's `_retrieve_and_rerank()` never fetches metadata — only documents + distances. Need to surface heading context to Writer LLM.
**Decision**: Format retrieved chunks as `[Контекст: Heading1 > Heading2]\n{text}` before sending to Writer LLM. Request `include=["metadatas"]` in ChromaDB queries.
**Rationale**: Matches the doc-language convention (Russian). Gives the Writer LLM structural awareness of where each chunk originates in the source document.

### ADR-042: Per-Lesson doc_id Fallback — Use All Documents
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Per-lesson `source_doc_ids` (ADR-030) requires Architect LLM to output a new field in JSON. Without structured outputs (ADR-031 deferred), the LLM may omit the field.
**Decision**: If `source_doc_ids` is empty or missing for a lesson, fall back to ALL doc_ids (current behavior). No error, no warning — silent fallback.
**Rationale**: Graceful degradation. Single-doc courses (the common case) work identically. Multi-doc courses get improved precision when the Architect cooperates, and don't break when it doesn't.

### ADR-043: Docling Serve Cache Clear After Batch Processing
**Date**: 2026-03-16
**Status**: Accepted
**Context**: Known Docling Serve bug (Issues #366, #474, Discussion #2115) — no `gc.collect()` or `torch.cuda.empty_cache()` after processing. PyTorch tensors accumulate, causing OOM crashes. Confirmed on docling-serve 1.14.3 / docling 2.80.0. Built-in endpoint `GET /v1/clear/converters` exists.
**Decision**: Call `GET {docling_serve_url}/v1/clear/converters` from the ingestion pipeline after each document batch completes. Use existing `httpx.AsyncClient` in `DoclingServeClient`.
**Rationale**: Prevents OOM that crashed the main pipeline. Doesn't kill the service — just flushes cached models. They reload on next request. Minimal latency cost vs. catastrophic failure.

### ADR-044: Re-ingest Old-Format Documents Before Phase 13
**Date**: 2026-03-16
**Status**: Accepted (pre-requisite for Phase 13)
**Context**: `digital_twin_book.json` still has old `map_reduce` format (no `chapters` key, no `native_toc`). `get_chapter_text` tool returns "No chapters available". Phase 12.5 planned re-ingestion (ADR-037) but it was not executed.
**Decision**: Phase 13 Task 0 — re-ingest `digital_twin_book.pdf`: delete old `summary.json` + ChromaDB data, re-run pipeline through Phase 12 (Docling Serve + chapter extraction).
**Rationale**: Architect Agent cannot plan courses properly without `get_chapter_text`. Must be fixed before context isolation work.

### ADR-045: Native TOC Extraction — 3-Tier Fallback with Chunk Headings
**Date**: 2026-03-17
**Status**: Accepted (bugfix)
**Context**: `extract_native_toc` always returned `[]` for all documents. Root cause: (1) the function parsed raw JSON dicts with guessed field names (`type == "heading"`), but real Docling Serve returns typed `DoclingDocument` JSON with `$ref` pointers and `label == "section_header"`, (2) even with corrected parsing, Docling's layout model doesn't classify headings as `SectionHeaderItem` for many PDFs (no structural PDF heading tags). However, the `HybridChunker` does extract heading context — 306/307 chunks had headings in metadata.
**Decision**: 3-tier fallback in `extract_native_toc`:
  1. **DoclingDocument API** — `model_validate(json)` → `iterate_items()` → collect `SectionHeaderItem`/`TitleItem`
  2. **Raw JSON parsing** — check `texts[].label in ("section_header", "title")`
  3. **Chunk headings** — deduplicated top-level headings from `HybridChunker` metadata
Also: `get_document_toc` falls back to `chapters` map when `native_toc` is empty; `get_chapter_text` has fuzzy substring matching.
**Rationale**: Tests used fake JSON that didn't match real Docling output — bug was hidden. Chunk headings are the most reliable source since `HybridChunker` always extracts hierarchical context regardless of PDF structure quality.

### ADR-046: Unified TOC Extraction — Remove Duplicate Local Path
**Date**: 2026-03-17
**Status**: Accepted
**Context**: `pipeline.py` had two separate functions: `extract_native_toc` (for remote JSON) and `_extract_toc_from_local_doc` (for local `DoclingDocument` objects). Both were broken differently.
**Decision**: Remove `_extract_toc_from_local_doc`. Local path converts `result.document.model_dump()` and calls the same `extract_native_toc`. One function, one codepath.
**Rationale**: DRY. Avoids having two broken implementations when one correct one suffices.

---

## Phase 4 Discussion Decisions

### ADR-047: Soft Query Augmentation for Heading Pass-Through
**Date**: 2026-03-17
**Status**: Accepted
**Context**: Architect Agent reads documents via `get_document_toc()`, `get_chapter_text()`, and `search_documents()` and knows which sections are relevant per lesson. But this knowledge is lost — Writer must re-discover relevant sections from scratch. Three options considered: (A) hard ChromaDB metadata filter on headings, (B) soft query augmentation — inject headings into query generation prompt, (C) hybrid A+B.
**Decision**: Option B — Soft Query Augmentation. Add `relevant_headings: list[str]` to `Lesson` schema. Architect populates it during course planning. Writer passes headings to `_generate_queries()` prompt: "Focus on sections: {headings}". No ChromaDB `where` clause changes.
**Rationale**: Hard filtering (Option A) is brittle — heading text from Architect (e.g., "Глава 3: Цифровые двойники") may not exactly match ChromaDB metadata (e.g., ["Цифровые двойники"]). Soft augmentation works with approximate names, keeps the pipeline simple, and complements existing `[Контекст: ...]` heading context (ADR-041).

### ADR-048: Silent Fallback When Headings Absent
**Date**: 2026-03-17
**Status**: Accepted
**Context**: Architect LLM may omit the new `relevant_headings` field (same risk as `source_doc_ids`, ADR-042).
**Decision**: If `relevant_headings` is empty or missing, Writer falls back to current behavior — generates queries from title and objectives only. No error, no warning.
**Rationale**: Graceful degradation. Follows ADR-042 pattern. Single-doc courses work identically. Multi-section targeting is a bonus when Architect cooperates.

---

## Phase 6 Discussion Decisions

### ADR-049: Revert Map-Reduce → Single-Shot Hybrid B+C Summarization
**Date**: 2026-03-17
**Status**: Accepted (supersedes Phase 3 Map-Reduce; reverts to ADR-028 Hybrid B+C)
**Context**: Phase 3 replaced the single-shot Hybrid B+C summarizer with Map-Reduce by heading groups. Real-data test on `digital_twin_book.pdf` (1981 chunks, 121 heading groups) showed: 122 LLM calls, ~30 min total, 5/121 JSON parse errors. This is unacceptable for production (Telegram bot users wait). Analysis: Architect Agent only uses `target_audience`, `core_topics`, `extractable_skills` from the profile — never uses per-heading `heading_summaries`.
**Decision**: Revert `summarize_document()` to Hybrid B+C (ADR-028): 1 LLM call with TOC + chapter intros → educational profile. Keep Map-Reduce code as dead code (not called by default). Update `test_phase3` tests to match new behavior.
**Rationale**: 1 LLM call (~30s) vs 122 (~30 min). Same quality for Architect's needs. Per-heading summaries are a nice-to-have that can be re-enabled via config flag in the future.

---

## Phase 7 Discussion Decisions

### ADR-050: Per-Document Chapter Read Limit (3-5 per doc)
**Date**: 2026-03-17
**Status**: Accepted
**Context**: Architect Agent calls `get_chapter_text` exhaustively — reading every chapter sequentially instead of using `search_documents`. A global session cap (e.g., max 2 total) is too restrictive for multi-doc courses.
**Decision**: Implement a per-document call-count guard on `get_chapter_text`: max 3-5 calls per `doc_id` per agent session. Exact value configurable. After limit hit, tool returns a warning message instead of content.
**Rationale**: Per-doc limit allows Architect to read a few chapters from each document while preventing exhaustive reading of any single document.

### ADR-051: Architect max_iterations = 15-20
**Date**: 2026-03-17
**Status**: Accepted
**Context**: `create_react_agent()` currently has no `max_iterations` — defaults to LangGraph's 25. Architect can loop indefinitely calling tools.
**Decision**: Set `max_iterations` to 15-20 in `create_react_agent()`. Combined with search-first system prompt hardening and `get_chapter_text` WARNING in tool description.
**Rationale**: 15-20 iterations is enough for: list_documents (1) + summaries (1-5) + TOCs (1-5) + search (2-3) + chapter reads (2-3) + final output (1) = ~15. Prevents runaway loops.

### ADR-052: Full ReAct Writer Agent with Tools
**Date**: 2026-03-17
**Status**: Accepted (replaces deterministic hybrid from roadmap)
**Context**: Roadmap proposed deterministic hybrid retrieval for Writer (vector search + auto-fetch top-3 chapters). User preferred full ReAct agent for flexibility.
**Decision**: Phase 7B converts Writer from a fixed pipeline to a ReAct agent with tools: `search_chunks(query)` (vector search), `get_chapter_text(doc_id, chapter_title)` (full section text). Same anti-exhaustive-read guards as Architect: max_iterations, search-first prompt, per-doc chapter limit. Deduplication: remove chunks whose text is a subset of fetched chapter text before feeding to LLM.
**Rationale**: ReAct Writer can adaptively decide what to read per lesson — more flexible than deterministic top-3. Guards prevent the same exhaustive-read problem. Model handles 128K context so token budget is not a concern.

### ADR-053: Phased Execution — 7A Before 7B
**Date**: 2026-03-17
**Status**: Accepted
**Context**: 7A (Architect fix) and 7B (ReAct Writer) are independent but 7A is lower risk.
**Decision**: Execute 7A first, verify improvement, then execute 7B. Quality checkpoint between the two.
**Rationale**: Isolates changes for easier debugging. 7A may already improve overall quality enough to adjust 7B scope.

---

## Phase 5 Discussion Decisions (2026-03-20)

### ADR-054: Instruct-Prefix for Query Embeddings
**Date**: 2026-03-20
**Status**: Accepted (critical fix)
**Context**: Qwen3-Embedding-8B is an asymmetric retrieval model — documents are embedded without prefix, but queries MUST use `Instruct: Given a user question, retrieve relevant document passages that answer it\nQuery:{query}`. User's standalone `step2_search.py` correctly applies this prefix and retrieval works well. However, LangChain's `OpenAIEmbeddings.embed_query()` simply calls `embed_documents()` internally — **no prefix is added**. Source code inspection confirmed: `embed_query(text)` → `embed_documents([text])[0]`. Additionally, `writer/agent.py:_retrieve_and_rerank()` called `aembed_documents()` for queries (L132), compounding the issue.
**Decision**: Add Instruct-prefix to `embed_query()` in `embedder.py`. Use `aembed_documents([formatted_query])` directly with the prefix, bypassing LangChain's `aembed_query()`. Constant `QUERY_INSTRUCT_PREFIX` defined in the module.
**Rationale**: Without the prefix, query and document embeddings are in misaligned semantic spaces — cosine similarity scores are degraded, leading to irrelevant chunks. This is likely the root cause of the "chunks not on topic" issues the user observed.

### ADR-055: Docling Serve Parameter Alignment with step1_ingest.py
**Date**: 2026-03-20
**Status**: Accepted
**Context**: User's `step1_ingest.py` passes 5 additional parameters to Docling Serve that the main pipeline (`docling_client.py`) omits: `convert_pipeline=standard`, `convert_image_export_mode=placeholder`, `convert_do_ocr=true`, `convert_table_mode=accurate`, `convert_do_picture_description=true`, `chunking_tokenizer=Qwen/Qwen3-Embedding-0.6B`. User confirmed `step1_ingest.py` produces good quality chunks.
**Decision**: Add all 5 parameters to `DoclingServeClient._submit_task()`. Note: `chunking_tokenizer` uses the smaller `Qwen3-Embedding-0.6B` tokenizer (same vocabulary as 8B, faster on server side). `convert_table_mode=accurate` uses transformer-based table detection.
**Rationale**: Match the proven configuration. ADR-017 already specified using Qwen tokenizer but the lighter 0.6B variant is correct for Docling Serve (only needs tokenizer, not full model).

### ADR-056: Docling Serve Retry with Backoff (30min Restart Tolerance)
**Date**: 2026-03-20
**Status**: Accepted
**Context**: Docling Docker container restarts every ~30 minutes. Current `DoclingServeClient` has no retry logic — any request during restart fails fatally. Health check is also single-attempt.
**Decision**: Add retry logic to `convert_and_chunk()` (3 attempts, 30s delay) and `health_check()` (3 attempts, 10s delay). Catch `httpx.ConnectError`, `httpx.ReadTimeout`, and `DoclingServeError`. New config settings: `docling_max_retries=3`, `docling_retry_delay=30.0`.
**Rationale**: 30s retry delay aligns with typical Docker restart time. 3 attempts covers a full restart cycle. Settings are configurable via env vars for different deployment scenarios.

### ADR-057: ReAct Writer → Deterministic 3-Step Pipeline
**Date**: 2026-03-20
**Status**: Accepted (supersedes ADR-052 ReAct Writer)
**Context**: ADR-052 introduced a full ReAct Writer Agent with tools (`search_chunks`, `get_chapter_text`, `list_available_chapters`). In practice: (1) unpredictable number of LLM calls (5-15 per lesson), (2) `GraphRecursionError` on complex lessons, (3) tools like `get_chapter_text` depend on fragile JSON summaries. Meanwhile, `_generate_queries()` and `_retrieve_and_rerank()` already exist in `writer/agent.py` but are **unused** by the ReAct agent.
**Decision**: Replace `create_react_agent` with a deterministic 3-step pipeline: (1) `_generate_queries()` → 3-5 search queries via LLM, (2) `_retrieve_and_rerank()` → multi-query retrieval + cosine ranking → top-10 chunks, (3) `LLM.ainvoke()` → lesson generation from chunks. Delete `writer/tools.py` entirely. Remove `writer_recursion_limit` and `writer_max_chapters_per_doc` from Settings.
**Rationale**: Exactly 2 LLM calls per lesson (query generation + content writing) vs 5-15. Deterministic behavior, no recursion errors. The existing helper functions are already tested and proven.

### ADR-058: Deterministic Query Generation — No LLM Call
**Date**: 2026-03-20
**Status**: Accepted
**Context**: `_generate_queries()` previously used an LLM call to generate search queries from lesson title and objectives. This added latency and unpredictability.
**Decision**: Generate queries deterministically: `[lesson_title] + [each objective] + [title + heading]` combinations. No LLM call.
**Rationale**: Objectives are already specific enough for embedding-based search. Saves one LLM call per lesson.

---

## Production Hotfix Decisions (2026-03-20)

### ADR-059: Per-Lesson Langfuse Handlers for Parallel Processing
**Date**: 2026-03-20
**Status**: Accepted (critical fix)
**Context**: LangGraph Send API runs 9+ `process_lesson` coroutines in parallel. A single shared Langfuse `CallbackHandler` was passed to all via state. The handler uses OpenTelemetry `contextvars` internally — when multiple coroutines call `attach`/`detach` on the same handler simultaneously, a deadlock occurs. vLLM showed 0 active requests while the bot was "stuck" because `llm.ainvoke()` never actually fired — it deadlocked during callback setup. The `opentelemetry.context` errors (`ValueError: Token was created in a different Context`) were the symptom.
**Decision**: Pass `callbacks=None` from `distribute_lessons` to Send nodes. Each `process_lesson` creates its own fresh `CallbackHandler` via `get_langfuse_handler(settings)` and flushes it at lesson completion.
**Rationale**: Each coroutine gets its own OpenTelemetry context — no cross-coroutine contention. Tracing is preserved (separate trace per lesson). Slight overhead of 9 handler instances is negligible vs. total deadlock.

### ADR-060: Architect search_documents Quality Alignment
**Date**: 2026-03-20
**Status**: Accepted
**Context**: Architect's `search_documents` tool returned 20 chunks with no quality filtering and text truncated to 1000 chars. The Writer agent's `_retrieve_and_rerank()` had distance threshold filtering, deduplication, and top-N selection. This asymmetry meant the Architect received lower-quality retrieval results than the Writer.
**Decision**: Align `search_documents` to match Writer quality: (1) `n_results=10` (was 20), (2) distance threshold filter (`< settings.retrieval_similarity_threshold`), (3) full chunk text (removed `text[:1000]` truncation), (4) include `distances` in ChromaDB query.
**Rationale**: Architect makes course structure decisions based on retrieved content. Low-quality retrieval leads to poor course designs. Full text avoids losing context from arbitrary truncation.


