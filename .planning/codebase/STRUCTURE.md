# Codebase Structure

**Analysis Date:** 2026-03-31

## Directory Layout

```
/home/gx10-5/projects/scorm_agents/
├── src/scorm_agents/              # Main source code
│   ├── __init__.py
│   ├── __main__.py               # CLI entry point
│   ├── cli.py                    # Typer CLI commands
│   ├── config.py                 # Pydantic Settings
│   ├── errors.py                 # Exception hierarchy + retry decorator
│   ├── pipeline.py               # LangGraph parallel pipeline
│   ├── progress.py               # Progress tracking & reporting
│   ├── tracing.py                # Langfuse observability
│   ├── py.typed                  # PEP 561 type marker
│   ├── architect/                # Course structure design agent
│   │   ├── __init__.py
│   │   ├── agent.py              # ReAct agent with interactive approval
│   │   ├── schema.py             # CourseStructure dataclasses
│   │   └── tools.py              # Document retrieval tools
│   ├── assessment/               # Question generation
│   │   ├── __init__.py
│   │   ├── agent.py              # MCQ/TF/Matching generators
│   │   └── schema.py             # Assessment dataclasses + JSON schema
│   ├── bot/                      # Telegram bot interface
│   │   ├── __init__.py
│   │   ├── main.py               # Bot entry point with router setup
│   │   ├── agent.py              # Bot-specific agent wrapper
│   │   ├── config.py             # Bot settings (token, db path)
│   │   ├── db.py                 # SQLite database operations
│   │   ├── job_tracker.py        # Job status tracking callbacks
│   │   ├── keyboards.py          # Telegram UI keyboards
│   │   ├── models.py             # Database models (Job, User)
│   │   ├── modification.py       # LLM-powered structure modification
│   │   ├── migrations.py         # Database schema migrations
│   │   ├── pipeline_runner.py    # Bot pipeline orchestration
│   │   ├── queue.py              # Async job queue with workers
│   │   ├── states.py             # FSM state definitions
│   │   ├── utils.py              # Bot utilities
│   │   └── handlers/             # aiogram handlers
│   │       ├── __init__.py
│   │       ├── admin.py          # Admin panel commands
│   │       ├── commands.py       # Main menu commands
│   │       ├── conversation.py   # Free-text conversation
│   │       ├── global_commands.py # Universal commands (/start, /menu)
│   │       ├── language.py       # Language selection
│   │       ├── registration.py   # User registration flow
│   │       ├── structure.py      # Structure guidance workflow
│   │       ├── syllabus.py       # Syllabus configuration
│   │       └── upload.py         # Document upload handling
│   ├── clients/                  # External API wrappers
│   │   ├── __init__.py
│   │   ├── embeddings.py         # Qwen3-Embedding client
│   │   ├── llm.py                # LLM client (LangChain OpenAI-compatible)
│   │   └── reranker.py           # Qwen3-Reranker client
│   ├── evaluation/               # Retrieval quality evaluation
│   │   ├── __init__.py
│   │   ├── baseline.py           # Baseline retrieval tests
│   │   ├── golden.py             # Golden set definitions
│   │   ├── harness.py            # Evaluation test runner
│   │   ├── metrics.py            # NDCG, precision calculations
│   │   └── tests/                # Evaluation test suite
│   ├── ingestion/                # Document processing pipeline
│   │   ├── __init__.py
│   │   ├── chapter_extractor.py  # TOC and chapter extraction from Docling
│   │   ├── chunker.py            # HybridChunker wrapper + DocumentChunk
│   │   ├── converter.py          # Docling document conversion
│   │   ├── docling_client.py     # Remote Docling Serve HTTP client
│   │   ├── embedder.py           # Embedding utilities (async batching)
│   │   ├── pipeline.py          # Ingestion orchestration (smart skip, small doc detection)
│   │   ├── store.py              # ChromaDB vector store abstraction
│   │   └── summarizer.py         # Educational profile generation (Map-Reduce)
│   ├── scorm/                    # SCORM 1.2 packaging
│   │   ├── __init__.py
│   │   ├── manifest.py           # imsmanifest.xml generator
│   │   ├── packager.py           # ZIP assembly with lesson navigation
│   │   ├── renderer.py           # Jinja2 HTML renderer factory
│   │   ├── static/               # Static assets
│   │   │   ├── scorm_api.js      # SCORM 1.2 RTE JavaScript wrapper
│   │   │   └── style.css         # Course styles
│   │   └── templates/            # Jinja2 templates
│   │       └── lesson.html.j2    # Lesson page template with localized strings
│   ├── translations/             # Multi-language support
│   │   ├── __init__.py           # get_text() with dot-notation keys
│   │   ├── ru.yaml               # Russian translations
│   │   └── kk.yaml               # Kazakh translations
│   └── writer/                   # Content generation
│       ├── __init__.py
│       ├── agent.py              # Deterministic 3-step RAG writer (ADR-057)
│       └── schema.py             # CourseContent dataclasses
├── tests/                        # Test suite
│   ├── conftest.py               # pytest fixtures
│   ├── fixtures/                 # Test data and helpers
│   │   ├── __init__.py
│   │   └── data/                 # Sample documents for testing
│   ├── bot/                      # Bot-specific tests
│   │   └── test_structure.py
│   ├── test_bot_agent.py
│   ├── test_bot_db.py
│   ├── test_bot_handlers.py
│   ├── test_bot_queue.py
│   ├── test_concurrency.py
│   ├── test_e2e_pipeline.py
│   ├── test_edge_cases.py
│   ├── test_goals.py
│   ├── test_integration_registration.py
│   ├── test_integration_upload.py
│   ├── test_language_selection.py
│   ├── test_migrations.py
│   ├── test_phase*.py            # Phase-specific feature tests
│   ├── test_progress.py
│   ├── test_scorm_packaging.py
│   ├── test_small_document_handling.py
│   ├── test_terminology.py
│   ├── test_tracing.py
│   └── test_translations.py
├── data/                         # Runtime data (gitignored)
│   ├── chroma/                   # ChromaDB persistent vector storage
│   ├── chunks/                   # Saved chunk JSON files per document
│   ├── output/                   # Bot-generated SCORM packages (user-scoped)
│   └── summaries/                # Document educational profiles (JSON)
├── input/                        # Input documents (gitignored)
├── output/                       # CLI-generated SCORM packages (gitignored)
├── .planning/                    # GSD planning artifacts
│   ├── codebase/                 # Architecture docs
│   ├── phases/                   # Phase plans and summaries
│   └── quick/                    # Quick task summaries
├── scripts/                      # Utility scripts
│   └── inspect_chunks.py       # Chunk inspection tool
├── deploy/                       # Deployment configurations
├── pyproject.toml                # Project metadata (uv-based)
├── uv.lock                       # Dependency lockfile
├── .env                          # Environment variables (not committed)
├── .env.example                  # Environment template with docs
├── .python-version               # Python version specifier (3.12)
├── README.md                     # Project documentation
└── Dockerfile                    # Container build definition
```

