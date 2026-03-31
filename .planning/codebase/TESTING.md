# Testing Patterns

**Analysis Date:** 2026-03-31

## Test Framework

### Runner
- **pytest** (configured in `pyproject.toml` dependency-groups.dev)
- **pytest-asyncio** for async test support

### Configuration
```toml
[tool.pytest.ini_options]
markers = [
    "e2e: end-to-end tests requiring live infrastructure",
    "evaluation: retrieval quality evaluation tests (require live infra)",
]
```

### Run Commands
```bash
# Run all tests
uv run pytest tests/

# Run with coverage (not explicitly configured, use pytest-cov if needed)
uv run pytest tests/ --cov=src/scorm_agents

# Run specific test file
uv run pytest tests/test_bot_db.py -v

# Run e2e tests (requires live infrastructure)
uv run pytest tests/test_e2e_pipeline.py -v -m e2e

# Run async tests
uv run pytest tests/test_concurrency.py -v
```

## Test File Organization

### Location
- Tests located in `tests/` directory at project root
- Co-located tests only for evaluation module: `src/scorm_agents/evaluation/tests/`

### Naming Convention
- Test files prefixed with `test_`: `test_bot_db.py`, `test_goals.py`
- Pattern: `test_{module_name}.py` or `test_{feature}.py`

### Directory Structure
```
tests/
├── conftest.py              # Shared fixtures
├── fixtures/                # Test data files
│   ├── ru/                  # Russian test documents
│   └── kk/                  # Kazakh test documents
├── test_bot_db.py           # Bot database tests
├── test_goals.py           # Architect goals tests
├── test_progress.py        # Progress module tests
├── test_concurrency.py     # Queue/concurrency tests
├── test_e2e_pipeline.py  # End-to-end tests
└── test_*.py               # Feature-specific tests
```

## Test Structure

### Suite Organization
```python
"""Tests for bot database layer."""

import pytest
import pytest_asyncio

from scorm_agents.bot.db import get_or_create_user, init_db


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


@pytest.mark.asyncio
async def test_get_or_create_user_new(db):
    """First call creates a new user."""
    user = await get_or_create_user(db, 12345, "Alice")
    assert user.id == 12345
    assert user.full_name == "Alice"
```

### Key Patterns
- **Async tests:** Use `@pytest.mark.asyncio` decorator
- **Async fixtures:** Use `@pytest_asyncio.fixture` decorator
- **Test docstrings:** Describe behavior being tested
- **Assertions:** Direct assertions on returned values

## Mocking

### Framework
- Standard library `unittest.mock`: `AsyncMock`, `MagicMock`, `PropertyMock`, `patch`

### Patterns
```python
from unittest.mock import AsyncMock, MagicMock, patch

@pytest.fixture
def mock_bot(db, job_queue):
    """AsyncMock of aiogram.Bot with _dp_db and _dp_queue attached."""
    bot = AsyncMock()
    bot.__dict__["_dp_db"] = db
    bot.__dict__["_dp_queue"] = job_queue
    bot.download = AsyncMock()
    return bot

# Patch example
with patch("scorm_agents.bot.handlers.admin._admin_ids", [99999]):
    result = await admin_filter(message)
```

### What to Mock
- External APIs (Telegram Bot API)
- Database connections (use temporary test DB instead)
- File system operations (use temporary directories)
- LLM calls in unit tests (test logic, not LLM output)

### What NOT to Mock
- Database schema operations (use real SQLite in-memory)
- Internal data transformations
- Pydantic model validation

## Fixtures and Factories

### Test Data Location
- `tests/fixtures/` - Contains test documents (PDFs, DOCXs)
- Language-specific subdirectories: `fixtures/ru/`, `fixtures/kk/`

### Fixture Patterns
```python
# Session-scoped fixtures for expensive operations
@pytest.fixture(scope="session")
def fixtures_dir() -> Path:
    """Return the path to test fixtures directory."""
    return Path(__file__).parent / "fixtures"

# Factory functions for test data creation
def make_message(text: str = "", user_id: int = 12345) -> AsyncMock:
    """Factory to create a mock types.Message."""
    msg = AsyncMock()
    msg.text = text
    msg.from_user = MagicMock()
    msg.from_user.id = user_id
    return msg

# Helper functions for complex setup
async def create_registered_user(db, user_id: int = 12345, 
                                  full_name: str = "Test User", 
                                  phone: str = "+77001112233"):
    """Helper: create a user with phone already set."""
    await get_or_create_user(db, user_id, full_name)
    await update_user_phone(db, user_id, phone)
```

