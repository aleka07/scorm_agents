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
- Multi-language support (Russian, Kazakh) with terminology localization
- Small document handling with complete preservation mode (D-05)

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
- Key settings: LLM endpoints, chunking params, preservation mode thresholds

### Ingestion Layer
- Purpose: Document conversion, chunking, embedding, and vector storage
- Location: `src/scorm_agents/ingestion/`
- Contains: Docling conversion, HybridChunker, ChromaDB store, educational summarization
- Depends on: Docling, ChromaDB, embedding client
- Used by: CLI entry, Architect Agent (via tools)
- Features: Smart skip for already-ingested docs, LLM heading classification, small document detection

### Agent Layer
- Purpose: AI-driven course structure design and content generation
- Location: `src/scorm_agents/architect/`, `src/scorm_agents/writer/`, `src/scorm_agents/assessment/`
- Contains: ReAct Architect, deterministic Writer, assessment generator
- Depends on: LLM client, retrieval tools, schemas, translations
- Used by: Pipeline orchestrator
- Architect features: Interactive approval loop, user goals, course constraints, guidance integration

### RAG / Retrieval Layer
- Purpose: Multi-query retrieval with reranking and heading context
- Location: `src/scorm_agents/writer/agent.py`, `src/scorm_agents/ingestion/store.py`
- Contains: VectorStore (ChromaDB), query generation, reranker integration
- Depends on: Embedding client, reranker client
- Used by: Writer Agent, Architect tools
- Dual path: Reranker path (ADR-038) vs cosine-ranked path (ADR-036)

### SCORM Packaging Layer
- Purpose: HTML rendering and SCORM 1.2 ZIP assembly
- Location: `src/scorm_agents/scorm/`
- Contains: Jinja2 renderer, manifest generator, packager
- Depends on: Architect schema, Writer schema, Assessment schema
- Used by: CLI `create` and `package` commands
- Output: Chamilo LMS-compatible SCORM 1.2 packages

### Client Layer
- Purpose: API wrappers for external services (LLM, Embedding, Reranker)
- Location: `src/scorm_agents/clients/`
- Contains: `create_llm()`, `create_embeddings()`, `RerankerClient`
- Depends on: LangChain OpenAI, httpx
- Used by: All agent modules
- Endpoints: vLLM-based LLM, embedding, reranker services

### Bot Layer (Telegram)
- Purpose: Alternative UI via Telegram bot with job queue
- Location: `src/scorm_agents/bot/`
- Contains: aiogram handlers, FSM states, database, queue workers
- Depends on: aiogram, aiosqlite
- Used by: End users via Telegram interface
- Features: FSM workflow, user registration, document upload, syllabus configuration, structure guidance

### Translation Layer
- Purpose: Multi-language support for UI and generated content
- Location: `src/scorm_agents/translations/`
- Contains: YAML translation files, `get_text()` function
- Depends on: pyyaml
- Used by: Bot handlers, Assessment agent, prompts
- Supported: Russian (`ru`), Kazakh (`kk`)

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

2. **Stage 1: Document Ingestion** (`ingestion/pipeline.py`)
   - Discover documents in `--docs` folder
   - Check already-ingested docs (smart skip)
   - Convert via Docling (local CPU or remote GPU via DoclingServeClient)
   - Detect small documents (pages < threshold OR words < threshold)
   - Select chunking strategy: standard (512 tokens) vs complete preservation (1000 tokens)
   - Chunk with HybridChunker (token-aware merging)
   - Classify headings via LLM to filter non-educational sections
   - Embed via Qwen3-Embedding-8B
   - Store in ChromaDB with cosine similarity + chunk metadata
   - Generate educational profiles via Map-Reduce summarization

3. **Stage 2: Architect Agent** (`architect/agent.py`)
   - Run ReAct agent with document tools
   - Agent calls: `list_documents()`, `get_document_summary()`, `search_documents()`, `get_chapter_text()`, `get_document_toc()`
   - Incorporates user goals, course constraints (hours/sections), guidance
   - Interactive approval loop (approve/regenerate/edit)
   - Output: `CourseStructure` (JSON/YAML)

4. **Stage 3: Content Generation (Parallel)** (`pipeline.py`)
   - `distribute_lessons()` — fan-out: create Send for each lesson
   - `process_lesson()` — parallel execution per lesson:
     - Generate search queries from objectives + relevant headings (deterministic)
     - Multi-query retrieval + optional reranking (ADR-036/038)
     - LLM call for content generation
     - Assessment generation from content (with terminology localization)
     - Per-lesson Langfuse handler (avoids OTel deadlock)
   - `assemble()` — fan-in: aggregate into CourseContent + CourseAssessment

5. **Stage 4: SCORM Packaging** (`scorm/packager.py`)
   - Generate `imsmanifest.xml`
   - Render lesson HTML via Jinja2 templates with localized strings
   - Copy static assets (SCORM API JS, CSS)
   - Create ZIP archive

### RAG Retrieval Flow (`writer/agent.py`):

