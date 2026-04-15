<!-- GSD:project-start source:PROJECT.md -->
## Project

**SCORM Agents — Language & UX Enhancement**

AI-powered SCORM 1.2 course generator that transforms corporate documents into interactive e-learning packages. Currently supports document ingestion via Docling, AI-driven course structure design with Architect Agent, RAG-grounded content generation with Writer Agent, and assessment generation.

**This enhancement focuses on:** Multi-language support (Russian/Kazakh), removal of anglicisms from generated content, improved handling of small documents (complete content preservation), and user guidance integration for course customization.

**Core Value:** Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

### Constraints

- **Tech Stack:** Must use existing Qwen models via vLLM — cannot switch to GPT-4 or other APIs for cost reasons
- **Timeline:** Target completion within 2-3 weeks for v1 enhancements
- **Compatibility:** Must maintain Chamilo LMS compatibility
- **Dependencies:** LangGraph, Docling, ChromaDB versions must remain stable
- **Performance:** Language detection/processing should not increase generation time by >20%
- **Data Privacy:** All processing stays on-premise (vLLM local), no external translation APIs
<!-- GSD:project-end -->

<!-- GSD:stack-start source:codebase/STACK.md -->
## Technology Stack

## Languages
- **Python 3.12** - All application code, agents, and services
- **JavaScript** - SCORM API wrapper (`src/scorm_agents/scorm/` templates)
- **HTML/CSS** - Course templates and SCORM packaging
## Runtime
- Python 3.12 (specified in `.python-version`)
- Docker support via multi-stage Dockerfile
- **uv** (Astral) - Modern Python package manager
- Lockfile: `uv.lock` present
- Build backend: `uv_build`
## Frameworks
- **LangGraph** - Pipeline orchestration with Send API for parallel processing
- **LangChain** - LLM abstractions and chain composition
- **Typer** - Command-line interface with type hints
- **aiogram 3.x** - Async Telegram Bot API framework
- **Pydantic Settings** - Environment-based configuration management
- **Jinja2** - HTML template rendering for SCORM packages
- **pytest** - Test runner
- **pytest-asyncio** - Async test support
- **uv** - Dependency management and virtual environments
- **Docker** - Containerized deployment
## Key Dependencies
- `langchain-openai` - OpenAI-compatible LLM client (used with vLLM)
- `langgraph` - Graph-based agent orchestration
- `chromadb` - Vector store for document embeddings
- `docling` - Document parsing (PDF, DOCX, PPTX)
- `httpx` - Async HTTP client for external APIs
- `aiosqlite` - Async SQLite for bot persistence
- `langfuse` - LLM observability and tracing
- `pyyaml` - YAML configuration parsing
- `markdown` - Markdown processing
## Configuration
- All configuration via `.env` file
- Environment prefix: `SCORM_` for core, `SCORM_TELEGRAM_` for bot
- Pydantic Settings with validation
- `.env` - Runtime environment variables (not committed)
- `.env.example` - Template with all options documented
- `pyproject.toml` - Project metadata and dependencies
- `docker-compose.yml` - Container orchestration
- `SCORM_LLM_BASE_URL` - vLLM LLM endpoint
- `SCORM_EMBEDDING_BASE_URL` - vLLM embedding endpoint
- `SCORM_RERANKER_BASE_URL` - vLLM reranker endpoint
- `SCORM_TELEGRAM_BOT_TOKEN` - Telegram bot authentication
## Platform Requirements
- Python 3.12+
- uv package manager
- Access to three vLLM instances (LLM, Embedding, Reranker)
- Docker with host networking mode
- GPU(s) with sufficient VRAM for Qwen models
- vLLM instances running on accessible network
- vLLM (self-hosted) for LLM inference
- vLLM for embeddings
- vLLM for reranking
- Langfuse (optional) for observability
- Telegram Bot API for bot functionality
<!-- GSD:stack-end -->

<!-- GSD:conventions-start source:CONVENTIONS.md -->
## Conventions

