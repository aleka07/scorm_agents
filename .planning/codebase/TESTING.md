# Testing Patterns

**Analysis Date:** 2026-03-31

## Test Framework

**Runner:**
- **pytest** with **pytest-asyncio** for async support
- Config in `pyproject.toml`:
```toml
[tool.pytest.ini_options]
markers = [
    "e2e: end-to-end tests requiring live infrastructure",
    "evaluation: retrieval quality evaluation tests (require live infra)",
]
```

**Dependencies:**
```toml
[dependency-groups]
dev = [
    "pytest",
    "pytest-asyncio",
]
```

**Run Commands:**
```bash
# Run all tests
uv run pytest

# Run with verbose output
uv run pytest -v

# Run E2E tests only
uv run pytest -m e2e

# Run specific test file
uv run pytest tests/test_bot_db.py -v

# Run async tests
uv run pytest tests/test_concurrency.py -v
```

## Test File Organization

**Location:**
- Main tests in `tests/` directory at project root
- Additional tests in `src/scorm_agents/evaluation/tests/`
- Docling tests in `Docling_test/`

**Naming:**
- Test files prefixed with `test_`: `test_bot_db.py`, `test_goals.py`
- 31+ test files found in codebase

**Structure:**
```
tests/
├── conftest.py          # Shared fixtures
├── test_bot_db.py       # Database layer tests
├── test_bot_handlers.py # Bot handler tests
├── test_e2e_pipeline.py # E2E pipeline tests
├── test_concurrency.py  # Concurrency tests
├── test_edge_cases.py   # Edge case tests
└── test_phase*.py       # Phase-specific tests
```

## Test Structure

**Suite Organization:**
- Tests grouped by functionality in separate files
- Test functions use descriptive names: `test_init_db_creates_tables`, `test_free_runs_counting`

**Test Function Pattern:**
```python
@pytest.mark.asyncio
async def test_get_or_create_user_new(db):
    """First call creates a new user."""
    user = await get_or_create_user(db, 12345, "Alice")
    assert user.id == 12345
    assert user.full_name == "Alice"
    assert user.phone is None
    assert user.free_runs_used == 0
```

**Async Test Pattern:**
```python
@pytest.mark.asyncio
async def test_async_operation(db):
    """Test description here."""
    result = await some_async_function(db)
    assert result is not None
```

**Sync Test Pattern:**
```python
def test_system_prompt_is_non_empty():
    """System prompt must contain content."""
    assert len(SYSTEM_PROMPT) > 100
```

## Fixtures

**Location:** `tests/conftest.py`

**Database Fixture:**
```python
@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection with schema initialized."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()
```

**Mock Fixtures:**
```python
@pytest.fixture
def mock_bot(db, job_queue):
    """AsyncMock of aiogram.Bot with _dp_db and _dp_queue attached."""
    bot = AsyncMock()
    bot.__dict__["_dp_db"] = db
    bot.__dict__["_dp_queue"] = job_queue
    bot.download = AsyncMock()
    return bot

@pytest.fixture
def fsm_state():
    """AsyncMock of aiogram FSMContext."""
    state = AsyncMock()
    _data: dict = {}
    
    async def _get_data():
        return dict(_data)
    
    state.get_data = _get_data
    return state
```

**Factory Functions (in conftest.py):**
```python
def make_message(
    text: str = "",
    user_id: int = 12345,
    full_name: str = "Test User",
    chat_id: int | None = None,
    bot: AsyncMock | None = None,
):
    """Factory to create a mock types.Message with proper from_user, chat, answer."""
    msg = AsyncMock()
    msg.text = text
    # ... setup
    return msg
```

## Mocking

**Framework:** `unittest.mock` (AsyncMock, MagicMock, PropertyMock, patch)

**Patterns:**

**Mock External Services:**
```python
from unittest.mock import AsyncMock, MagicMock, patch

@patch("langfuse.langchain.CallbackHandler")
def test_handler_created_when_enabled(MockCB):
    MockCB.return_value = MagicMock()
    settings = _make_settings(langfuse_enabled=True)
    handler = get_langfuse_handler(settings)
    assert handler is not None
    MockCB.assert_called_once()
```

