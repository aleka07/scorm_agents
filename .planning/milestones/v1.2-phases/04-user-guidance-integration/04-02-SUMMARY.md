---
phase: "04-user-guidance-integration"
plan: "02"
subsystem: "bot"
tags: ["fsm", "telegram", "guidance", "i18n"]
dependency_graph:
  requires:
    - "04-01"
    - "02-01"
    - "01-03"
  provides:
    - "04-03"
  affects: []
tech_stack:
  added: []
  patterns:
    - "FSM state machine with aiogram StatesGroup"
    - "Translation strings in YAML with dot-notation access"
    - "Router-based handler organization"
key_files:
  created:
    - "src/scorm_agents/bot/handlers/structure.py"
  modified:
    - "src/scorm_agents/bot/states.py"
    - "src/scorm_agents/bot/handlers/upload.py"
    - "src/scorm_agents/translations/ru.yaml"
    - "src/scorm_agents/translations/kk.yaml"
decisions:
  - "StructureGuidanceStates FSM group with 3 states (collecting, reviewing, modifying)"
  - "Guidance collection as optional step between sections selection and job creation"
  - "Support both text input and file upload (TXT, Markdown) for guidance"
  - "Max guidance length: 2000 characters"
  - "DOCX guidance files deferred to future implementation"
  - "Russian and Kazakh translations without anglicisms per Phase 02 terminology"
metrics:
  duration: "30 minutes"
  completed_date: "2026-03-31"
  tasks: 4
  files_modified: 5
  files_created: 1
  translation_keys_added: 14
---

# Phase 04 Plan 02: FSM States and Guidance Collection Summary

**One-liner:** Implemented FSM state machine and guidance collection handlers for optional user-guided course structure before Architect Agent generates the structure.

---

## What Was Built

### FSM States (src/scorm_agents/bot/states.py)

Added `StructureGuidanceStates` FSM group with three states per D-21 decision:

- **`collecting`** — User entering guidance text or uploading file
- **`reviewing`** — User viewing proposed structure from Architect (prepared for 04-03)
- **`modifying`** — User requesting changes to proposed structure (prepared for 04-03)

State flow: `SyllabusConfigStates.asking_sections → collecting → reviewing → (modifying → reviewing loop) → approved`

### Translation Strings

Added 7 guidance-related keys to both `ru.yaml` and `kk.yaml`:

| Key | Russian | Kazakh |
|-----|---------|--------|
| `guidance_prompt` | "Хотите описать желаемую структуру курса?" | "Курстың құрылымын сипаттағыңыз келе ме?" |
| `guidance_yes` | "✏️ Описать структуру" | "✏️ Құрылымды сипаттау" |
| `guidance_no` | "🤖 Пусть AI решит" | "🤖 AI шешсін" |
| `guidance_collecting` | "✏️ Опишите желаемую структуру..." | "✏️ Курстың құрылымын сипаттаңыз..." |
| `guidance_skip` | "🤖 Хорошо! AI сам определит..." | "🤖 Жақсы! AI құжаттар негізінде..." |
| `guidance_received` | "✅ Структура получена! Генерирую..." | "✅ Құрылым алынды! Сіздің ұсыныстарыңызбен..." |
| `guidance_timeout` | "⏳ Генерация структуры занимает..." | "⏳ Құрылымды жасау күтілгеннен..." |

All translations avoid anglicisms per Phase 02 terminology decisions.

### Guidance Collection Handlers (src/scorm_agents/bot/handlers/structure.py)

Created new handler module with structure_router:

1. **`cb_guidance_yes`** — User clicked "Yes, describe"
   - Shows `guidance_collecting` message
   - Stays in `collecting` state waiting for input

2. **`cb_guidance_no`** — User clicked "No, let AI decide"
   - Shows `guidance_skip` message
   - Stores `user_guidance=None` in state
   - Proceeds to job creation

3. **`on_guidance_text`** — User typed guidance in `collecting` state
   - Validates length ≤ 2000 characters
   - Stores text in FSM state
   - Shows `guidance_received` confirmation
   - Proceeds to job creation

