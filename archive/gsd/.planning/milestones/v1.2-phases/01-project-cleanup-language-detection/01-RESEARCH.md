# Phase 1: Project Cleanup & Language Selection - Research

**Researched:** 2025-03-31
**Domain:** Python i18n, aiogram FSM, project organization
**Confidence:** HIGH

## Summary

Phase 1 involves two distinct workstreams: **project cleanup** (moving files to archive/) and **language selection system** (manual selection, NOT auto-detection per D-07). The user has explicitly decided to SKIP automatic language detection entirely.

The language selection system requires:
1. New FSM state group (`LanguageStates`) inserted between upload and syllabus config
2. YAML translation files for Russian (ru) and Kazakh (kk)  
3. Database schema extension to store selected language
4. Translation loader module with dot-notation key access
5. Real document tests in `tests/fixtures/ru/` and `tests/fixtures/kk/`

**Primary recommendation:** Implement manual language selection with YAML-based translations, store language in `syllabus_config` table alongside hours/sections, use Russian as fallback.

## User Constraints (from CONTEXT.md)

### Locked Decisions
| ID | Decision | Implication |
|----|----------|-------------|
| D-07 | **SKIP automatic language detection entirely** | Do NOT implement any auto-detection logic |
| D-08 | User MUST explicitly select language (Russian or Kazakh) | Mandatory language selection step in bot flow |
| D-09 | Language selection happens AFTER document upload, BEFORE processing | Sequence: Upload → Language Select → Syllabus Config → Processing |
| D-10 | Telegram bot flow: Upload → "Which language? 🇷🇺 Russian / 🇰🇿 Kazakh" → Processing | UI pattern locked |
| D-11 | Language locked after user selection and Architect Agent approval | Immutable after confirmation |
| D-12 | Use YAML format for translation files | `translations/ru.yaml`, `translations/kk.yaml` |
| D-13 | Store translation files in `src/scorm_agents/translations/` | Directory structure locked |
| D-14 | YAML structure: nested keys with domain grouping (bot.*, errors.*, ui.*) | Naming convention locked |
| D-16 | Technical/debug error messages remain in English | Only user-facing messages localized |
| D-18 | Test documents in `tests/fixtures/` with `ru/` and `kk/` subdirectories | Test structure locked |
| D-19 | Tests must use REAL documents (PDF, DOCX), NO mocks | No mocking allowed |

### the agent's Discretion
- Loading/lookup mechanism for translation files (cache at startup vs lazy load)
- Specific YAML nesting structure depth (flat vs nested keys)
- Fallback strategy if translation key is missing (Russian default vs show key name)

### Deferred Ideas (OUT OF SCOPE)
- LANG-06 (auto-detection with override) — user rejected for v1
- TERM-07/08 (glossary files) — Phase 2
- GUID-01 (/structure command) — Phase 4
- Uzbek language support — v2

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| LANG-01 | System detects document language (ru/kk) automatically | **REQUIREMENT CHANGED** — Skip per D-07. Implement manual selection instead. |
| LANG-02 | User can manually override language selection | **IMPLEMENTED** — Manual selection is primary method per D-08 |
| LANG-03 | All generated course content is in detected/selected language | Store language in DB, pass to pipeline via job metadata |
| LANG-04 | UI messages and bot responses support ru/kk localization | YAML translation system with domain-scoped keys |
| LANG-05 | Error messages are localized | User-facing errors only (D-16), technical remain English |
| ORG-01 | Audit all files in project root | List: `1_clean.json`, `2_clean.json`, `image.png`, `.agent/`, `.gemini/`, `Docling_test/` |
| ORG-02 | Move non-essential files to `archive/` | Create `archive/` and subdirectories |
| ORG-03 | Delete or archive files not referenced in codebase | Delete `image.png`, archive others |
| ORG-04 | Clean up `other_stuff/` directory | Already exists as archive per D-06 |
| ORG-05 | Update README.md with current project structure | Post-cleanup documentation update |
| ORG-06 | Ensure all source code is under `src/` | Verified — all source in `src/scorm_agents/` |
| ORG-07 | Ensure tests are under `tests/` | Verified — all tests in `tests/` |
| ORG-08 | Remove unused scripts from root | Check root for any .py scripts to archive/delete |
| TEST-01 | All tests use REAL documents (not mocks) | Create `tests/fixtures/ru/` and `tests/fixtures/kk/` with sample PDFs/DOCXs |
| TEST-02 | Language selection tested with real Russian and Kazakh documents | Test flow with real documents in both languages |
| TEST-03 | Terminology verified by generating real SCORM packages | End-to-end test with language selection |
| TEST-04 | Small document handling tested with real 3-5 page compliance documents | Real compliance docs in fixtures |
| TEST-05 | End-to-end tests generate real courses and verify in Chamilo LMS | Manual verification step |
| TEST-06 | NO mock LLM calls — all tests use actual vLLM endpoint | Real vLLM integration required |
| TEST-07 | Performance tests measure real generation times | Benchmark tests |
| TEST-08 | Integration tests use real ChromaDB, real Docling, real file system | No mocking infrastructure |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| PyYAML | 6.0.3+ | Translation file loading | Already in dependencies, safe_load for security |
| aiogram FSM | 3.14+ | Bot state management | Existing pattern, battle-tested |
| aiosqlite | 0.20+ | Language persistence | Already used for all bot data |
| pydantic | Latest | Translation data models | Consistent with existing codebase |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| pathlib | stdlib | Path handling for translation files | Standard Python approach |
| functools.lru_cache | stdlib | Translation caching at startup | Avoid reloading YAML on every message |