## Directory Purposes

### `src/scorm_agents/`
**Purpose:** Core application code organized by domain
**Contains:** All business logic, agents, CLI, bot, and shared utilities
**Key files:**
- `cli.py` — Main CLI interface with Typer (create, package, health commands)
- `pipeline.py` — LangGraph parallel orchestration with fan-out/fan-in
- `config.py` — Centralized settings with env var binding (SCORM_* prefix)
- `errors.py` — Exception hierarchy and `@retry_async` decorator
- `progress.py` — StageTracker with structured progress events
- `tracing.py` — Langfuse integration with per-lesson handlers

### `src/scorm_agents/architect/`
**Purpose:** Interactive course structure design via ReAct agent
**Contains:** Agent implementation, schemas, document tools
**Key files:**
- `agent.py` — `run_architect()` with ReAct pattern, interactive approval loop
- `schema.py` — `CourseStructure`, `Module`, `Lesson`, `LearningObjective` dataclasses
- `tools.py` — `list_documents()`, `search_documents()`, `get_chapter_text()`, `get_document_toc()`

### `src/scorm_agents/writer/`
**Purpose:** RAG-based lesson content generation
**Contains:** Deterministic 3-step pipeline (ADR-057)
**Key files:**
- `agent.py` — `write_lesson()` with multi-query retrieval + reranking
- `schema.py` — `CourseContent`, `ModuleContent`, `LessonContent` dataclasses