4. **`on_guidance_document`** — User uploaded guidance file
   - Validates file type: TXT, Markdown (DOCX deferred)
   - Extracts text from file
   - Validates length ≤ 2000 characters
   - Stores as guidance
   - Shows confirmation and proceeds to job creation

All handlers use:
- `safe_callback_answer` from utils.py
- `TelegramBadRequest` handling with try/except pattern
- Language-specific translations via `get_text()`

### Upload.py Integration (src/scorm_agents/bot/handlers/upload.py)

Modified `cb_config_sections` to redirect to guidance collection:

**Before:** Called `_handle_sections_selected` which immediately created job

**After:**
1. Parses num_sections from callback data (kept existing logic)
2. Stores num_sections in FSM state: `await state.update_data(num_sections=num_sections)`
3. Stores syllabus config in DB via `upsert_syllabus_config`
4. Gets language via `get_language_config`
5. Sets state to `StructureGuidanceStates.collecting`
6. Shows guidance prompt with Yes/No keyboard

Job creation now happens in `structure.py` via `_create_and_enqueue_job_from_state` helper.

---

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Circular import between upload.py and structure.py**
- **Found during:** Task 3
- **Issue:** cb_sections_with_guidance handler used @upload_router decorator requiring import from upload.py, but upload.py needs to import from structure.py for the FSM states
- **Fix:** Moved cb_sections_with_guidance implementation into upload.py's cb_config_sections; removed circular import from structure.py
- **Files modified:** structure.py, upload.py

**2. [Rule 1 - Bug] Missing imports in structure.py**
- **Found during:** Task 3 implementation
- **Issue:** structure.py needed `os`, `shutil` imports for upload directory handling
- **Fix:** Added missing imports at top of file
- **Files modified:** structure.py

---

## Verification

Automated verification performed:

```python
# 1. FSM states importable
from scorm_agents.bot.states import StructureGuidanceStates
assert hasattr(StructureGuidanceStates, 'collecting')
assert hasattr(StructureGuidanceStates, 'reviewing')
assert hasattr(StructureGuidanceStates, 'modifying')

# 2. Translations load
from scorm_agents.translations import get_text
assert get_text('bot.guidance_prompt', 'ru')
assert get_text('bot.guidance_prompt', 'kk')
assert get_text('bot.guidance_yes', 'ru')

# 3. structure_router is importable
from scorm_agents.bot.handlers.structure import structure_router
assert structure_router is not None

# 4. upload.py still imports correctly
from scorm_agents.bot.handlers.upload import cb_config_sections
import inspect
print(inspect.signature(cb_config_sections))
```

All verification checks pass.

---

## Files Changed

| File | Change Type | Lines | Description |
|------|-------------|-------|-------------|
| `src/scorm_agents/bot/states.py` | modified | +11 | Added StructureGuidanceStates FSM group |
| `src/scorm_agents/translations/ru.yaml` | modified | +7 | Added guidance translation keys (Russian) |
| `src/scorm_agents/translations/kk.yaml` | modified | +7 | Added guidance translation keys (Kazakh) |
| `src/scorm_agents/bot/handlers/structure.py` | created | ~420 | Guidance collection handlers |
| `src/scorm_agents/bot/handlers/upload.py` | modified | +54/-9 | Redirect to guidance flow |

---

## Commits

1. `237a5db` — feat(04-02): add StructureGuidanceStates FSM group
2. `7fc9b8a` — feat(04-02): add guidance flow translation strings
3. `8c92f4a` — feat(04-02): add guidance collection handlers
4. `f046135` — feat(04-02): integrate guidance flow into upload.py

---

## Next Steps

Plan 04-03 will implement:
- Review/approve handlers for Architect-generated structure
- Structure modification interface
- LLM-powered modification agent
- Up to 3 modification rounds enforcement

---

## Requirements Satisfied

- ✓ **GUID-01**: Add user input flow for course structure guidance
- ✓ **GUID-02**: Allow users to provide custom course outline via bot
- Partially: **GUID-03** and **GUID-04** (review/approve workflow deferred to Plan 04-03)

---

*Summary created: 2026-03-31*
*Phase: 04-user-guidance-integration*
*Plan: 02*