### Don't Use
| Instead of | Don't Use | Why |
|------------|-----------|-----|
| PyYAML safe_load | PyYAML load() | Security — prevents arbitrary code execution |
| Native YAML | JSON for translations | YAML supports comments for translator guidance (D-15) |
| External i18n libs | python-i18n, i18nice | Overkill for 2-language project, adds dependency |

## Architecture Patterns

### Recommended Project Structure

```
src/scorm_agents/
├── translations/           # NEW: YAML translation files
│   ├── __init__.py        # Translation loader module
│   ├── ru.yaml            # Russian translations
│   └── kk.yaml            # Kazakh translations
├── bot/
│   ├── states.py          # ADD: LanguageStates group
│   ├── handlers/
│   │   └── language.py    # NEW: Language selection handlers
│   ├── keyboards.py       # ADD: language selection keyboard
│   └── db.py             # MODIFY: Add language to schema
└── ...

tests/
├── fixtures/             # NEW: Test documents by language
│   ├── ru/              # Russian test PDFs/DOCXs
│   └── kk/              # Kazakh test PDFs/DOCXs
└── test_language.py     # NEW: Language selection tests

archive/                  # NEW: Archived files
├── dotdirs/
│   ├── .agent/
│   └── .gemini/
├── Docling_test/
├── 1_clean.json
└── 2_clean.json
```

### Pattern 1: YAML Translation Files

**What:** Nested YAML with dot-notation key access
**When to use:** All user-facing strings in bot and UI
**Example:**
```yaml
# src/scorm_agents/translations/ru.yaml
bot:
  upload_prompt: "Загрузите документ для создания курса (PDF, DOCX, PPTX)"
  language_prompt: "Выберите язык курса:"
  language_selected: "✅ Язык курса: {language}"
  processing: "⏳ Обрабатываю документ..."
  
ui:
  next_lesson: "Следующий урок"
  previous_lesson: "Предыдущий урок"
  knowledge_check: "Проверка знаний"
  
assessment:
  true: "Верно"
  false: "Неверно"
  matching: "Сопоставление"
  submit: "Отправить"

errors:
  file_too_large: "❌ Файл слишком большой ({size} МБ). Максимум: {max_size} МБ"
  unsupported_format: "❌ Формат {format} не поддерживается"
```

### Pattern 2: Translation Loader Module

