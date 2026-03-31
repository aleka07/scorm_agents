# Coding Conventions

**Analysis Date:** 2026-03-31

## Language & Version

**Primary:** Python 3.12+ (specified in `.python-version`)

**Required Imports:** All source files use `from __future__ import annotations` for forward reference support. This pattern appears in 50+ files across the codebase.

## Naming Patterns

### Files
- Module names use `snake_case`: `agent.py`, `db.py`, `packager.py`
- Test files prefixed with `test_`: `test_bot_db.py`, `test_goals.py`, `test_progress.py`
- No `__init__.py` barrel files in most packages (explicit imports preferred)

### Functions
- Use `snake_case` consistently: `get_or_create_user()`, `run_architect()`, `_sanitize_json()`
- Private helpers prefixed with underscore: `_row_to_user()`, `_parse_course_structure()`
- Async functions use `async def` naming convention with `_async` suffix only when sync variant exists
- Factory functions prefixed with `create_`: `create_llm()`, `create_stage_tracker()`

### Variables
- Local variables use `snake_case`: `user_id`, `course_hours`, `zip_path`
- Type variables use single uppercase: `F = TypeVar("F", bound=Callable)`
- Constants use uppercase with underscores in module scope: `MAX_CHUNK_CHARS = 24_000`

### Classes
- Pydantic models use PascalCase: `User`, `Course`, `Job`
- Dataclasses use PascalCase: `CourseStructure`, `Lesson`, `LearningObjective`
- Custom exceptions use PascalCase with Error suffix: `ScormAgentsError`, `LLMError`
- Enum-like constants use PascalCase: `StageType.INGESTION`, `RegistrationStates`

## Code Style

### Formatting
- No explicit formatter configuration (no black/ruff/isort config found)
- 4-space indentation observed throughout
- Line length appears to be ~100 characters (implicit)
- Double quotes for human-readable strings: `"Hello world"`
- Single quotes acceptable for identifiers/internal strings: `'completed'`

### Docstrings
- All modules have module-level docstring explaining purpose:
  ```python
  """Async SQLite database layer for the Telegram bot."""
  ```
- All public functions have Google-style docstrings with Args/Returns/Raises sections:
  ```python
  def get_settings() -> Settings:
      """Create and return a Settings instance."""
      return Settings()
  ```

### Type Annotations
- **Full type annotation coverage** required for function signatures
- Use union syntax with `|`: `User | None`, `str | None`
- Use `list[Type]` instead of `List[Type]` (Python 3.9+ style)
- Return type annotations always present: `async def init_db(...) -> aiosqlite.Connection`
- Complex types annotated: `Callable[[str], None] | None`

### Comments
- Section dividers for long files:
  ```python
  # ── Users ────────────────────────────────────────────────────────────
  ```
- ADR references in code: `# ADR-009`, `# ADR-012`
- Inline comments explain WHY not WHAT
- File paths in backticks: `src/services/user.ts`

## Import Organization

### Order
1. `from __future__ import annotations` (always first)
2. Standard library imports: `import json`, `import logging`
3. Third-party imports: `from langchain_core.messages import HumanMessage`
4. Internal imports: `from scorm_agents.config import Settings`

### Path Aliases
- No path aliases configured in pyproject.toml
- Full package path imports: `from scorm_agents.bot.db import get_or_create_user`

## Error Handling

### Custom Exception Hierarchy
Located in `src/scorm_agents/errors.py`:
```python
class ScormAgentsError(Exception):
    """Base error for all SCORM Agents errors."""

class IngestionError(ScormAgentsError):
    """Document processing failures."""

class LLMError(ScormAgentsError):
    """LLM, embedding, or reranker call failures."""
```

### Retry Decorator
Use `@retry_async` decorator for transient failures:
```python
@retry_async(max_retries=3, backoff=1.0)
async def call_llm(...): ...
```

### Error Patterns
- Explicit error wrapping with `raise ... from e` for traceability
- Graceful degradation pattern: return `None` for "not found" cases

## Async Patterns

### Libraries Used
- `pytest-asyncio` for async test support
- `aiosqlite` for async database operations
- `aiogram` for async Telegram bot
- `httpx` for async HTTP client

### Database Fixtures
```python
@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()
```

### Key Async Rules
- Always use `await` for async calls, even in tests marked with `@pytest.mark.asyncio`
- Use `AsyncMock` from `unittest.mock` for mocking async functions

## Logging

### Framework
- Standard library `logging` used exclusively
- Module-level logger: `logger = logging.getLogger(__name__)`
- Use appropriate levels: `logger.warning()`, `logger.info()`, `logger.debug()`

### Patterns
- Include context in messages:
  ```python
  logger.info("%s Content generated (%d chars)", lesson_tag, len(content.content))
  ```
- Suppress noisy third-party loggers:
  ```python
  for _noisy in ("rapidocr_onnxruntime", "docling.pipeline", "httpx"):
      logging.getLogger(_noisy).setLevel(logging.ERROR)
  ```

## Function Design

### Size Guidelines
- Functions typically 10-50 lines
- Complex logic broken into private helpers

### Parameter Patterns
- Settings object passed explicitly: `settings: Settings`
- Database connection passed as parameter (dependency injection pattern)
- Optional parameters use `| None = None`

### Return Patterns
- Return typed unions for nullable results: `User | None`
- Return dataclasses/models for structured data
- Return booleans for success/failure operations

## Module Design

### Exports
- Explicit exports via `__all__` not commonly used
- Import what you need pattern observed
- Minimal use of `__init__.py` for re-exports

### Code Organization Within Files
1. Docstring
2. `from __future__` import
3. Imports
4. Module-level constants
5. Type aliases
6. Classes
7. Functions (public first, then private)
8. Helper functions

## Configuration

### Settings Pattern
- Settings cached via function: `get_settings() -> Settings`
- All config values have sensible defaults
- Environment variables prefixed with `SCORM_` (e.g., `SCORM_LLM_BASE_URL`)
- Pydantic Settings with validation:
  ```python
  class Settings(BaseSettings):
      model_config = SettingsConfigDict(
          env_file=".env",
          env_prefix="SCORM_",
          case_sensitive=False,
          extra="ignore",
      )
  ```

---

*Convention analysis: 2026-03-31*

