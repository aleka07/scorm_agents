# Phase 4: User Guidance Integration - Context

**Gathered:** 2026-03-31
**Status:** Ready for planning

<domain>
## Phase Boundary

Add human-in-the-loop workflow for course structure customization. Users can provide guidance/outline before Architect generates structure, and optionally review/approve the generated structure before content generation. This is a Telegram bot UX enhancement that integrates with the existing pipeline.

Scope: Bot layer only — new FSM states, handlers, database schema for storing user guidance and proposed structures. Does NOT change Architect Agent internals (accepts guidance as seed parameter). Does NOT change Writer/Assessment/Packaging phases.

**New Flow:**
1. Upload documents → Language selection → Syllabus config (hours/sections)
2. **NEW:** Optional structure guidance collection (free text or file upload)
3. **NEW:** Architect generates structure using guidance as seed
4. **NEW:** Optional review/approve workflow (compact summary + modification options)
5. Job creation → Content generation

</domain>

<decisions>
## Implementation Decisions

### Outline Input Format (D-01 through D-03)
- **D-01:** Hybrid approach — free text as default, file upload as option for complex cases
- **D-02:** Supported file formats: TXT, Markdown, DOCX with structure description
- **D-03:** User describes desired structure in natural language (e.g., "Course about safety with modules: Intro, Hazards, Equipment")

### Workflow Integration Point (D-04 through D-06)
- **D-04:** Structure guidance is OPTIONAL step after syllabus config (hours/sections selection)
- **D-05:** Ask user: "Want to describe desired course structure?" with buttons "Yes, describe" / "No, let AI decide"
- **D-06:** User guidance passed to Architect Agent as seed — Architect uses it as recommendation, not strict requirement

### Architect Agent Integration (D-07 through D-09)
- **D-07:** Architect receives guidance parameter in addition to document summaries
- **D-08:** Architect treats guidance as seed/recommendation, can adapt and improve upon it
- **D-09:** If no guidance provided, Architect generates autonomously (current behavior)

### Review Presentation Style (D-10 through D-12)
- **D-10:** Compact summary format for review: "Course 'Title' (N modules, M lessons, ~X hours)"
- **D-11:** Show high-level stats only — detailed drill-down available via callback buttons if user wants
- **D-12:** Include quick action buttons: "Approve ✓" / "Modify 📝" / "Cancel ✗"

### Modification Interface (D-13 through D-16)
- **D-13:** Combined interface: action buttons for simple edits + LLM-powered free text for complex changes
- **D-14:** Action buttons: "Add module", "Remove module", "Rename", "Add lesson"
- **D-15:** Free text: "Add emergency situations module, remove section 2" — processed by LLM
- **D-16:** LLM (not traditional NLP) interprets modification requests and applies to structure

### Approval Flow Design (D-17 through D-20)
- **D-17:** Limited iteration model: up to 3 rounds of modifications per structure
- **D-18:** After 3 rounds or user says "looks good" → proceed to content generation
- **D-19:** User can cancel at any point — job not created, returns to main menu
- **D-20:** Approved structure stored in database with job reference

### State Management (D-21 through D-24)
- **D-21:** New FSM state group: `StructureGuidanceStates` with states: `collecting_guidance`, `reviewing_structure`, `modifying_structure`
- **D-22:** Store proposed structure temporarily (not final until approved)
- **D-23:** Structure persistence: per-job, cleaned up after approval/cancellation
- **D-24:** Database table: `proposed_structures` with job_id, structure_json, status, iteration_count

### Database Schema (D-25 through D-27)
- **D-25:** Add `user_guidance` column to jobs table (text, nullable)
- **D-26:** Add `structure_approved` boolean to jobs table (default false)
- **D-27:** Migration: job #2 (after language column migration from Phase 1)

### User Experience Details (D-28 through D-30)
- **D-28:** Progress indicator: "Generating structure with your guidance..." during Architect call
- **D-29:** Timeout handling: if Architect takes >60s, show "Still working..." message
- **D-30:** Cancellation is safe — no job created until approval

### the agent's Discretion
- Exact button labels and emoji choices (keep consistent with Phase 1-2 style)
- Message formatting for compact summary (use existing syllabus display patterns)
- Error message phrasing when modification request is unclear
- LLM prompt engineering for modification interpretation

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements
- `.planning/REQUIREMENTS.md` — GUID-01 through GUID-08 requirements
- `.planning/ROADMAP.md` — Phase 4 scope and dependencies

### Existing Bot Implementation
- `src/scorm_agents/bot/states.py` — FSM state groups pattern
- `src/scorm_agents/bot/handlers/upload.py` — Handler patterns, keyboard builders
- `src/scorm_agents/bot/db.py` — Database operations, existing schema
- `src/scorm_agents/bot/pipeline_runner.py` — Job execution flow
- `src/scorm_agents/bot/keyboards.py` — Keyboard building utilities