**What:** Singleton loader with cached translations and dot-notation access
**When to use:** All translation lookups
**Example:**
```python
# src/scorm_agents/translations/__init__.py
from __future__ import annotations

import yaml
from pathlib import Path
from functools import lru_cache
from typing import Any

# Supported languages with fallback chain
SUPPORTED_LANGUAGES = ["ru", "kk"]
DEFAULT_LANGUAGE = "ru"

@lru_cache(maxsize=1)
def _load_translations() -> dict[str, dict]:
    """Load all translation files at startup."""
    translations_dir = Path(__file__).parent
    result = {}
    for lang in SUPPORTED_LANGUAGES:
        file_path = translations_dir / f"{lang}.yaml"
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                result[lang] = yaml.safe_load(f)
    return result

def get_text(key: str, lang: str = DEFAULT_LANGUAGE, **kwargs) -> str:
    """Get translated text by dot-notation key.
    
    Args:
        key: Dot-notation path (e.g., "bot.upload_prompt")
        lang: Language code (ru/kk)
        **kwargs: Format string placeholders
    
    Returns:
        Translated string (fallback to key name if missing)
    """
    translations = _load_translations()
    
    # Try requested language
    result = _get_nested_key(translations.get(lang, {}), key)
    
    # Fallback to default language
    if result is None and lang != DEFAULT_LANGUAGE:
        result = _get_nested_key(translations.get(DEFAULT_LANGUAGE, {}), key)
    
    # Final fallback: key name
    if result is None:
        return key
    
    # Apply format placeholders
    if kwargs:
        try:
            return result.format(**kwargs)
        except (KeyError, ValueError):
            pass
    
    return result

def _get_nested_key(data: dict, key: str) -> str | None:
    """Navigate nested dict by dot-notation key."""
    parts = key.split(".")
    current = data
    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current if isinstance(current, str) else None
```

### Pattern 3: FSM State for Language Selection

**What:** New state group between UploadStates and SyllabusConfigStates
**When to use:** After upload complete, before syllabus configuration
**Example:**
```python
# src/scorm_agents/bot/states.py
from aiogram.fsm.state import State, StatesGroup

# ... existing states ...

class LanguageStates(StatesGroup):
    """Language selection flow states."""
    selecting = State()  # User choosing between Russian/Kazakh

# Updated flow sequence:
# UploadStates.collecting → LanguageStates.selecting → SyllabusConfigStates.asking_hours
```

### Pattern 4: Language Selection Handlers

**What:** Callback handlers for language selection with inline keyboard
**When to use:** After user clicks "upload_done"
**Example:**
```python
# src/scorm_agents/bot/handlers/language.py
from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from scorm_agents.bot.states import LanguageStates, SyllabusConfigStates
from scorm_agents.bot.keyboards import language_selection_keyboard
from scorm_agents.bot.db import upsert_language_config
from scorm_agents.translations import get_text

language_router = Router(name="language")

@language_router.callback_query(
    UploadStates.collecting,  # Or transition from upload_done handler
    F.data == "upload_done",
)
async def cb_upload_done_to_language(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Transition from upload to language selection."""
    # ... validate uploads exist ...
    
    await state.set_state(LanguageStates.selecting)
    
    # For now, show in Russian (default). After selection, will use selected lang.
    text = get_text("bot.language_prompt", "ru")
    kb = language_selection_keyboard()
    
    await callback.message.edit_text(text, reply_markup=kb)
    await safe_callback_answer(callback)

@language_router.callback_query(
    LanguageStates.selecting,
    F.data.startswith("lang_"),
)
async def cb_language_selected(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle language selection and store in DB."""
    lang = callback.data.split("lang_")[1]  # "ru" or "kk"
    
    # Store in database (extend syllabus_config or separate table)
    db = callback.bot.__dict__.get("_dp_db")
    await upsert_language_config(db, callback.from_user.id, lang)
    
    # Transition to syllabus config
    await state.set_state(SyllabusConfigStates.asking_hours)
    
    # Show confirmation in selected language
    lang_name = "Русский" if lang == "ru" else "Қазақша"
    text = get_text("bot.language_selected", lang, language=lang_name)
    await callback.message.edit_text(text)
    
    # Continue to hours selection...
```

### Pattern 5: Database Schema Extension