### `src/scorm_agents/assessment/`
**Purpose:** Grounded assessment question generation
**Contains:** MCQ, True/False, Matching generators with validation
**Key files:**
- `agent.py` — `generate_lesson_assessment()` with guided_json schema
- `schema.py` — `LessonAssessment`, `MCQQuestion`, `MatchingQuestion`, `TrueFalseQuestion`

### `src/scorm_agents/ingestion/`
**Purpose:** Document conversion, chunking, embedding, storage
**Contains:** Docling integration, ChromaDB wrapper, educational summarization
**Key files:**
- `pipeline.py` — `ingest_documents()` orchestrator with smart skip, small doc detection
- `store.py` — `VectorStore` ChromaDB abstraction with metadata filtering
- `chunker.py` — `chunk_document()` with HybridChunker, `DocumentChunk` dataclass
- `converter.py` — Docling document conversion (local)
- `docling_client.py` — Remote Docling Serve HTTP client (GPU-accelerated)
- `chapter_extractor.py` — TOC extraction and chapter splitting
- `summarizer.py` — Map-Reduce educational profile generation

### `src/scorm_agents/scorm/`
**Purpose:** SCORM 1.2 package generation
**Contains:** HTML rendering, manifest generation, ZIP packaging
**Key files:**
- `packager.py` — `package_course()` ZIP assembly with lesson navigation
- `renderer.py` — `create_renderer()` Jinja2 HTML factory
- `manifest.py` — `generate_manifest()` imsmanifest.xml builder
- `static/scorm_api.js` — SCORM 1.2 RTE wrapper (SCORM.API)
- `static/style.css` — Course styles
- `templates/lesson.html.j2` — Lesson page template with localized UI strings

### `src/scorm_agents/bot/`
**Purpose:** Telegram bot alternative interface with FSM workflow
**Contains:** aiogram handlers, FSM states, SQLite database, async job queue
**Key files:**
- `main.py` — Bot entry point with router registration order
- `handlers/` — Message and command handlers (see below)
- `queue.py` — `JobQueue` with SQLite-backed persistence
- `db.py` — Database initialization and CRUD operations
- `states.py` — FSM state class definitions (RegistrationStates, UploadStates, etc.)
- `modification.py` — LLM-powered structure modification agent
- `migrations.py` — Database schema version management

### `src/scorm_agents/bot/handlers/`
**Purpose:** aiogram handlers for Telegram interactions
**Router order (in main.py):** global_commands → registration → upload → structure → language → syllabus → admin → commands → conversation
**Key files:**
- `global_commands.py` — Universal commands (/start, /menu, /help) that break any FSM state
- `registration.py` — User registration with language/country selection
- `upload.py` — Document upload handling and pending upload management
- `structure.py` — Structure guidance workflow with approval/modification (1215 lines)
- `language.py` — Language selection for generated content (ru/kk)
- `syllabus.py` — Syllabus configuration (sections, duration, learning goals)
- `admin.py` — Admin panel with job monitoring
- `commands.py` — Main menu command handlers
- `conversation.py` — Free-text conversation handler (catches all unhandled messages)