1. Generate queries from lesson title + objectives + relevant headings (ADR-058)
2. Embed all queries with Instruct-prefix (ADR-054)
3. Query ChromaDB with per-query embeddings
4. Deduplicate chunks across queries
5. **Reranker path** (if enabled): Call Qwen3-Reranker-8B for final ranking
6. **Cosine path** (if disabled): Sort by similarity, filter by threshold (ADR-P2)
7. Format with heading context for generation prompt (ADR-041)

### Bot Flow:

1. User sends `/start` → Registration flow
2. User uploads document → `upload.py` handler saves to pending uploads
3. User configures syllabus (sections, duration) → `syllabus.py`
4. Optional: User provides structure guidance → `structure.py`
5. Job enqueued in SQLite-backed queue
6. Worker processes job through same 4-stage pipeline
7. Results sent back via Telegram messages with localized strings

## Key Abstractions

### `CourseStructure`
- Purpose: Immutable course blueprint from Architect Agent
- Location: `src/scorm_agents/architect/schema.py`
- Pattern: Nested dataclasses (Course → Modules → Lessons → Objectives)
- Fields: `title`, `description`, `modules[]`, lessons have `source_doc_ids`, `relevant_headings`
- Serialization: JSON round-trip with `to_json()` / `from_json()` / `from_yaml()`

### `PipelineState` / `LessonState`
- Purpose: LangGraph state management for parallel processing
- Location: `src/scorm_agents/pipeline.py`
- Pattern: TypedDict with Annotated reducers for fan-in
- Key fields:
  - `lesson_results: Annotated[list[dict], operator.add]` — fan-in reducer
  - `language: str` — language code ('ru' or 'kk') for localization
  - `doc_ids: list[str] | None` — per-lesson document scope

### `VectorStore`
- Purpose: Abstracted ChromaDB operations
- Location: `src/scorm_agents/ingestion/store.py`
- Pattern: Repository pattern with metadata filtering
- Key methods: `add_chunks()`, `query()`, `has_document()`, `count()`
- Features: Metadata filtering by doc_id, heading context storage

### `DocumentChunk`
- Purpose: Atomic unit of document storage with contextual metadata
- Location: `src/scorm_agents/ingestion/chunker.py`
- Pattern: Dataclass with heading hierarchy
- Fields: `text`, `doc_id`, `chunk_index`, `headings[]`, `doc_name`

### `HtmlRenderer`
- Purpose: Callable type alias for lesson HTML generation
- Location: `src/scorm_agents/scorm/packager.py`
- Pattern: Factory function returning configured callable
- Implementation: `create_renderer()` in `src/scorm_agents/scorm/renderer.py`
- Template: `lesson.html.j2` with localized UI strings

### `IngestionResult`
- Purpose: Result of document ingestion with small doc detection
- Location: `src/scorm_agents/ingestion/pipeline.py`
- Fields: `total_documents`, `total_chunks`, `summaries[]`, `small_doc_detection{}

## Entry Points

### CLI Entry
- Location: `src/scorm_agents/__main__.py`
- Triggers: `python -m scorm_agents`
- Delegates to: `cli.py:app`
- Commands: `create` (full pipeline), `package` (from saved JSON), `health` (service check)

### Bot Entry
- Location: `src/scorm_agents/bot/main.py`
- Triggers: `python -m scorm_agents.bot.main`
- Initializes: aiogram Dispatcher, SQLite DB, JobQueue, command registration
- Router order: global_commands → registration → upload → structure → language → syllabus → admin → commands → conversation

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
- Graceful degradation: Filter invalid chunks, return empty content on retrieval failure
- Location: `src/scorm_agents/errors.py`

**Retry Configuration:**
- Default: 3 retries with exponential backoff (1s, 2s, 4s)
- Transient errors: `httpx.ConnectError`, `httpx.TimeoutException`, `ConnectionError`

## Cross-Cutting Concerns

**Logging:**
- Standard library `logging` with configurable levels
- Noisy third-party loggers suppressed to ERROR (docling, httpx, rapidocr, etc.)
- Per-lesson logger tags: `[M{m}L{l}]` for parallel traceability

**Validation:**
- Pydantic for config validation via `BaseSettings`
- Custom validation in `_validate_assessment()` for assessment structure
- JSON schema validation for LLM structured outputs via `guided_json`
- Heading classification via LLM to skip non-educational sections

**Authentication:**
- API keys via environment variables (`SCORM_LLM_API_KEY`, etc.)
- Telegram bot token via `SCORM_TELEGRAM_BOT_TOKEN`
- Langfuse keys optional for observability

**Tracing:**
- Langfuse integration via `CallbackHandler`
- Per-lesson handlers to avoid OpenTelemetry context deadlock in parallel execution
- Flushing after each lesson to ensure trace delivery
- Location: `src/scorm_agents/tracing.py`

**Localization:**
- Dot-notation key access: `get_text("bot.upload_prompt", lang="ru")`
- YAML translation files per language
- Fallback chain: requested → default (ru) → key name
- Used in: Bot UI, assessment prompts, SCORM templates

---

*Architecture analysis: 2026-03-31*