**What:** Add `language` column to `syllabus_config` table
**When to use:** Schema migration for new installs
**Example:**
```python
# In src/scorm_agents/bot/db.py, modify _SCHEMA:

CREATE TABLE IF NOT EXISTS syllabus_config (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id),
    course_hours REAL NOT NULL DEFAULT 2.0,
    num_sections INTEGER NOT NULL DEFAULT 3,
    language     TEXT NOT NULL DEFAULT 'ru',  -- NEW: 'ru' or 'kk'
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL,                -- NEW: track changes
    UNIQUE(user_id)
);

# Migration helper for existing databases:
async def _migrate_add_language_column(db: aiosqlite.Connection) -> None:
    """Add language column if it doesn't exist."""
    cursor = await db.execute(
        "SELECT name FROM pragma_table_info('syllabus_config') WHERE name='language'"
    )
    if not await cursor.fetchone():
        await db.execute(
            "ALTER TABLE syllabus_config ADD COLUMN language TEXT NOT NULL DEFAULT 'ru'"
        )
        await db.commit()
```

### Anti-Patterns to Avoid
- **Auto-detection:** User explicitly rejected this (D-07)
- **Storing language in FSM only:** Must persist to DB for pipeline access
- **Flat YAML structure:** Use nested keys for organization (bot.*, ui.*)
- **Hardcoded strings:** All user-facing strings must go through translation layer
- **Loading YAML on every message:** Cache at startup with lru_cache
- **Technical error localization:** Keep debug/technical errors in English (D-16)

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| YAML parsing | Custom regex/parser | `yaml.safe_load()` | Security, spec compliance, error handling |
| Nested dict access | Manual key splitting | `_get_nested_key()` helper | Edge cases, type safety |
| State management | Global variables | aiogram FSM | Proper isolation, cleanup, testing |
| Translation caching | Manual cache dict | `functools.lru_cache` | Standard, well-tested, LRU eviction |
| Keyboard building | String concatenation | `InlineKeyboardMarkup` with lists | Type safety, Telegram API compliance |

## Runtime State Inventory

This phase involves **NO** runtime state changes that persist beyond the deployment:

| Category | Items Found | Action Required |
|----------|-------------|------------------|
| Stored data | None — new feature, no existing data | Schema migration for `language` column |
| Live service config | None | No external service configuration affected |
| OS-registered state | None | No OS-level changes |
| Secrets/env vars | None | No new secrets required |
| Build artifacts | None | Standard Python package structure |

**Files being moved (no runtime impact):**
- `1_clean.json`, `2_clean.json` → `archive/` (data files)
- `.agent/`, `.gemini/` → `archive/dotdirs/` (development artifacts)
- `image.png` → Delete (unreferenced asset)
- `Docling_test/` → `archive/` (test artifacts)

## Common Pitfalls

### Pitfall 1: State Transition Confusion
**What goes wrong:** User gets stuck between upload and language selection, or language selection doesn't transition properly to syllabus config.
**Why it happens:** FSM state transitions must be explicit and ordered. Missing `await state.set_state()` or wrong state group reference.
**How to avoid:** 
- Draw state diagram: UploadStates.collecting → LanguageStates.selecting → SyllabusConfigStates.asking_hours
- Add state assertions in handlers: `assert await state.get_state() == LanguageStates.selecting`
- Test complete flow end-to-end

### Pitfall 2: Language Not Persisted to Pipeline
**What goes wrong:** User selects Kazakh but course generates in Russian.
**Why it happens:** Language stored in FSM but not passed to pipeline job; or pipeline doesn't read language from DB.
**How to avoid:**
- Store language in `syllabus_config` table (shared per-user config)
- Pass language from `syllabus_config` to pipeline via `run_pipeline_job()`
- Add language parameter to job tracking for visibility

### Pitfall 3: YAML Loading Performance
**What goes wrong:** Bot slows down as translation lookups reload YAML files.
**Why it happens:** Loading YAML on every `get_text()` call is I/O expensive.
**How to avoid:**
- Use `@lru_cache` to load all translations once at startup
- Cache invalidation only on bot restart (translations are static)
- Monitor with: `len(_load_translations.cache_info())`

### Pitfall 4: Missing Translation Keys
**What goes wrong:** User sees raw key names like "bot.upload_prompt" instead of actual text.
**Why it happens:** Key missing from YAML file, or typo in key name, or language not loaded.
**How to avoid:**
- Implement fallback: requested lang → default lang → key name
- Add tests that verify all used keys exist in both language files
- Log warnings for missing translations in development