**Mock with Side Effects:**
```python
cb.bot.send_document = AsyncMock(
    side_effect=TelegramBadRequest(
        method=MagicMock(),
        message="Request Entity Too Large",
    )
)
```

**Monkeypatch for Global State:**
```python
@pytest.mark.asyncio
async def test_admin_filter_rejects_non_admin(monkeypatch):
    import scorm_agents.bot.handlers.admin as admin_mod
    monkeypatch.setattr(admin_mod, "_admin_ids", [99999])
    # ... test
```

**What to Mock:**
- External API calls (LLM services, Telegram API)
- Database connections (use in-memory SQLite)
- File system operations (use temp directories)
- Time-dependent operations

**What NOT to Mock:**
- Internal business logic (test the real implementation)
- Data models and schemas
- Pure functions without side effects

## Test Types

**Unit Tests:**
- Test individual functions/methods
- Fast execution (< 1s per test)
- No external dependencies
- Example: `tests/test_progress.py`, `tests/test_goals.py`

**Integration Tests:**
- Test component interactions
- Use real database (SQLite in-memory)
- Mock external services only
- Example: `tests/test_bot_db.py`, `tests/test_integration_upload.py`

**E2E Tests:**
- Full pipeline execution
- Require live infrastructure (vLLM, ChromaDB)
- Marked with `@pytest.mark.e2e`
- Example: `tests/test_e2e_pipeline.py`

**Phase-Specific Tests:**
- Named by phase number: `test_phase1_critical_rag_fixes.py`
- Test specific feature implementations
- Often include regression tests

## Test Data

**Factories:**
```python
async def create_registered_user(
    db, user_id: int = 12345, full_name: str = "Test User", phone: str = "+77001112233"
):
    """Helper: create a user with phone already set (bypasses registration)."""
    await get_or_create_user(db, user_id, full_name)
    await update_user_phone(db, user_id, phone)
```

**Inline Test Data:**
```python
# Create test users directly
for uid in [1001, 1002, 1003]:
    await create_registered_user(db, user_id=uid, full_name=f"User{uid}")
```

**Temporary Files:**
```python
with tempfile.TemporaryDirectory() as d:
    conn = await init_db(os.path.join(d, "test.db"))
    yield conn
    await conn.close()
```

## Assertions

**Common Patterns:**
```python
# Value assertions
assert user.id == 12345
assert len(courses) == 1

# Type assertions  
assert user.phone is None
assert courses[0].id == course.id

# Exception content assertions
assert "OOM" in failed_job.error_message

# Mock call assertions
msg.answer.assert_called()
mock_bot.download.assert_not_called()
```

**Async Assertion Pattern:**
```python
# For mock async calls
cb.message.edit_text.assert_called()
call_text = cb.message.edit_text.call_args.args[0]
assert "не найден" in call_text
```

## Coverage

**Requirements:** Not explicitly enforced in pyproject.toml

**Test Count:** 31+ test files with hundreds of test cases

**Coverage Areas:**
- Database layer: Comprehensive (`test_bot_db.py` - 187 lines of tests)
- Bot handlers: Well covered (`test_bot_handlers.py`, `test_edge_cases.py`)
- Pipeline: E2E coverage (`test_e2e_pipeline.py`)
- Progress tracking: Unit tested (`test_progress.py`)
- Concurrency: Multi-user scenarios (`test_concurrency.py`)

## Common Patterns

**Async Testing:**
```python
@pytest.mark.asyncio
async def test_async_db_operations(db):
    """Test async database calls."""
    await create_registered_user(db, user_id=100)
    user = await get_user(db, 100)
    assert user is not None
```

**Error Testing:**
```python
@pytest.mark.asyncio
async def test_stage_tracker_context_manager_error():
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
    assert "test error" in events[1].message
```

**State Testing:**
```python
async def test_large_file_rejection(db, fsm_state, mock_bot):
    """Document exceeding 20MB → error message, upload state preserved."""
    await create_registered_user(db, user_id=700)
    await fsm_state.set_state(UploadStates.collecting)
    
    # ... trigger handler
    await on_document(msg, fsm_state, mock_bot)
    
    # Verify state
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") == UploadStates.collecting
```

---

*Testing analysis: 2026-03-31*
