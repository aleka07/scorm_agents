# Coding Conventions

**Analysis Date:** 2026-03-31

## Language & Version

- **Python 3.12+** required (specified in `.python-version`)
- All source files use `from __future__ import annotations` for forward reference support (51+ files use this pattern)

## Naming Patterns

**Files:**
- Module names use `snake_case`: `agent.py`, `registration.py`, `test_bot_db.py`
- Test files prefixed with `test_`: `test_bot_db.py`, `test_goals.py`
- No `__init__.py` barrel files in most packages (explicit imports preferred)

**Functions:**
- Use `snake_case` consistently: `get_or_create_user()`, `run_architect()`, `_sanitize_json()`
- Private helpers prefixed with underscore: `_row_to_user()`, `_parse_course_structure()`
- Async functions use `async def` naming convention with `_async` suffix only when sync variant exists

**Variables:**
- Local variables use `snake_case`: `user_id`, `course_hours`, `zip_path`
- Type variables use single uppercase: `F = TypeVar("F", bound=Callable)`
- Constants use uppercase with underscores in module scope

**Types:**
- Pydantic models use PascalCase: `User`, `Course`, `Job`
- Dataclasses use PascalCase: `CourseStructure`, `Lesson`, `LearningObjective`
- Custom exceptions use PascalCase with Error suffix: `ScormAgentsError`, `LLMError`
- Enum-like constants use PascalCase: `StageType.INGESTION`, `RegistrationStates`

**Classes:**
- Pydantic BaseModel for data models: `class User(BaseModel)`
- Dataclasses for lightweight structures: `@dataclass class Lesson`
- Exception hierarchy with base class: `class ScormAgentsError(Exception)`

## Code Style

**Formatting:**
- No explicit formatter configuration (no black/ruff/isort config found)
- 4-space indentation observed throughout
- Line length appears to be ~100 characters (implicit)

**Type Hints:**
- Full type annotation coverage required for function signatures
- Use union syntax with `|`: `User | None`, `str | None`
- Use `list[Type]` instead of `List[Type]` (Python 3.9+ style)
- Return type annotations always present: `async def init_db(...) -> aiosqlite.Connection`
- Complex types annotated: `Callable[[str], None] | None`

**String Quotes:**
- Double quotes for human-readable strings: `"Hello world"`
- Single quotes acceptable for identifiers/internal strings: `'completed'`
- Docstrings use triple double quotes with backslash continuation for long strings

## Import Organization

**Order:**
1. `from __future__ import annotations` (always first)
2. Standard library imports: `import json`, `from typing import Callable`
3. Third-party imports: `from pydantic import BaseModel`, `import aiosqlite`
4. Local imports: `from scorm_agents.config import Settings`

**Patterns:**
```python
from __future__ import annotations

import json
import re
from typing import Callable

from langchain_core.messages import HumanMessage
from langgraph.prebuilt import create_react_agent

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.clients.llm import create_llm
```

**Path Aliases:**
- No path aliases configured
- Full package path imports: `from scorm_agents.bot.db import get_or_create_user`

## Error Handling

**Patterns:**
- Custom exception hierarchy in `src/scorm_agents/errors.py`:
  - `ScormAgentsError` (base)
  - `IngestionError`, `LLMError`, `PackagingError`, `ConfigError`

- Use `@retry_async` decorator for transient failures:
```python
from scorm_agents.errors import retry_async, LLMError

@retry_async(max_retries=3, backoff=1.0)
async def call_external_service(...):
    ...
```

- Explicit error wrapping with `raise ... from e` for traceability
- Graceful degradation pattern: return `None` for "not found" cases

## Async Patterns

**Framework:**
- `pytest-asyncio` for async test support
- `aiosqlite` for async database operations
- `aiogram` for async Telegram bot

**Patterns:**
- Database fixtures use `pytest_asyncio.fixture`:
```python
@pytest_asyncio.fixture
async def db():
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()
```

- Always use `await` for async calls, even in tests marked with `@pytest.mark.asyncio`

## Logging

**Framework:** Standard library `logging`

**Patterns:**
- Module-level logger: `logger = logging.getLogger(__name__)`
- Use appropriate levels: `logger.warning()`, `logger.info()`, `logger.debug()`
- Include context in messages:
```python
logger.warning(
    "Transient error in %s (attempt %d/%d), retrying in %.1fs: %s",
    fn.__name__, attempt + 1, max_retries, wait, e
)
```

## Configuration

**Framework:** `pydantic-settings` (ADR-009)

**Patterns:**
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="SCORM_",
        case_sensitive=False,
        extra="ignore",
    )
    
    llm_base_url: str = "http://localhost:8000/v1"
```

- Settings cached via function: `get_settings() -> Settings`
- All config values have sensible defaults

## Comments & Docstrings

**Docstrings:**
- All modules have module-level docstring explaining purpose
- All public functions have Google-style docstrings with Args/Returns/Raises sections
- Example from `src/scorm_agents/errors.py`:
```python
"""Async retry decorator with exponential backoff for transient errors.

Usage:
    @retry_async(max_retries=3, backoff=1.0)
    async def call_llm(...): ...
"""
```

**Comments:**
- Section dividers for long files: `# ── Users ────────────────────────────────────────────────────────────`
- ADR references in code: `# ADR-009`, `# ADR-012`
- Inline comments explain WHY not WHAT

## Function Design

**Size:**
- Functions typically 10-50 lines
- Complex logic broken into private helpers

**Parameters:**
- Settings object passed explicitly: `settings: Settings`
- Database connection passed as parameter (dependency injection pattern)
- Optional parameters use `| None = None`

**Return Values:**
- Return typed unions for nullable results: `User | None`
- Return dataclasses/models for structured data
- Return booleans for success/failure operations

## Module Design

**Exports:**
- Explicit exports via `__all__` not commonly used
- Import what you need pattern observed

**Barrel Files:**
- Minimal use of `__init__.py` for re-exports
- Direct imports preferred: `from scorm_agents.bot.db import get_or_create_user` rather than `from scorm_agents.bot import get_or_create_user`

## Code Organization Within Files

**Structure:**
1. Module docstring
2. `from __future__` import
3. Standard library imports
4. Third-party imports
5. Local imports
6. Constants/module-level variables
7. Public functions (grouped by category with dividers)
8. Internal helpers at bottom

**Dividers for long files:**
```python
# ── Users ────────────────────────────────────────────────────────────
# ── Courses ──────────────────────────────────────────────────────────
# ── Internal helpers ─────────────────────────────────────────────────
```

---

*Convention analysis: 2026-03-31*