### Pitfall 5: Technical Error Leakage
**What goes wrong:** Debug traceback appears in user-facing error message in Russian.
**Why it happens:** Error handling doesn't distinguish user-facing vs technical errors (D-16).
**How to avoid:**
- Two-tier error handling: `UserError` (localized) vs `TechnicalError` (English)
- Log technical errors with full tracebacks
- Show generic user-friendly message for technical errors: get_text("errors.generic")

## Code Examples

### Translation Usage in Bot Handlers

```python
# Before (hardcoded Russian):
await message.answer("✅ Файл загружен")

# After (localized):
from scorm_agents.translations import get_text

# During upload flow, use Russian as default until language selected
await message.answer(get_text("bot.file_uploaded", "ru"))

# After language selection, use user's choice
lang = await get_user_language(db, user_id)  # "ru" or "kk"
await message.answer(get_text("bot.file_uploaded", lang))
```

### Database Operations for Language

```python
# In db.py

async def upsert_language_config(
    db: aiosqlite.Connection,
    user_id: int,
    language: str,
) -> None:
    """Store or update user's selected language."""
    now = _now_iso()
    await db.execute(
        """INSERT INTO syllabus_config (user_id, course_hours, num_sections, language, created_at, updated_at)
           VALUES (?, 2.0, 3, ?, ?, ?)
           ON CONFLICT(user_id) DO UPDATE SET
               language = excluded.language,
               updated_at = excluded.updated_at""",
        (user_id, language, now, now),
    )
    await db.commit()

async def get_language_config(
    db: aiosqlite.Connection,
    user_id: int,
) -> str:
    """Get user's selected language, defaulting to 'ru'."""
    cursor = await db.execute(
        "SELECT language FROM syllabus_config WHERE user_id = ?",
        (user_id,),
    )
    row = await cursor.fetchone()
    return row[0] if row else "ru"
```

### Test Pattern for Language Selection