### Architect Integration
- `src/scorm_agents/architect/agent.py` — Architect Agent entry point
- `src/scorm_agents/architect/schema.py` — CourseStructure dataclass
- `src/scorm_agents/pipeline.py` — Pipeline orchestration

### Related Decisions (Prior Phases)
- Phase 1: Language selection flow — reuse pattern for optional step
- Phase 1: Database migration system — follow same pattern
- Phase 3: Configuration pattern — env vars with defaults

### Code Conventions
- `.planning/codebase/CONVENTIONS.md` — Python 3.12, aiogram patterns
- `.planning/codebase/ARCHITECTURE.md` — Bot layer architecture

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **FSM States** (`states.py`): Copy pattern from `LanguageStates`, `SyllabusConfigStates`
- **Database helpers** (`db.py`): `get_syllabus_config()`, `update_job_status()` patterns
- **Keyboard builders** (`upload.py`): `_hours_keyboard()`, `_sections_keyboard()` patterns
- **TelegramReporter** (`pipeline_runner.py`): Progress reporting, use for "Generating structure..."
- **Safe callbacks** (`utils.py`): `safe_callback_answer()` for all callback handlers
- **Translations** (`translations.py`): `get_text()` for localized messages

### Established Patterns
- **State flow**: Router with callback handlers per state
- **Database**: aiosqlite with WAL mode, migrations in `migrations.py`
- **Keyboards**: InlineKeyboardMarkup with InlineKeyboardButton rows
- **Error handling**: Try edit_text first, fallback to answer on TelegramBadRequest
- **Job tracking**: Jobs table with status field (queued/processing/completed/failed)

### Integration Points
- `upload.py:397` — After `upsert_syllabus_config()`, add guidance step before job creation
- `pipeline_runner.py:run_pipeline()` — Check structure_approved before content generation
- `architect/agent.py` — Add guidance parameter to `run_architect()` or similar
- `db.py:74-82` — Add new columns in migrations

### Files to Modify
1. `src/scorm_agents/bot/states.py` — Add StructureGuidanceStates group
2. `src/scorm_agents/bot/handlers/upload.py` — Add guidance handlers after syllabus config
3. `src/scorm_agents/bot/handlers/structure.py` — NEW: Review/approve handlers (or extend upload.py)
4. `src/scorm_agents/bot/db.py` — Add proposed structure functions
5. `src/scorm_agents/bot/migrations.py` — Migration #2 for new columns
6. `src/scorm_agents/architect/agent.py` — Accept guidance parameter
7. `src/scorm_agents/translations/ru.yaml` — Add guidance-related strings
8. `src/scorm_agents/translations/kk.yaml` — Add guidance-related strings (Kazakh)

</code_context>

<specifics>
## Specific Requirements

### FSM State Group
```python
class StructureGuidanceStates(StatesGroup):
    collecting = State()      # User entering guidance text
    reviewing = State()     # User viewing proposed structure
    modifying = State()     # User requesting changes
```

### Database Columns
```sql
-- Add to jobs table
ALTER TABLE jobs ADD COLUMN user_guidance TEXT;
ALTER TABLE jobs ADD COLUMN structure_approved BOOLEAN DEFAULT 0;
ALTER TABLE jobs ADD COLUMN proposed_structure TEXT; -- JSON
ALTER TABLE jobs ADD COLUMN structure_iteration INTEGER DEFAULT 0;
```

### Flow Message Examples

**Guidance Collection:**
```
Хотите описать желаемую структуру курса?

Например: "Курс про безопасность: Введение, Опасные зоны, Защитное оборудование"

[Описать структуру] [Пусть AI решит]
```

**Review Presentation:**
```
📋 Предложенная структура:

"Безопасность на производстве"
• 3 модуля, 9 уроков
• ~2 часа обучения
• 3 проверки знаний

[Утвердить ✓] [Изменить 📝] [Отменить ✗]
```

**Modification Options:**
```
Что хотите изменить?

[Добавить модуль] [Удалить модуль] [Переименовать]
[Описать свое изменение...]
[Назад к структуре]
```

### Environment Variables (if needed)
```bash
# Structure guidance limits
SCORM_MAX_GUIDANCE_LENGTH=2000      # Max chars for user guidance
SCORM_MAX_STRUCTURE_ITERATIONS=3   # Max modification rounds
SCORM_STRUCTURE_TIMEOUT=60         # Seconds before "still working" message
```

</specifics>

<deferred>
## Deferred Ideas

### Reviewed Todos (not folded)
None — discussion stayed within phase scope.

### Future Phase Ideas
- **Phase 5 (Integration)**: End-to-end test with structure guidance workflow
- **v2 enhancement**: Visual structure editor with drag-and-drop
- **v2 enhancement**: Save user structure templates for reuse
- **v2 enhancement**: Collaborative structure editing (multiple reviewers)

</deferred>

---

*Phase: 04-user-guidance-integration*
*Context gathered: 2026-03-31*