### Database Fixtures
```python
@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection with schema initialized."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()

@pytest.fixture
def temp_chroma_dir():
    """Provide a temporary directory for ChromaDB."""
    with tempfile.TemporaryDirectory() as d:
        yield Path(d)
```

## Test Types

### Unit Tests
- Test individual functions in isolation
- Fast execution (< 1 second per test)
- No external dependencies
- Examples: `test_bot_db.py`, `test_progress.py`, `test_goals.py`

### Integration Tests
- Test component interactions
- May use temporary databases/files
- Examples: `test_integration_upload.py`, `test_integration_registration.py`

### E2E Tests
- Test full pipeline with live infrastructure
- Require vLLM instances running
- Marked with `@pytest.mark.e2e`
- Located in `tests/test_e2e_pipeline.py`

```python
@pytest.mark.e2e
def test_full_pipeline_produces_valid_scorm_zip() -> None:
    """Run scorm-agents create with real docs and validate the output ZIP."""
    # Uses subprocess to run actual CLI
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "create", ...],
        capture_output=True,
        text=True,
        timeout=600,
    )
    assert result.returncode == 0
```

### Evaluation Tests
- Retrieval quality evaluation tests
- Require live infrastructure
- Marked with `@pytest.mark.evaluation`

## Common Patterns

### Async Testing
```python
@pytest.mark.asyncio
async def test_conversation_save_and_retrieve(db):
    """Messages are saved and retrieved in chronological order."""
    await get_or_create_user(db, 1, "Bob")
    await save_message(db, 1, "user", "Hello")
    await save_message(db, 1, "assistant", "Hi!")

    msgs = await get_conversation(db, 1)
    assert len(msgs) == 2
    assert msgs[0].role == "user"
```

### Error Testing
```python
def test_stage_tracker_context_manager_error():
    """StageTracker emits error event on exception."""
    events: list[ProgressEvent] = []
    
    def capture(event: ProgressEvent) -> None:
        events.append(event)

    try:
        with StageTracker(StageType.ARCHITECT, capture) as tracker:
            raise ValueError("test error")
    except ValueError:
        pass

    assert len(events) == 2  # started, error
    assert events[1].status == "error"
```

### State Testing
```python
@pytest.mark.asyncio
async def test_free_runs_counting(db):
    """free_runs_used counter reflects increments and resets."""
    await get_or_create_user(db, 1, "Bob")
    assert await get_free_runs_used(db, 1) == 0

    await increment_free_runs_used(db, 1)
    assert await get_free_runs_used(db, 1) == 1

    await reset_free_runs(db, 1)
    assert await get_free_runs_used(db, 1) == 0
```

### CLI Testing
```python
def test_cli_help_shows_goal_option():
    """The create --help output contains --goal."""
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "create", "--help"],
        capture_output=True,
        text=True,
    )
    assert "--goal" in result.stdout
```

### Signature Testing
```python
def test_run_architect_signature_has_goals():
    """run_architect() function signature includes a 'goals' parameter."""
    from scorm_agents.architect.agent import run_architect

    sig = inspect.signature(run_architect)
    assert "goals" in sig.parameters
    param = sig.parameters["goals"]
    assert param.default is None
```

## Coverage

### Current Approach
- No explicit coverage requirements configured
- No coverage tool (like pytest-cov) in dependencies
- Tests focus on behavior verification, not line coverage

### Adding Coverage
To add coverage tracking:
```bash
uv add --dev pytest-cov
uv run pytest tests/ --cov=src/scorm_agents --cov-report=html
```

## Key Testing Principles

1. **Test behavior, not implementation** - Focus on what the code does, not how
2. **Fast feedback** - Unit tests run in milliseconds
3. **Deterministic** - Same input always produces same output
4. **Isolated** - Tests don't depend on each other
5. **Readable** - Test names describe the behavior being verified

---

*Testing analysis: 2026-03-31*