```python
# tests/test_language_selection.py
import pytest
from pathlib import Path

# Real test documents — NO MOCKS per TEST-01
RUSSIAN_DOC = Path("tests/fixtures/ru/sample.pdf")
KAZAKH_DOC = Path("tests/fixtures/kk/sample.pdf")

@pytest.mark.asyncio
async def test_language_selection_flow(db, mock_bot, fsm_state):
    """Test complete language selection flow with real document."""
    # Setup: Upload real Russian document
    # ... upload handler invocation ...
    
    # Trigger language selection
    await cb_upload_done(callback, fsm_state)
    
    # Verify state changed to selecting
    assert await fsm_state.get_state() == LanguageStates.selecting
    
    # Select Kazakh
    callback = make_callback("lang_kk")
    await cb_language_selected(callback, fsm_state)
    
    # Verify stored in DB
    lang = await get_language_config(db, 12345)
    assert lang == "kk"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Hardcoded Russian strings | YAML-based translations | v1.1 | Supports ru/kk, easier to extend |
| No language selection | Manual language selection | v1.1 | User control, no auto-detection complexity |
| Auto-detection (planned) | Manual selection only | v1.1 | Simpler, avoids accuracy issues |

**Deprecated/outdated:**
- LANG-06 (auto-detection with override) — explicitly deferred to v2 by user decision

## Open Questions

1. **Language storage scope: Per-job or per-user?**
   - What we know: SyllabusConfig is per-user, unique(user_id)
   - What's unclear: Should language persist across multiple courses, or be selected per-job?
   - Recommendation: Store in SyllabusConfig (per-user) for simplicity, user can change before each course

2. **Pipeline integration: How does language reach Writer Agent?**
   - What we know: Pipeline runner receives job_id, loads job from DB
   - What's unclear: Whether to pass language via job metadata or DB lookup
   - Recommendation: DB lookup via `get_language_config()` keeps pipeline interface stable

3. **Test document sources:**
   - What we know: Need real PDF/DOCX files in `tests/fixtures/ru/` and `tests/fixtures/kk/`
   - What's unclear: Where to source sample documents (create synthetic, or use existing)
   - Recommendation: Create simple 1-2 page synthetic documents in both languages for testing

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| PyYAML | Translation loading | ✓ | 6.0.3+ | — (already in deps) |
| aiogram | Bot FSM | ✓ | 3.14+ | — (already in deps) |
| aiosqlite | Language persistence | ✓ | 0.20+ | — (already in deps) |
| pytest | Test runner | ✓ | Latest | — (in dev deps) |
| pytest-asyncio | Async tests | ✓ | Latest | — (in dev deps) |
| vLLM endpoint | Real LLM tests | ⚠️ | — | Skip integration tests if unavailable |
| Russian test docs | TEST-02 | ❌ | — | Create synthetic 1-2 page docs |
| Kazakh test docs | TEST-02 | ❌ | — | Create synthetic 1-2 page docs |

**Missing dependencies with no fallback:**
- Test documents in `tests/fixtures/ru/` and `tests/fixtures/kk/` — must create

**Missing dependencies with fallback:**
- vLLM endpoint for integration tests — can mock only for unit tests, but TEST-01 requires real

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x with pytest-asyncio |
| Config file | `pyproject.toml` (markers defined) |
| Quick run command | `pytest tests/test_language.py -x -v` |
| Full suite command | `pytest tests/ -m "not e2e and not evaluation"` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| LANG-02 | Manual language selection | unit | `pytest tests/test_language.py::test_language_selection -x` | ❌ Wave 0 |
| LANG-03 | Language persisted to DB | integration | `pytest tests/test_language.py::test_language_persistence -x` | ❌ Wave 0 |
| LANG-04 | UI messages localized | unit | `pytest tests/test_translations.py::test_all_keys_exist -x` | ❌ Wave 0 |
| LANG-05 | User-facing errors localized | integration | `pytest tests/test_language.py::test_error_localization -x` | ❌ Wave 0 |
| ORG-01 | Files moved to archive | smoke | `ls archive/` verification | ❌ Wave 0 |
| TEST-01 | Real documents used | integration | File exists check | ❌ Wave 0 |
| TEST-02 | Language selection with real docs | e2e | `pytest tests/test_language.py -m e2e` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/test_{module}.py -x -v`
- **Per wave merge:** `pytest tests/ -m "not e2e and not evaluation" --tb=short`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/test_language.py` — covers LANG-02, LANG-03, language selection flow
- [ ] `tests/test_translations.py` — covers LANG-04, translation key verification
- [ ] `tests/fixtures/ru/sample.pdf` — Russian test document
- [ ] `tests/fixtures/kk/sample.pdf` — Kazakh test document
- [ ] `src/scorm_agents/translations/ru.yaml` — Russian translations
- [ ] `src/scorm_agents/translations/kk.yaml` — Kazakh translations
- [ ] `src/scorm_agents/translations/__init__.py` — Translation loader
- [ ] `src/scorm_agents/bot/handlers/language.py` — Language selection handlers

## Sources

### Primary (HIGH confidence)
- `/yaml/pyyaml` (Context7) — `yaml.safe_load()` patterns, error handling with ScannerError
- `src/scorm_agents/bot/states.py` — Existing FSM patterns (UploadStates, SyllabusConfigStates)
- `src/scorm_agents/bot/db.py` — Database schema patterns, aiosqlite usage
- `src/scorm_agents/bot/handlers/upload.py` — Handler patterns with state transitions
- `pyproject.toml` — Dependency verification (PyYAML 6.0.3+ already present)

### Secondary (MEDIUM confidence)
- 01-CONTEXT.md — User decisions, flow requirements, deferred items
- REQUIREMENTS.md — Phase requirement IDs and traceability
- aiogram 3.x documentation patterns — FSM state groups, callback handlers

### Tertiary (LOW confidence)
- Python i18n library landscape — Decided to NOT use external i18n libs per project scope

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — PyYAML already in deps, aiogram patterns established
- Architecture: HIGH — Clear FSM extension point, DB schema well-understood
- Pitfalls: MEDIUM — Some edge cases around state transitions need testing
- Environment: HIGH — All dependencies already available

**Research date:** 2025-03-31
**Valid until:** 2025-04-30 (30 days — stable stack, unlikely to change)
