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
│   ├── errors.py                 # Exception hierarchy
│   ├── pipeline.py               # LangGraph parallel pipeline
│   ├── progress.py               # Progress tracking & reporting
│   ├── tracing.py                # Langfuse integration
│   ├── py.typed                  # PEP 561 type marker
│   ├── architect/                # Course structure design agent
│   │   ├── __init__.py
│   │   ├── agent.py              # ReAct agent implementation
│   │   ├── schema.py             # CourseStructure dataclasses
│   │   └── tools.py              # Document retrieval tools
│   ├── assessment/               # Question generation
│   │   ├── __init__.py
│   │   ├── agent.py              # MCQ/TF/Matching generator
│   │   └── schema.py             # Assessment dataclasses
│   ├── bot/                      # Telegram bot interface
│   │   ├── __init__.py
│   │   ├── main.py               # Bot entry point
│   │   ├── agent.py              # Bot-specific agent wrapper
│   │   ├── config.py             # Bot settings
│   │   ├── db.py                 # SQLite database
│   │   ├── job_tracker.py        # Job status tracking
│   │   ├── keyboards.py          # Telegram UI keyboards
│   │   ├── models.py             # Database models
│   │   ├── pipeline_runner.py    # Bot pipeline orchestration
│   │   ├── queue.py              # Async job queue
│   │   ├── states.py             # FSM state definitions
│   │   ├── utils.py              # Bot utilities
│   │   └── handlers/             # aiogram handlers
│   │       ├── __init__.py
│   │       ├── admin.py
│   │       ├── commands.py
│   │       ├── conversation.py
│   │       ├── global_commands.py
│   │       ├── registration.py
│   │       ├── syllabus.py
│   │       └── upload.py
│   ├── clients/                  # External API wrappers
│   │   ├── __init__.py
│   │   ├── embeddings.py         # Embedding client
│   │   ├── llm.py                # LLM client (LangChain)
│   │   └── reranker.py           # Reranker client
│   ├── evaluation/               # Retrieval evaluation
│   │   ├── __init__.py
│   │   ├── baseline.py
│   │   ├── golden.py
│   │   ├── harness.py
│   │   ├── metrics.py
│   │   └── tests/
│   ├── ingestion/                # Document processing
│   │   ├── __init__.py
│   │   ├── chapter_extractor.py  # TOC and chapter extraction
│   │   ├── chunker.py            # HybridChunker wrapper
│   │   ├── converter.py          # Docling conversion
│   │   ├── docling_client.py     # Remote Docling Serve client
│   │   ├── embedder.py           # Embedding utilities
│   │   ├── pipeline.py           # Ingestion orchestration
│   │   ├── store.py              # ChromaDB vector store
│   │   └── summarizer.py         # Educational summarization
│   ├── scorm/                    # SCORM packaging
│   │   ├── __init__.py
│   │   ├── manifest.py           # imsmanifest.xml generator
│   │   ├── packager.py           # ZIP assembly
│   │   ├── renderer.py           # Jinja2 HTML renderer
│   │   ├── static/               # Static assets
│   │   │   ├── scorm_api.js      # SCORM 1.2 RTE wrapper
│   │   │   └── style.css         # Course styles
│   │   └── templates/            # Jinja2 templates
│   │       └── lesson.html.j2    # Lesson page template
│   └── writer/                   # Content generation
│       ├── __init__.py
│       ├── agent.py              # Deterministic RAG writer
│       └── schema.py             # CourseContent dataclasses
├── tests/                        # Test suite
│   ├── conftest.py
│   ├── fixtures/
│   ├── test_architect.py
│   ├── test_assessment.py
│   ├── test_chunker.py
│   ├── test_docling_client.py
│   ├── test_e2e_pipeline.py
│   ├── test_ingestion.py
│   ├── test_scorm_packaging.py
│   ├── test_syllabus_handler.py
│   ├── test_vector_store.py
│   └── test_writer.py
├── data/                         # Runtime data
│   ├── chroma/                   # ChromaDB persistent storage
│   ├── chunks/                   # Saved chunk JSON files
│   └── summaries/                # Document summaries
├── docs/                         # Documentation
│   ├── model-selection-playbook.md
│   ├── pipeline_walkthrough.md
│   ├── runbook.md
│   └── token-optimization-guide.md
├── input/                        # Input documents
├── output/                       # Generated SCORM packages
├── adapters/                     # LLM adapter configs
├── reports/                      # Evaluation reports
├── deploy/                       # Deployment configs
├── pyproject.toml                # Project configuration (uv)
├── uv.lock                       # Lockfile
├── .env                          # Environment variables (not committed)
├── .env.example                  # Environment template
└── README.md                     # Project documentation
```

## Directory Purposes

### `src/scorm_agents/`
**Purpose:** Core application code organized by domain
**Contains:** All business logic, agents, CLI, and bot
**Key files:**
- `cli.py` — Main CLI interface with Typer
- `pipeline.py` — LangGraph parallel orchestration
- `config.py` — Centralized settings with env var binding

### `src/scorm_agents/architect/`
**Purpose:** Interactive course structure design
**Contains:** ReAct agent, schemas, document tools
**Key files:**
- `agent.py` — `run_architect()` with interactive approval loop
- `schema.py` — `CourseStructure`, `Module`, `Lesson`, `LearningObjective`
- `tools.py` — `list_documents()`, `search_documents()`, `get_chapter_text()`

### `src/scorm_agents/writer/`
**Purpose:** RAG-based lesson content generation
**Contains:** Deterministic 3-step pipeline (ADR-057)
**Key files:**
- `agent.py` — `write_lesson()` with multi-query retrieval
- `schema.py` — `CourseContent`, `ModuleContent`, `LessonContent`

### `src/scorm_agents/assessment/`
**Purpose:** Grounded assessment question generation
**Contains:** MCQ, True/False, Matching generators with validation
**Key files:**
- `agent.py` — `generate_lesson_assessment()` with retry validation
- `schema.py` — `LessonAssessment`, `MCQQuestion`, `MatchingQuestion`

### `src/scorm_agents/ingestion/`
**Purpose:** Document conversion, chunking, embedding, storage
**Contains:** Docling integration, ChromaDB wrapper, summarization
**Key files:**
- `pipeline.py` — `ingest_documents()` orchestrator
- `store.py` — `VectorStore` ChromaDB abstraction
- `chunker.py` — `chunk_document()` with HybridChunker
- `converter.py` — Docling document conversion

### `src/scorm_agents/scorm/`
**Purpose:** SCORM 1.2 package generation
**Contains:** HTML rendering, manifest generation, ZIP packaging
**Key files:**
- `packager.py` — `package_course()` ZIP assembly
- `renderer.py` — `create_renderer()` Jinja2 HTML factory
- `manifest.py` — `generate_manifest()` imsmanifest.xml builder
- `static/` — SCORM API JavaScript and CSS files
- `templates/lesson.html.j2` — Lesson page template

### `src/scorm_agents/bot/`
**Purpose:** Telegram bot alternative interface
**Contains:** aiogram handlers, FSM, database, job queue
**Key files:**
- `main.py` — Bot entry point with router registration
- `handlers/` — Message and command handlers
- `queue.py` — SQLite-backed async job queue
- `db.py` — Database initialization and queries
- `states.py` — FSM state definitions

### `src/scorm_agents/clients/`
**Purpose:** External service API wrappers
**Contains:** LLM, embedding, reranker clients
**Key files:**
- `llm.py` — `create_llm()` LangChain ChatOpenAI factory
- `embeddings.py` — `create_embeddings()`, `embed_queries()`
- `reranker.py` — `RerankerClient` async context manager

### `src/scorm_agents/evaluation/`
**Purpose:** Retrieval quality evaluation and metrics
**Contains:** Baseline tests, golden set evaluation, harness
**Key files:**
- `metrics.py` — NDCG, precision@k calculations
- `harness.py` — Evaluation test runner

### `tests/`
**Purpose:** Test suite
**Contains:** Unit and integration tests
**Key files:**
- `test_scorm_packaging.py` — Packaging smoke tests
- `test_e2e_pipeline.py` — End-to-end pipeline tests (requires live infra)

### `data/`
**Purpose:** Runtime data storage
**Contains:** ChromaDB, chunks, summaries
**Generated:** Yes (created at runtime)
**Committed:** No (in .gitignore)

## Key File Locations

**Entry Points:**
- `src/scorm_agents/__main__.py` — CLI entry (`python -m scorm_agents`)
- `src/scorm_agents/cli.py` — CLI command definitions
- `src/scorm_agents/bot/main.py` — Bot entry (`python -m scorm_agents.bot.main`)

**Configuration:**
- `pyproject.toml` — Project metadata, dependencies, scripts
- `src/scorm_agents/config.py` — Runtime settings with env var binding

**Core Logic:**
- `src/scorm_agents/pipeline.py` — Parallel lesson processing graph
- `src/scorm_agents/architect/agent.py` — Interactive course design
- `src/scorm_agents/writer/agent.py` — RAG content generation
- `src/scorm_agents/scorm/packager.py` — ZIP packaging

**Schemas:**
- `src/scorm_agents/architect/schema.py` — Course structure models
- `src/scorm_agents/writer/schema.py` — Content models
- `src/scorm_agents/assessment/schema.py` — Assessment models

**Utilities:**
- `src/scorm_agents/errors.py` — Exception hierarchy and retry decorator
- `src/scorm_agents/progress.py` — Stage tracking and console reporting
- `src/scorm_agents/tracing.py` — Langfuse observability

## Naming Conventions

**Files:**
- Module files use lowercase with underscores: `agent.py`, `schema.py`
- Test files prefixed with `test_`: `test_architect.py`
- Handler files describe purpose: `commands.py`, `upload.py`

**Directories:**
- Domain-based grouping: `architect/`, `writer/`, `ingestion/`
- Singular nouns: `client/`, `scorm/` (not `clients/`, `scorms/`)

**Classes:**
- PascalCase for dataclasses and handlers: `CourseStructure`, `VectorStore`
- Suffix patterns: `*Agent` for agents, `*State` for FSM states

**Functions:**
- snake_case throughout: `run_architect()`, `write_lesson()`
- Factory functions prefixed with `create_`: `create_llm()`, `create_renderer()`
- Async functions prefixed with verb: `ingest_documents()`, `generate_lesson_assessment()`

**Variables:**
- snake_case for local variables
- Type aliases use PascalCase: `ProgressCallback`, `HtmlRenderer`
- Constants use UPPER_SNAKE_CASE in module scope: `COLLECTION_NAME`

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
- Register in `src/scorm_agents/bot/main.py` router includes
- Define states in `src/scorm_agents/bot/states.py` if using FSM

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

### `output/`
**Purpose:** Generated SCORM ZIP packages
**Generated:** Yes (by pipeline)
**Committed:** No (in .gitignore)

### `.opencode/`
**Purpose:** GSD tooling configuration and workflows
**Generated:** Yes (by GSD system)
**Committed:** Yes (part of project tooling)

---

*Structure analysis: 2026-03-31*
