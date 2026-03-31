# Phase 1: Project Cleanup & Language Detection - Context

**Gathered:** 2025-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Clean project structure and implement manual language selection system for Russian/Kazakh course generation. NO automatic language detection — user explicitly selects output language per course.

</domain>

<decisions>
## Implementation Decisions

### Project Cleanup
- **D-01:** Archive `1_clean.json`, `2_clean.json` to `archive/` directory
- **D-02:** Archive `.agent/` and `.gemini/` directories to `archive/dotdirs/`
- **D-03:** Delete `image.png` from root (unreferenced asset)
- **D-04:** Archive `Docling_test/` directory to `archive/`
- **D-05:** Keep `model_capabilities.yaml` in root (active configuration)
- **D-06:** `other_stuff/` remains as archive directory for Russian documents

### Language Selection (No Auto-Detection)
- **D-07:** SKIP automatic language detection entirely
- **D-08:** User MUST explicitly select language (Russian or Kazakh) before course generation
- **D-09:** Language selection happens AFTER document upload, before processing starts
- **D-10:** Telegram bot flow: Upload → "Which language? 🇷🇺 Russian / 🇰🇿 Kazakh" → Processing
- **D-11:** Language is locked after user selection and Architect Agent structure approval

### Translation System
- **D-12:** Use YAML format for translation files (`translations/ru.yaml`, `translations/kk.yaml`)
- **D-13:** Store translation files in `src/scorm_agents/translations/` directory
- **D-14:** YAML structure: nested keys with domain grouping (bot.*, errors.*, ui.*)
- **D-15:** Support comments in YAML for translator guidance

### Error Handling
- **D-16:** Technical/debug error messages remain in English
- **D-17:** Only user-facing error messages in bot/UI are localized

### Testing
- **D-18:** Test documents stored in `tests/fixtures/` with subdirectories:
  - `tests/fixtures/ru/` — Russian test documents
  - `tests/fixtures/kk/` — Kazakh test documents
- **D-19:** Tests must use REAL documents (PDF, DOCX), NO mocks per TEST-01
- **D-20:** Language selection tested via bot flow and CLI integration

### the agent's Discretion
- Loading/lookup mechanism for translation files (cache at startup or lazy load)
- Specific YAML nesting structure (flat vs nested keys)
- Fallback strategy if translation key is missing (use Russian as default or show key name)

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Project Documentation
- `.planning/REQUIREMENTS.md` — All v1 requirements (LANG-01 to TEST-08)
- `.planning/ROADMAP.md` — Phase 1 scope and dependencies
- `.planning/PROJECT.md` — Core value and constraints

### Codebase Conventions
- `.planning/codebase/CONVENTIONS.md` — Python 3.12, snake_case, Pydantic patterns
- `.planning/codebase/STRUCTURE.md` — Directory layout and where to add code
- `.planning/codebase/STACK.md` — Tech stack (LangGraph, aiogram, PyYAML)

### Existing Implementation Patterns
- `src/scorm_agents/config.py` — Pydantic Settings pattern for configuration
- `src/scorm_agents/bot/handlers/upload.py` — Document upload handler pattern
- `src/scorm_agents/bot/states.py` — FSM state definitions for bot flow

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **Pydantic Settings** (`src/scorm_agents/config.py`): Use for language configuration
- **Bot FSM** (`src/scorm_agents/bot/states.py`): Add language selection state
- **YAML dependency** (`pyyaml` in pyproject.toml): Already available for translations

### Established Patterns
- **Configuration**: All settings via `Settings` class with `SCORM_` prefix env vars
- **Bot handlers**: aiogram handlers in `src/scorm_agents/bot/handlers/`
- **Async patterns**: Use `async def`, `pytest-asyncio` for tests
- **Error handling**: Custom exception hierarchy in `src/scorm_agents/errors.py`

### Integration Points
- **Bot flow**: Add language selection step between upload and processing
- **Pipeline**: Pass selected language to Architect Agent and Writer Agent
- **Ingestion**: No changes needed (language doesn't affect document processing)
- **SCORM packaging**: Use language for template string selection

</code_context>

<specifics>
## Specific Ideas

### Translation File Structure (Proposed)
```yaml
# src/scorm_agents/translations/ru.yaml
bot:
  upload_prompt: "Загрузите документ для создания курса (PDF, DOCX, PPTX)"
  language_prompt: "Выберите язык курса:"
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
```

### Bot Flow
1. User uploads document
2. Bot asks: "Выберите язык курса: 🇷🇺 Русский / 🇰🇿 Қазақша"
3. User selects language
4. Language stored in job metadata
5. Pipeline uses selected language for all content generation

### Files to Archive
- Root: `1_clean.json`, `2_clean.json`, `image.png`
- Directories: `.agent/`, `.gemini/`, `Docling_test/`
- Destination: `archive/` with subdirectories for organization

</specifics>

<deferred>
## Deferred Ideas

### Reviewed Todos (not folded)
None — discussion stayed within phase scope

### Future Phase Ideas
- **Phase 2 (Terminology)**: Create glossary files (TERM-07, TERM-08)
- **Phase 4 (Guidance)**: User structure input via `/structure` command (GUID-01)
- **v2 enhancement**: Auto-detection with override (LANG-06) — user rejected for v1

</deferred>

---

*Phase: 01-project-cleanup-language-detection*
*Context gathered: 2025-03-31*