### `src/scorm_agents/translations/`
**Purpose:** Multi-language support for bot UI and generated content
**Contains:** YAML translation files, translation loader with caching
**Key files:**
- `__init__.py` — `get_text(key, lang, **kwargs)` with dot-notation access
- `ru.yaml` — Russian translations (bot UI, terminology, assessment)
- `kk.yaml` — Kazakh translations
**Supported languages:** Russian (`ru`), Kazakh (`kk`)
**Fallback chain:** requested language → default (ru) → key name

### `src/scorm_agents/clients/`
**Purpose:** External service API wrappers
**Contains:** LLM, embedding, reranker clients
**Key files:**
- `llm.py` — `create_llm()` LangChain ChatOpenAI factory with guided_json support
- `embeddings.py` — `create_embeddings()`, `embed_queries()` with Instruct-prefix
- `reranker.py` — `RerankerClient` async context manager for Qwen3-Reranker

### `src/scorm_agents/evaluation/`
**Purpose:** Retrieval quality evaluation and metrics
**Contains:** Baseline tests, golden set evaluation, harness
**Key files:**
- `metrics.py` — NDCG, precision@k calculations
- `harness.py` — Evaluation test runner
- `golden.py` — Golden set question definitions

### `tests/`
**Purpose:** Test suite with pytest
**Contains:** Unit, integration, and phase-specific tests
**Key files:**
- `conftest.py` — pytest fixtures (async db, mock settings)
- `test_e2e_pipeline.py` — End-to-end pipeline tests (requires live infra)
- `test_phase*.py` — Feature-specific tests organized by development phase
- `test_small_document_handling.py` — Small doc detection and preservation tests
- `test_terminology.py` — Anglicism removal and terminology tests
- `test_translations.py` — Translation module tests

### `data/`
**Purpose:** Runtime data storage (gitignored)
**Contains:** ChromaDB, chunks, summaries, bot output
**Generated:** Yes (created at runtime)
**Committed:** No (in .gitignore)
**Subdirectories:**
- `chroma/` — ChromaDB persistent vector storage
- `chunks/` — JSON exports of document chunks for inspection
- `summaries/` — Educational profile JSON files per document
- `output/` — Bot-generated SCORM packages (user-scoped subdirectories)

## Key File Locations

**Entry Points:**
- `src/scorm_agents/__main__.py` — CLI entry (`python -m scorm_agents`)
- `src/scorm_agents/cli.py` — CLI command definitions (create, package, health)
- `src/scorm_agents/bot/main.py` — Bot entry (`python -m scorm_agents.bot.main`)

**Configuration:**
- `pyproject.toml` — Project metadata, dependencies, scripts, pytest config
- `src/scorm_agents/config.py` — Runtime settings with env var binding

**Core Logic:**
- `src/scorm_agents/pipeline.py` — Parallel lesson processing graph with Send API
- `src/scorm_agents/architect/agent.py` — Interactive course design with ReAct
- `src/scorm_agents/writer/agent.py` — RAG content generation with multi-query retrieval
- `src/scorm_agents/scorm/packager.py` — ZIP packaging with navigation

**Schemas:**
- `src/scorm_agents/architect/schema.py` — Course structure models
- `src/scorm_agents/writer/schema.py` — Content models
- `src/scorm_agents/assessment/schema.py` — Assessment models with JSON schema

**Utilities:**
- `src/scorm_agents/errors.py` — Exception hierarchy and `@retry_async` decorator
- `src/scorm_agents/progress.py` — Stage tracking and console reporting
- `src/scorm_agents/tracing.py` — Langfuse observability

## Naming Conventions

**Files:**
- Module files use lowercase with underscores: `agent.py`, `schema.py`
- Test files prefixed with `test_`: `test_architect.py`
- Handler files describe purpose: `commands.py`, `upload.py`
- Migration files with timestamp: `migrations.py` (internal versioning)

**Directories:**
- Domain-based grouping: `architect/`, `writer/`, `ingestion/`
- Plural for handlers: `handlers/`, `clients/`

**Classes:**
- PascalCase for dataclasses: `CourseStructure`, `VectorStore`, `JobQueue`
- Suffix patterns: `*Agent` for agents, `*State` for FSM states, `*Router` for aiogram routers