## Language & Version
- **Python 3.12+** required (specified in `.python-version`)
- All source files use `from __future__ import annotations` for forward reference support (51+ files use this pattern)
## Naming Patterns
- Module names use `snake_case`: `agent.py`, `registration.py`, `test_bot_db.py`
- Test files prefixed with `test_`: `test_bot_db.py`, `test_goals.py`
- No `__init__.py` barrel files in most packages (explicit imports preferred)
- Use `snake_case` consistently: `get_or_create_user()`, `run_architect()`, `_sanitize_json()`
- Private helpers prefixed with underscore: `_row_to_user()`, `_parse_course_structure()`
- Async functions use `async def` naming convention with `_async` suffix only when sync variant exists
- Local variables use `snake_case`: `user_id`, `course_hours`, `zip_path`
- Type variables use single uppercase: `F = TypeVar("F", bound=Callable)`
- Constants use uppercase with underscores in module scope
- Pydantic models use PascalCase: `User`, `Course`, `Job`
- Dataclasses use PascalCase: `CourseStructure`, `Lesson`, `LearningObjective`
- Custom exceptions use PascalCase with Error suffix: `ScormAgentsError`, `LLMError`
- Enum-like constants use PascalCase: `StageType.INGESTION`, `RegistrationStates`
- Pydantic BaseModel for data models: `class User(BaseModel)`
- Dataclasses for lightweight structures: `@dataclass class Lesson`
- Exception hierarchy with base class: `class ScormAgentsError(Exception)`
## Code Style
- No explicit formatter configuration (no black/ruff/isort config found)
- 4-space indentation observed throughout
- Line length appears to be ~100 characters (implicit)
- Full type annotation coverage required for function signatures
- Use union syntax with `|`: `User | None`, `str | None`
- Use `list[Type]` instead of `List[Type]` (Python 3.9+ style)
- Return type annotations always present: `async def init_db(...) -> aiosqlite.Connection`
- Complex types annotated: `Callable[[str], None] | None`
- Double quotes for human-readable strings: `"Hello world"`
- Single quotes acceptable for identifiers/internal strings: `'completed'`
- Docstrings use triple double quotes with backslash continuation for long strings
## Import Organization
- No path aliases configured
- Full package path imports: `from scorm_agents.bot.db import get_or_create_user`
## Error Handling
- Custom exception hierarchy in `src/scorm_agents/errors.py`:
- Use `@retry_async` decorator for transient failures:
- Explicit error wrapping with `raise ... from e` for traceability
- Graceful degradation pattern: return `None` for "not found" cases
## Async Patterns
- `pytest-asyncio` for async test support
- `aiosqlite` for async database operations
- `aiogram` for async Telegram bot
- Database fixtures use `pytest_asyncio.fixture`:
- Always use `await` for async calls, even in tests marked with `@pytest.mark.asyncio`
## Logging
- Module-level logger: `logger = logging.getLogger(__name__)`
- Use appropriate levels: `logger.warning()`, `logger.info()`, `logger.debug()`
- Include context in messages:
## Configuration
- Settings cached via function: `get_settings() -> Settings`
- All config values have sensible defaults
## Comments & Docstrings
- All modules have module-level docstring explaining purpose
- All public functions have Google-style docstrings with Args/Returns/Raises sections
- Example from `src/scorm_agents/errors.py`:
- Section dividers for long files: `# ── Users ────────────────────────────────────────────────────────────`
- ADR references in code: `# ADR-009`, `# ADR-012`
- Inline comments explain WHY not WHAT
## Function Design
- Functions typically 10-50 lines
- Complex logic broken into private helpers
- Settings object passed explicitly: `settings: Settings`
- Database connection passed as parameter (dependency injection pattern)
- Optional parameters use `| None = None`
- Return typed unions for nullable results: `User | None`
- Return dataclasses/models for structured data
- Return booleans for success/failure operations
## Module Design
- Explicit exports via `__all__` not commonly used
- Import what you need pattern observed
- Minimal use of `__init__.py` for re-exports
- Direct imports preferred: `from scorm_agents.bot.db import get_or_create_user` rather than `from scorm_agents.bot import get_or_create_user`
## Code Organization Within Files
<!-- GSD:conventions-end -->

<!-- GSD:architecture-start source:ARCHITECTURE.md -->
## Architecture

