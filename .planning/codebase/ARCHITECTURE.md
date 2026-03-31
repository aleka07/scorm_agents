# Architecture

**Analysis Date:** 2026-03-31

## Pattern Overview

**Overall:** Multi-agent pipeline with LangGraph orchestration and RAG-based content generation

**Key Characteristics:**
- Pipeline-based sequential processing with parallel fan-out for lessons
- ReAct (Reasoning + Acting) agent pattern for Architect Agent
- Deterministic 3-step pipeline for Writer Agent (ADR-057)
- Multi-query RAG with optional reranking for grounded content
- Shared-nothing concurrency with per-lesson Langfuse handlers

## Layers

### CLI / Entry Layer
- Purpose: User interface, command parsing, and pipeline orchestration
- Location: `src/scorm_agents/cli.py`, `src/scorm_agents/__main__.py`
- Contains: Typer commands (`create`, `package`, `health`)
- Depends on: All agent modules, progress reporting, config
- Used by: End users via `scorm-agents` CLI command

### Configuration Layer
- Purpose: Environment-based configuration with Pydantic Settings
- Location: `src/scorm_agents/config.py`
- Contains: `Settings` dataclass with `SCORM_` prefixed env vars
- Depends on: `pydantic-settings`
- Used by: All layers for service endpoints, model names, timeouts

### Ingestion Layer
- Purpose: Document conversion, chunking, embedding, and vector storage
- Location: `src/scorm_agents/ingestion/`
- Contains: Docling conversion, HybridChunker, ChromaDB store, educational summarization
- Depends on: Docling, ChromaDB, embedding client
- Used by: CLI entry, Architect Agent (via tools)

### Agent Layer
- Purpose: AI-driven course structure design and content generation
- Location: `src/scorm_agents/architect/`, `src/scorm_agents/writer/`, `src/scorm_agents/assessment/`
- Contains: ReAct Architect, deterministic Writer, assessment generator
- Depends on: LLM client, retrieval tools, schemas
- Used by: Pipeline orchestrator

### RAG / Retrieval Layer
- Purpose: Multi-query retrieval with reranking and heading context
- Location: `src/scorm_agents/writer/agent.py`, `src/scorm_agents/ingestion/store.py`
- Contains: VectorStore (ChromaDB), query generation, reranker integration
- Depends on: Embedding client, reranker client
- Used by: Writer Agent, Architect tools

### SCORM Packaging Layer
- Purpose: HTML rendering and SCORM 1.2 ZIP assembly
- Location: `src/scorm_agents/scorm/`
- Contains: Jinja2 renderer, manifest generator, packager
- Depends on: Architect schema, Writer schema, Assessment schema
- Used by: CLI `create` and `package` commands

### Client Layer
- Purpose: API wrappers for external services (LLM, Embedding, Reranker)
- Location: `src/scorm_agents/clients/`
- Contains: `create_llm()`, `create_embeddings()`, `RerankerClient`
- Depends on: LangChain OpenAI, httpx
- Used by: All agent modules

### Bot Layer (Telegram)
- Purpose: Alternative UI via Telegram bot with job queue
- Location: `src/scorm_agents/bot/`
- Contains: aiogram handlers, FSM states, database, queue workers
- Depends on: aiogram, aiosqlite
- Used by: End users via Telegram interface

### Progress / Observability Layer
- Purpose: Structured progress reporting and tracing
- Location: `src/scorm_agents/progress.py`, `src/scorm_agents/tracing.py`
- Contains: StageTracker, ConsoleReporter, Langfuse integration
- Depends on: Langfuse (optional)
- Used by: All pipeline stages

## Data Flow

### Main Pipeline Flow:

1. **CLI Entry** (`cli.py:create`)
   - Parse arguments → configure logging → load settings

2. **Stage 1: Document Ingestion**
   - Discover documents in `--docs` folder
   - Convert via Docling (local CPU or remote GPU)
   - Chunk with HybridChunker (token-aware merging)
   - Embed via Qwen3-Embedding-8B
   - Store in ChromaDB with cosine similarity
   - Generate educational profiles via Map-Reduce summarization

3. **Stage 2: Architect Agent**
   - Run ReAct agent with document tools
   - Agent calls: `list_documents()`, `get_document_summary()`, `search_documents()`, `get_chapter_text()`
   - Interactive approval loop (approve/regenerate/edit)
   - Output: `CourseStructure` (JSON/YAML)