**Functions:**
- snake_case throughout: `run_architect()`, `write_lesson()`
- Factory functions prefixed with `create_`: `create_llm()`, `create_renderer()`
- Async functions prefixed with verb: `ingest_documents()`, `generate_lesson_assessment()`
- Private helpers prefixed with underscore: `_sanitize_json()`, `_validate_assessment()`

**Variables:**
- snake_case for local variables: `user_id`, `course_hours`, `zip_path`
- Type aliases use PascalCase: `ProgressCallback`, `HtmlRenderer`
- Constants use UPPER_SNAKE_CASE in module scope: `MAX_CHUNK_CHARS`, `DEFAULT_LANGUAGE`

## Where to Add New Code

**New Agent Type:**
- Create directory: `src/scorm_agents/{agent_name}/`
- Add `__init__.py`, `agent.py`, `schema.py`
- Follow pattern from `architect/` or `writer/`

**New CLI Command:**
- Add to `src/scorm_agents/cli.py` as `@app.command()` decorated function
- Use existing commands as template for progress tracking

**New Bot Handler:**
- Add to `src/scorm_agents/bot/handlers/`
- Register in `src/scorm_agents/bot/main.py` in correct router order
- Define states in `src/scorm_agents/bot/states.py` if using FSM
- Add keyboard to `keyboards.py` if needed

**New Document Processing Step:**
- Add to `src/scorm_agents/ingestion/pipeline.py`
- Or create new module in `src/scorm_agents/ingestion/`
- Export from `src/scorm_agents/ingestion/__init__.py`

**New API Client:**
- Add to `src/scorm_agents/clients/`
- Export from `src/scorm_agents/clients/__init__.py`
- Follow pattern of `reranker.py` with async context manager

**New SCORM Template:**
- Add to `src/scorm_agents/scorm/templates/`
- Reference from `src/scorm_agents/scorm/renderer.py`
- Add static assets to `src/scorm_agents/scorm/static/` if needed

**New Configuration Option:**
- Add field to `Settings` class in `src/scorm_agents/config.py`
- Use `SCORM_` prefix for env var auto-binding
- Add default value and type annotation

**New Translation String:**
- Add to `src/scorm_agents/translations/ru.yaml` and `kk.yaml`
- Use dot-notation keys: `bot.new_feature.button_text`
- Access via `get_text("bot.new_feature.button_text", lang=user_lang)`

## Special Directories

### `__pycache__/`
**Purpose:** Python bytecode cache
**Generated:** Yes
**Committed:** No (in .gitignore)

### `data/chroma/`
**Purpose:** ChromaDB persistent vector storage
**Generated:** Yes (at runtime)
**Committed:** No (in .gitignore)

### `data/chunks/`
**Purpose:** JSON exports of document chunks for inspection
**Generated:** Yes (during ingestion)
**Committed:** No (in .gitignore)

### `data/summaries/`
**Purpose:** Educational profile JSON files per document
**Generated:** Yes (during ingestion)
**Committed:** No (in .gitignore)

### `data/output/`
**Purpose:** Bot-generated SCORM packages (user-scoped)
**Structure:** `{user_id}/{job_id}/course.zip`
**Generated:** Yes (by bot pipeline)
**Committed:** No (in .gitignore)

### `output/`
**Purpose:** CLI-generated SCORM packages
**Generated:** Yes (by CLI pipeline)
**Committed:** No (in .gitignore)

### `.planning/`
**Purpose:** GSD planning artifacts and documentation
**Structure:**
- `codebase/` — Architecture and codebase documentation
- `phases/` — Phase plans, summaries, verification
- `quick/` — Quick task documentation
- `PROJECT.md` — Project overview and constraints

### `.opencode/`
**Purpose:** GSD tooling configuration and workflows
**Generated:** Yes (by GSD system)
**Committed:** Yes (part of project tooling)

---

*Structure analysis: 2026-03-31*