## Pattern Overview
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
### RAG Retrieval Flow:
### Bot Flow:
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
- Base: `ScormAgentsError` — root of all custom exceptions
- Domain-specific: `IngestionError`, `LLMError`, `PackagingError`, `ConfigError`
- Retry: `@retry_async` decorator for transient HTTP errors (ADR-compliant)
- Location: `src/scorm_agents/errors.py`
## Cross-Cutting Concerns
- Standard library `logging` with configurable levels
- Noisy third-party loggers suppressed to ERROR (docling, httpx, etc.)
- Pydantic for config validation via `BaseSettings`
- Custom validation in `_validate_assessment()` for assessment structure
- JSON schema validation for LLM structured outputs
- API keys via environment variables (`SCORM_LLM_API_KEY`, etc.)
- Telegram bot token via `SCORM_TELEGRAM_BOT_TOKEN`
- Langfuse keys optional for observability
- Langfuse integration via `CallbackHandler`
- Per-lesson handlers to avoid OpenTelemetry context deadlock in parallel execution
- Location: `src/scorm_agents/tracing.py`
<!-- GSD:architecture-end -->

<!-- GSD:workflow-start source:GSD defaults -->
## GSD Workflow Enforcement

Before using Edit, Write, or other file-changing tools, start work through a GSD command so planning artifacts and execution context stay in sync.

Use these entry points:
- `/gsd:quick` for small fixes, doc updates, and ad-hoc tasks
- `/gsd:debug` for investigation and bug fixing
- `/gsd:execute-phase` for planned phase work

Do not make direct repo edits outside a GSD workflow unless the user explicitly asks to bypass it.
<!-- GSD:workflow-end -->

<!-- GSD:rules-start -->
## AI Agent Integration Rules

AI agents write code in isolated phases. The integration between phases is where bugs hide. These rules exist to prevent the **entire category** of cross-boundary errors.

### Principle 1: Contract Integrity — Both Sides Must Match

When touching **either** side of a caller–callee boundary, verify the other side:

- **Changed a function signature?** → `grep -rn "function_name" src/ tests/` — update ALL call sites.
- **Changed a call site (added args, made async)?** → Open the function definition — verify it accepts them.
- **Changed a type alias (e.g. `HtmlRenderer`)?** → Verify every implementation and every caller matches.

This catches: renderer args mismatch, missing `await`, wrong param count, type alias drift.

### Principle 2: Never Suppress Errors Silently

- **`# type: ignore`** requires an explanatory comment proving you understand WHY it's safe.
- **`try/except: pass`** is forbidden — at minimum, log the exception.
- **`importlib` hacks to bypass import errors** = a symptom, not a fix. Fix the import, don't work around it.

If you need a suppression, the underlying design is wrong. Fix the design.

### Principle 3: Test the Real Path, Not a Simulation

After every change, run the real import chain:
```bash
python -c "from scorm_agents.bot.pipeline_runner import run_pipeline_job; print('OK')"
```

- If tests use mocks or hacks that bypass real imports, add **one real integration smoke test**.
- If a test passes but the actual runtime fails, the test is lying — delete the hack, test the truth.

### Principle 4: Namespace Hygiene

- **Before creating a directory**, verify no `.py` file with the same name exists (`ls` first).
- **Python packages shadow files** — `pipeline/` kills `pipeline.py`. Always.
- **When moving a file into a package**, update the `__init__.py` re-exports immediately.

### Principle 5: Verify at the Integration Point

Unit tests per phase are insufficient. After completing work, always verify at the **boundary** where phases connect:

```bash
# Runtime integration test
./deploy/manage.sh restart && ./deploy/manage.sh logs
```

The last 5% of work (wiring phases together) causes 80% of deployment bugs. Test it first, not last.

---

**TL;DR:** Every change crosses a boundary. Check both sides of every boundary. Test at the real integration point, not through mocks. Never suppress an error you don't understand.
<!-- GSD:rules-end -->



<!-- GSD:profile-start -->
## Developer Profile

> Profile not yet configured. Run `/gsd:profile-user` to generate your developer profile.
> This section is managed by `generate-claude-profile` -- do not edit manually.
<!-- GSD:profile-end -->