4. **Stage 3: Content Generation (Parallel)**
   - `distribute_lessons()` — fan-out: create Send for each lesson
   - `process_lesson()` — parallel execution per lesson:
     - Generate search queries from objectives (deterministic)
     - Multi-query retrieval + optional reranking (ADR-036)
     - LLM call for content generation
     - Assessment generation from content
   - `assemble()` — fan-in: aggregate into CourseContent + CourseAssessment

5. **Stage 4: SCORM Packaging**
   - Generate `imsmanifest.xml`
   - Render lesson HTML via Jinja2 templates
   - Copy static assets (SCORM API JS, CSS)
   - Create ZIP archive

### RAG Retrieval Flow:

1. Generate queries from lesson title + objectives + relevant headings (ADR-058)
2. Embed all queries with Instruct-prefix (ADR-054)
3. Query ChromaDB with per-query embeddings
4. Deduplicate chunks across queries
5. **Reranker path** (if enabled): Call Qwen3-Reranker-8B for final ranking
6. **Cosine path** (if disabled): Sort by similarity, filter by threshold (ADR-P2)
7. Format with heading context for generation prompt (ADR-041)

### Bot Flow:

1. User sends document → `upload.py` handler
2. Job enqueued in SQLite-backed queue
3. Worker processes job through same pipeline stages
4. Results sent back via Telegram messages

## Key Abstractions

### `CourseStructure`
- Purpose: Immutable course blueprint from Architect Agent
- Location: `src/scorm_agents/architect/schema.py`
- Pattern: Nested dataclasses (Course → Modules → Lessons → Objectives)
- Serialization: JSON round-trip with `to_json()` / `from_json()` / `from_yaml()`

### `PipelineState` / `LessonState`
- Purpose: LangGraph state management for parallel processing
- Location: `src/scorm_agents/pipeline.py`
- Pattern: TypedDict with Annotated reducers for fan-in
- Key field: `lesson_results: Annotated[list[dict], operator.add]`

### `VectorStore`
- Purpose: Abstracted ChromaDB operations
- Location: `src/scorm_agents/ingestion/store.py`
- Pattern: Repository pattern with metadata filtering
- Key methods: `add_chunks()`, `query()`, `has_document()`

### `DocumentChunk`
- Purpose: Atomic unit of document storage with contextual metadata
- Location: `src/scorm_agents/ingestion/chunker.py`
- Pattern: Dataclass with heading hierarchy
- Fields: `text`, `doc_id`, `chunk_index`, `headings[]`

### `HtmlRenderer`
- Purpose: Callable type alias for lesson HTML generation
- Location: `src/scorm_agents/scorm/packager.py`
- Pattern: Factory function returning configured callable
- Implementation: `create_renderer()` in `src/scorm_agents/scorm/renderer.py`

## Entry Points

### CLI Entry
- Location: `src/scorm_agents/__main__.py`
- Triggers: `python -m scorm_agents`
- Delegates to: `cli.py:app`

### Bot Entry
- Location: `src/scorm_agents/bot/main.py`
- Triggers: `python -m scorm_agents.bot.main`
- Initializes: aiogram Dispatcher, SQLite DB, JobQueue

### Package Entry
- Location: `src/scorm_agents/scorm/packager.py:package_course()`
- Triggers: `scorm-agents package` CLI command
- Inputs: Saved JSON files (content, assessment, structure)

## Error Handling

**Strategy:** Hierarchical exception types with retry decorators

**Patterns:**
- Base: `ScormAgentsError` — root of all custom exceptions
- Domain-specific: `IngestionError`, `LLMError`, `PackagingError`, `ConfigError`
- Retry: `@retry_async` decorator for transient HTTP errors (ADR-compliant)
- Location: `src/scorm_agents/errors.py`

## Cross-Cutting Concerns

**Logging:**
- Standard library `logging` with configurable levels
- Noisy third-party loggers suppressed to ERROR (docling, httpx, etc.)

**Validation:**
- Pydantic for config validation via `BaseSettings`
- Custom validation in `_validate_assessment()` for assessment structure
- JSON schema validation for LLM structured outputs

**Authentication:**
- API keys via environment variables (`SCORM_LLM_API_KEY`, etc.)
- Telegram bot token via `SCORM_TELEGRAM_BOT_TOKEN`
- Langfuse keys optional for observability

**Tracing:**
- Langfuse integration via `CallbackHandler`
- Per-lesson handlers to avoid OpenTelemetry context deadlock in parallel execution
- Location: `src/scorm_agents/tracing.py`

---

*Architecture analysis: 2026-03-31*
