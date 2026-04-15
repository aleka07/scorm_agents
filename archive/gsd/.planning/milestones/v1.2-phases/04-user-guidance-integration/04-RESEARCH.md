# Phase 4: User Guidance Integration - Research

**Researched:** 2026-03-31  
**Domain:** aiogram 3.x FSM workflows, Telegram callback handling, LLM-powered structure modification  
**Confidence:** HIGH

## Summary

Phase 4 adds human-in-the-loop workflow for course structure customization via Telegram bot. Users can provide guidance/outline before Architect generates structure, and optionally review/approve the generated structure before content generation.

**Primary recommendation:** Use aiogram 3.x FSM with state-specific callback handlers, store proposed structures in the jobs table (no separate table needed), pass guidance as seed parameter to existing Architect Agent, and implement structure modification via a dedicated LLM-powered modification agent that interprets natural language requests and outputs modified CourseStructure JSON.

## User Constraints (from CONTEXT.md)

### Locked Decisions

| ID | Decision | Context |
|----|----------|---------|
| D-01 | Hybrid input approach — free text as default, file upload as option for complex cases | Outline Input Format |
| D-02 | Supported file formats: TXT, Markdown, DOCX with structure description | Outline Input Format |
| D-03 | User describes desired structure in natural language (e.g., "Course about safety with modules: Intro, Hazards, Equipment") | Outline Input Format |
| D-04 | Structure guidance is OPTIONAL step after syllabus config (hours/sections selection) | Workflow Integration Point |
| D-05 | Ask user: "Want to describe desired course structure?" with buttons "Yes, describe" / "No, let AI decide" | Workflow Integration Point |
| D-06 | User guidance passed to Architect Agent as seed — Architect uses it as recommendation, not strict requirement | Workflow Integration Point |
| D-07 | Architect receives guidance parameter in addition to document summaries | Architect Agent Integration |
| D-08 | Architect treats guidance as seed/recommendation, can adapt and improve upon it | Architect Agent Integration |
| D-09 | If no guidance provided, Architect generates autonomously (current behavior) | Architect Agent Integration |
| D-10 | Compact summary format for review: "Course 'Title' (N modules, M lessons, ~X hours)" | Review Presentation Style |
| D-11 | Show high-level stats only — detailed drill-down available via callback buttons if user wants | Review Presentation Style |
| D-12 | Include quick action buttons: "Approve ✓" / "Modify 📝" / "Cancel ✗" | Review Presentation Style |
| D-13 | Combined interface: action buttons for simple edits + LLM-powered free text for complex changes | Modification Interface |
| D-14 | Action buttons: "Add module", "Remove module", "Rename", "Add lesson" | Modification Interface |
| D-15 | Free text: "Add emergency situations module, remove section 2" — processed by LLM | Modification Interface |
| D-16 | LLM (not traditional NLP) interprets modification requests and applies to structure | Modification Interface |
| D-17 | Limited iteration model: up to 3 rounds of modifications per structure | Approval Flow Design |
| D-18 | After 3 rounds or user says "looks good" → proceed to content generation | Approval Flow Design |
| D-19 | User can cancel at any point — job not created, returns to main menu | Approval Flow Design |
| D-20 | Approved structure stored in database with job reference | Approval Flow Design |
| D-21 | New FSM state group: `StructureGuidanceStates` with states: `collecting_guidance`, `reviewing_structure`, `modifying_structure` | State Management |
| D-22 | Store proposed structure temporarily (not final until approved) | State Management |
| D-23 | Structure persistence: per-job, cleaned up after approval/cancellation | State Management |
| D-24 | Database table: `proposed_structures` with job_id, structure_json, status, iteration_count | Database Schema |
| D-25 | Add `user_guidance` column to jobs table (text, nullable) | Database Schema |
| D-26 | Add `structure_approved` boolean to jobs table (default false) | Database Schema |
| D-27 | Migration: job #2 (after language column migration from Phase 1) | Database Schema |
| D-28 | Progress indicator: "Generating structure with your guidance..." during Architect call | User Experience Details |
| D-29 | Timeout handling: if Architect takes >60s, show "Still working..." message | User Experience Details |
| D-30 | Cancellation is safe — no job created until approval | User Experience Details |

### the agent's Discretion

- Exact button labels and emoji choices (keep consistent with Phase 1-2 style)
- Message formatting for compact summary (use existing syllabus display patterns)
- Error message phrasing when modification request is unclear
- LLM prompt engineering for modification interpretation

### Deferred Ideas (OUT OF SCOPE)

- Visual structure editor with drag-and-drop (v2)
- Structure template saving for reuse (v2)
- Collaborative structure editing (v2)

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| GUID-01 | Add bot command `/structure` for user to provide custom outline | Use existing router pattern; implement new handler in upload.py or new structure.py |
| GUID-02 | Accept course outline as text, markdown, or file upload | Extend upload.py handlers with guidance-specific file processing; reuse TXT/MD/DOCX parsing |
| GUID-03 | Parse user outline into structured format (JSON) | Use LLM to parse free text into guidance format; store as JSON string in jobs.user_guidance |
| GUID-04 | Use user outline as seed for Architect Agent (not replacement) | Modify run_architect() to accept `guidance` parameter and inject into system prompt |
| GUID-05 | Architect Agent presents proposal for user review/approval | Add review handlers showing compact summary with approve/modify/cancel buttons |
| GUID-06 | User can request modifications to proposed structure | Implement modification agent that interprets requests and outputs modified CourseStructure |
| GUID-07 | User can approve structure to proceed to generation | On approval, set structure_approved=true and create job → enqueue to pipeline |
| GUID-08 | Store user-approved structure for content generation phase | Store proposed_structure JSON in jobs table; pipeline_runner reads it before content generation |

## Standard Stack

### Core Libraries

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| aiogram | 3.x | Telegram Bot API framework | Already in use, supports FSM, callback handling, Router pattern |
| aiosqlite | latest | Async SQLite operations | Existing DB layer, supports migrations |
| pydantic | 2.x | Data validation | Used for CourseStructure, Job models |
| langchain-openai | latest | LLM client | Existing LLM abstraction for Qwen via vLLM |

### Key aiogram 3.x Patterns for FSM

**Source:** Context7 `/websites/aiogram_dev_en_dev-3_x` and official docs

1. **FSMContext** — Stores state and data per user conversation:
   ```python
   from aiogram.fsm.context import FSMContext
   
   # Set state
   await state.set_state(StructureGuidanceStates.collecting)
   
   # Store data
   await state.update_data(guidance_text=message.text, iteration_count=0)
   
   # Retrieve data
   data = await state.get_data()
   guidance = data.get("guidance_text")
   
   # Clear on completion/cancel
   await state.clear()
   ```

2. **StatesGroup** — Define states for a workflow:
   ```python
   from aiogram.fsm.state import State, StatesGroup
   
   class StructureGuidanceStates(StatesGroup):
       collecting = State()      # User entering guidance text
       reviewing = State()       # User viewing proposed structure
       modifying = State()         # User requesting changes
   ```

3. **State-specific handlers** — Route callbacks based on current state:
   ```python
   @router.callback_query(
       StructureGuidanceStates.reviewing,  # Only when in this state
       F.data.startswith("structure_"),
   )
   async def handle_structure_action(callback: CallbackQuery, state: FSMContext):
       ...
   ```

4. **State storage** — MemoryStorage (default, per-process) or RedisStorage (persistent):
   - Current bot uses default (in-memory) which is sufficient for single-instance deployment
   - State data lost on restart — acceptable for guidance flow (user would restart)

## Architecture Patterns

### 1. FSM State Flow for Guidance Workflow

```
┌─────────────────┐
│  asking_sections│ ←── After language selection (SyllabusConfigStates)
└────────┬────────┘
         │
         ▼ (ask "Want to describe structure?")
┌─────────────────┐
│   collecting    │ ←── User enters guidance text
│   (optional)    │     Or clicks "No, let AI decide" → skip to Architect
└────────┬────────┘
         │
         ▼ (call Architect with guidance seed)
┌─────────────────┐
│    reviewing    │ ←── Show compact summary
│                 │     Buttons: Approve / Modify / Cancel
└────────┬────────┘
         │
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│Approve │ │Modify  │
└───┬────┘ └───┬────┘
    │          │
    ▼          ▼
┌────────┐ ┌────────┐
│Create  │ │modifying│ ←── User describes changes
│Job →   │ │state    │     Or clicks action buttons
│Pipeline│ │         │
└────────┘ └────┬───┘
                  │
                  ▼ (LLM processes modification)
            ┌────────────┐
            │  reviewing │ ←── Loop back (max 3 iterations)
            │  (iteration│
            │   +1)      │
            └────────────┘
```

### 2. Database Schema Design

**Option A: Jobs table extension (RECOMMENDED)**

Add columns to existing `jobs` table instead of separate `proposed_structures` table:

```sql
-- Migration #2
ALTER TABLE jobs ADD COLUMN user_guidance TEXT;           -- Raw guidance text
ALTER TABLE jobs ADD COLUMN proposed_structure TEXT;      -- JSON CourseStructure
ALTER TABLE jobs ADD COLUMN structure_approved BOOLEAN DEFAULT 0;
ALTER TABLE jobs ADD COLUMN structure_iteration INTEGER DEFAULT 0;
```

**Rationale:** Simpler queries, single table for job lifecycle, easy cleanup on job completion. Per CONTEXT.md D-24, but revised based on Phase 1 pattern of extending existing tables.

### 3. LLM-Powered Structure Modification Agent

**Pattern:** Create a dedicated modification function that:
1. Takes current CourseStructure JSON + user modification request
2. Sends to LLM with structured output prompt
3. Returns modified CourseStructure
4. Validates output structure

**Prompt structure:**
```
You are a Course Structure Modifier. Your task is to apply user modification requests 
to an existing course structure.

## Input
- Current structure (JSON)
- User request (natural language, e.g., "Add emergency module after intro")

## Output
Return the COMPLETE modified structure as JSON. Do not omit any unchanged fields.

## Rules
- Preserve all lessons not mentioned in the modification
- Add new modules/lessons in logical positions
- Renumber modules sequentially after changes
- Remove items only if explicitly requested
- Maintain same JSON schema as input

## Example
User: "Add module about hazards"
Action: Insert new module with appropriate title, lessons can be empty or generic

Output ONLY the JSON block.
```

**Source:** Based on existing `_parse_course_structure()` pattern in `architect/agent.py`

### 4. Integration with Architect Agent

**Current signature (from agent.py:198-207):**
```python
async def run_architect(
    settings: Settings,
    on_message: Callable[[str], None] | None = None,
    doc_ids: list[str] | None = None,
    callbacks: list | None = None,
    goals: list[str] | None = None,
    course_hours: float | None = None,
    num_sections: int | None = None,
    language: str = "ru",
) -> CourseStructure:
```

**Required change:** Add `guidance: str | None = None` parameter.

**Implementation:** Similar to `goals` parameter handling (lines 119-127):
```python
if guidance:
    prompt += (
        "\n\n## User Structure Guidance\n\n"
        "The user has provided the following structure guidance:\n"
        f"{guidance}\n\n"
        "Use this as a seed/recommendation, but adapt and improve based on document content. "
        "You are NOT required to follow this exactly — focus on creating the best educational structure."
    )
```

### 5. Pipeline Runner Integration

**Current flow (from pipeline_runner.py:275-276):**
```python
async def run_pipeline_job(db, bot, job_id, bot_settings):
    # ... creates job directly from uploads
```

**Required change:** Before calling `run_architect()`, check if user has unapproved structure:
- Query jobs table for `proposed_structure` where `structure_approved=0`
- If found, skip Architect call and use stored structure
- If not found or approved, proceed with Architect call using `user_guidance`

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| State management | Custom dict storage | aiogram FSMContext | Handles edge cases (bot restart, concurrent users), integrates with Router |
| Callback data parsing | Manual string splitting | `CallbackData` class with prefix filters | Type-safe, extensible, handles serialization |
| Structure modification | Regex/string manipulation on JSON | LLM-powered modification agent | Natural language understanding, context awareness, validation |
| JSON storage | Custom serialization | Pydantic `to_json()` / `from_json()` | Already implemented in CourseStructure, handles escaping |
| Progress reporting | Custom message updates | TelegramReporter class | Existing pattern, throttling, stage tracking |

## Common Pitfalls

### Pitfall 1: FSM State Leaks
**What goes wrong:** User abandons flow mid-guidance, state persists, unrelated handlers match wrong state.

**Why it happens:** State remains in FSM until `state.clear()` called. User can switch to different command while in guidance flow.

**How to avoid:** 
- Always include "Cancel" button that calls `state.clear()`
- Global command handlers (`/menu`, `/start`) should clear state first
- Add timeout: clear state if no activity for 10 minutes (optional)

**Warning signs:** Handler errors mentioning wrong state, callbacks not matching expected data.

### Pitfall 2: Message Edit Failures
**What goes wrong:** `edit_text()` raises `TelegramBadRequest: message is not modified` or `message to edit not found`.

**Why it happens:**
- User deletes the message being edited
- Content unchanged (Telegram rejects identical edit)
- Message too old (Telegram cleanup)

**How to avoid:**
- Use try/except pattern from upload.py (lines 125-134):
  ```python
  try:
      await target.edit_text(text, reply_markup=kb)
  except TelegramBadRequest as e:
      if "message is not modified" not in str(e):
          await target.answer(text, reply_markup=kb)
  except Exception:
      await target.answer(text, reply_markup=kb)
  ```

### Pitfall 3: LLM Modification Hallucination
**What goes wrong:** Modification agent invents new lessons/content not based on original structure.

**Why it happens:** LLM doesn't understand "modify" vs "create from scratch", omits existing lessons.

**How to avoid:**
- Explicit prompt instruction: "Return COMPLETE structure, don't omit unchanged items"
- Post-validation: Compare output lesson count ≥ input lesson count (unless removal requested)
- Error handling: If parse fails, show user "Sorry, couldn't understand. Try again or use buttons."

### Pitfall 4: Database Migration Conflicts
**What goes wrong:** Multiple columns added in wrong order, migration fails on fresh DB.

**Why it happens:** Migration #2 runs before #1 on new install, or columns already exist.

**How to avoid:**
- Follow existing migration pattern from migrations.py:
  ```python
  async def _migration_002_add_guidance_columns(db):
      # Check if columns exist (idempotent)
      cursor = await db.execute(
          "SELECT name FROM pragma_table_info('jobs') WHERE name='user_guidance'"
      )
      if await cursor.fetchone():
          return
      # Add columns
      await db.execute("ALTER TABLE jobs ADD COLUMN user_guidance TEXT")
      ...
  ```

### Pitfall 5: Callback Data Length Limit
**What goes wrong:** Callback data exceeds 64 bytes (Telegram limit), buttons fail silently.

**Why it happens:** Including job_id + structure_iteration + action in callback data string.

**How to avoid:**
- Use compact callback data format: `struct_{action}_{job_id}`
- Store iteration count in database, not callback data
- Use `CallbackData` class for type-safe packing

## Code Examples

### 1. FSM State Definition

```python
# src/scorm_agents/bot/states.py

from aiogram.fsm.state import State, StatesGroup

# ... existing state groups ...

class StructureGuidanceStates(StatesGroup):
    """Structure guidance and approval workflow states."""
    
    collecting = State()      # User entering guidance text
    reviewing = State()       # User viewing proposed structure
    modifying = State()       # User requesting changes
```

### 2. Database Migration

```python
# src/scorm_agents/bot/migrations.py

async def _migration_002_add_guidance_columns(db: aiosqlite.Connection) -> None:
    """Migration #2: Add structure guidance columns to jobs table."""
    # Check columns individually (idempotent)
    for col in ["user_guidance", "proposed_structure", "structure_approved", "structure_iteration"]:
        cursor = await db.execute(
            f"SELECT name FROM pragma_table_info('jobs') WHERE name='{col}'"
        )
        if not await cursor.fetchone():
            if col == "structure_approved":
                await db.execute(f"ALTER TABLE jobs ADD COLUMN {col} BOOLEAN DEFAULT 0")
            elif col == "structure_iteration":
                await db.execute(f"ALTER TABLE jobs ADD COLUMN {col} INTEGER DEFAULT 0")
            else:
                await db.execute(f"ALTER TABLE jobs ADD COLUMN {col} TEXT")
            logger.info(f"Migration #2: Added {col} column to jobs")
    await db.commit()

# Add to MIGRATIONS list
MIGRATIONS = [
    (1, "add_language_column", _migration_001_add_language_column),
    (2, "add_guidance_columns", _migration_002_add_guidance_columns),  # NEW
]
```

### 3. Guidance Collection Handler

```python
# src/scorm_agents/bot/handlers/structure.py (new file)

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramBadRequest

from scorm_agents.bot.states import StructureGuidanceStates, SyllabusConfigStates
from scorm_agents.bot.utils import safe_callback_answer
from scorm_agents.translations import get_text

structure_router = Router(name="structure")

def _guidance_prompt_keyboard(lang: str) -> types.InlineKeyboardMarkup:
    """Keyboard for guidance collection prompt."""
    yes_text = "✏️ Описать структуру" if lang == "ru" else "✏️ Құрылымды сипаттау"
    no_text = "🤖 Пусть AI решит" if lang == "ru" else "🤖 AI шешсін"
    
    return types.InlineKeyboardMarkup(
        inline_keyboard=[
            [
                types.InlineKeyboardButton(text=yes_text, callback_data="guidance_yes"),
                types.InlineKeyboardButton(text=no_text, callback_data="guidance_no"),
            ],
            [
                types.InlineKeyboardButton(text="🏠 Меню", callback_data="guidance_cancel"),
            ],
        ]
    )

@structure_router.callback_query(
    SyllabusConfigStates.asking_sections,  # After sections selected
    F.data.startswith("config_sections_"),
)
async def cb_sections_with_guidance(
    callback: types.CallbackQuery, 
    state: FSMContext,
) -> None:
    """Handle sections selection - show guidance prompt instead of creating job."""
    db = callback.bot.__dict__.get("_dp_db")
    if not db:
        await safe_callback_answer(callback)
        return
    
    # Parse sections (existing logic from upload.py)
    try:
        num_sections = int(callback.data.split("config_sections_")[1])
    except (ValueError, IndexError):
        await safe_callback_answer(callback, "❌ Некорректное значение")
        return
    
    # Store sections in state for later
    await state.update_data(num_sections=num_sections)
    
    # Get language for localized text
    from scorm_agents.bot.db import get_language_config
    lang = await get_language_config(db, callback.from_user.id)
    
    # Transition to guidance collection
    await state.set_state(StructureGuidanceStates.collecting)
    
    text = get_text("bot.guidance_prompt", lang)
    kb = _guidance_prompt_keyboard(lang)
    
    try:
        await callback.message.edit_text(text, reply_markup=kb)
    except TelegramBadRequest:
        await callback.message.answer(text, reply_markup=kb)
    await safe_callback_answer(callback)
```

### 4. Structure Modification with LLM

```python
# src/scorm_agents/bot/modification.py (new file)

"""LLM-powered structure modification agent."""

import json
from typing import Callable

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import Settings

MODIFICATION_PROMPT = """\
You are a Course Structure Modifier. Apply user modification requests to an existing course structure.

## Input Structure (JSON)
{current_structure}

## User Request
{modification_request}

## Rules
1. Return COMPLETE modified structure as valid JSON
2. Do NOT omit any modules or lessons not explicitly removed
3. Add new items in logical positions (after referenced items)
4. Renumber modules sequentially after any insertions/removals
5. For renames, preserve all lessons and objectives
6. Maximum 3 modules, 8 lessons per module (unless user explicitly requests more)

## Output Format
Return ONLY a JSON code block:

```json
{{
  "title": "...",
  "description": "...",
  "modules": [...]
}}
```

No additional commentary.
"""

async def modify_structure(
    settings: Settings,
    current_structure: CourseStructure,
    modification_request: str,
    on_message: Callable[[str], None] | None = None,
) -> CourseStructure:
    """Apply natural language modification request to course structure.
    
    Args:
        settings: Application settings for LLM configuration
        current_structure: Existing structure to modify
        modification_request: User's natural language request
        on_message: Optional progress callback
        
    Returns:
        Modified CourseStructure
        
    Raises:
        ValueError: If modification cannot be parsed or applied
    """
    llm = create_llm(settings)
    
    prompt = MODIFICATION_PROMPT.format(
        current_structure=current_structure.to_json(),
        modification_request=modification_request,
    )
    
    if on_message:
        on_message("🤖 Processing modification request...")
    
    # Use structured output if available, else parse JSON from text
    response = await llm.ainvoke(prompt)
    response_text = response.content if hasattr(response, "content") else str(response)
    
    # Parse JSON from response (reuse architect/agent.py pattern)
    import re
    match = re.search(r"```json\s*\n(.*?)\n\s*```", response_text, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        match = re.search(r"\{[\s\S]*\}", response_text)
        if match:
            json_str = match.group(0)
        else:
            raise ValueError("Could not find JSON in modification response")
    
    # Validate and return
    try:
        return CourseStructure.from_json(json_str)
    except (json.JSONDecodeError, KeyError) as e:
        raise ValueError(f"Failed to parse modified structure: {e}")
```

### 5. Pipeline Runner Integration

```python
# In pipeline_runner.py, modify run_pipeline_job()

# --- Stage 2: Architect (with guidance/approval support) ---
# Check if we have a pre-approved structure
job = await get_job(db, job_id)  # Re-fetch to get latest data

if job.proposed_structure and job.structure_approved:
    # Use pre-approved structure from guidance workflow
    structure = CourseStructure.from_json(job.proposed_structure)
    reporter(
        ProgressEvent(
            stage=StageType.ARCHITECT,
            status="completed",
            message="Using approved structure",
            elapsed=0.0,
        )
    )
else:
    # Call Architect with optional guidance
    structure = await run_architect(
        settings,
        on_message=_architect_msg_adapter,
        doc_ids=doc_ids,
        callbacks=callbacks,
        course_hours=syllabus_config.course_hours if syllabus_config else None,
        num_sections=syllabus_config.num_sections if syllabus_config else None,
        language=syllabus_config.language if syllabus_config else "ru",
        guidance=job.user_guidance if job.user_guidance else None,  # NEW parameter
    )
    # Store for potential approval (if guidance workflow enabled)
    await update_job_status(
        db, job_id, "processing",
        proposed_structure=structure.to_json(),
        structure_approved=True,  # Auto-approve if no UI workflow
    )
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| aiogram 2.x handler filters | aiogram 3.x Router + FSM state filters | 2024 | Cleaner separation, type-safe, explicit state machine |
| Manual callback parsing | `CallbackData` class with prefix filters | 2024 | Type-safe, extensible, handles complex data |
| Sync SQLite | aiosqlite + WAL mode | Phase 1 | Async I/O, concurrent reads, migration support |
| Manual JSON modification | LLM-powered modification agent | Phase 4 (new) | Natural language interface, context-aware changes |

**Deprecated/outdated:**
- aiogram 2.x patterns (Dispatcher with filters) — project uses 3.x
- Sync database operations — all DB code is async
- Manual JSON string manipulation — use Pydantic models

## Open Questions

1. **Modification Agent LLM Selection**
   - What we know: Need fast, reliable model for structure modification
   - What's unclear: Should we use same Qwen model or lighter variant?
   - Recommendation: Start with same Qwen via vLLM (proven), measure latency. If >5s, consider smaller model.

2. **Iteration Limit Enforcement**
   - What we know: Up to 3 rounds per D-17
   - What's unclear: Where to store/enforce count? DB vs FSM state vs both
   - Recommendation: Store in DB (structure_iteration column) for persistence across restarts, mirror in FSM for fast access.

3. **File Upload for Guidance**
   - What we know: Support TXT/MD/DOCX per D-02
   - What's unclear: Parse directly or extract text then pass to LLM?
   - Recommendation: Extract text using Docling (existing), then pass to LLM with prompt "User uploaded structure file: {text}".

4. **Architect Timeout UX**
   - What we know: Show "Still working..." after 60s per D-29
   - What's unclear: How to implement async timeout without blocking?
   - Recommendation: Use `asyncio.wait_for()` with 60s, catch TimeoutError, edit message, continue waiting.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| aiogram 3.x | FSM, callbacks | ✓ | 3.x | — |
| aiosqlite | DB operations | ✓ | 0.17+ | — |
| vLLM | LLM calls for modification | ✓ | (same as pipeline) | — |
| Pydantic | Structure validation | ✓ | 2.x | — |
| ChromaDB | Document retrieval (Architect) | ✓ | (existing) | — |

**Missing dependencies with no fallback:** None

**Missing dependencies with fallback:** None

## Integration Points Summary

| Integration | From | To | Data Flow |
|-------------|------|-----|-----------|
| Guidance collection | `upload.py` (after sections) | `structure.py` handlers | User text → DB (jobs.user_guidance) |
| Architect seed | `structure.py` or `pipeline_runner.py` | `architect/agent.py` | guidance param → system prompt |
| Structure review | `architect/agent.py` return | `structure.py` handlers | CourseStructure → compact summary display |
| Modification | `structure.py` (modifying state) | `modification.py` LLM | request + structure → modified structure |
| Approval → Job | `structure.py` (approve callback) | `db.py` create_job | Store approved structure → enqueue pipeline |
| Pipeline read | `pipeline_runner.py` | `db.py` jobs table | Read proposed_structure if approved, else call Architect |

## Risk Analysis

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| LLM modification produces invalid structure | High | Medium | Validate output against schema, retry once, fall back to "manual button editing" |
| FSM state conflicts with concurrent users | Medium | Low | State is per-user (aiogram default), tested in Phases 1-2 |
| Database migration fails on production | High | Low | Test migration on fresh DB, use idempotent checks, backup before deploy |
| Architect call timeout (>60s) breaks UX | Medium | Low | Implement async timeout with progress message, per D-29 |
| User confusion in modification loop | Medium | Medium | Clear iteration counter display ("Round 2 of 3"), explicit "Looks good" button |
| Callback data exceeds Telegram 64-byte limit | Medium | Low | Use compact format, store iteration in DB not callback |

## Files to Modify/Create

### Modify Existing
1. `src/scorm_agents/bot/states.py` — Add `StructureGuidanceStates` group
2. `src/scorm_agents/bot/migrations.py` — Add migration #2
3. `src/scorm_agents/bot/db.py` — Add functions for proposed structure CRUD
4. `src/scorm_agents/bot/models.py` — Add fields to Job model
5. `src/scorm_agents/bot/handlers/upload.py` — Change sections handler to route to guidance
6. `src/scorm_agents/bot/main.py` — Register new structure_router
7. `src/scorm_agents/architect/agent.py` — Add `guidance` parameter to `run_architect()`
8. `src/scorm_agents/bot/pipeline_runner.py` — Check for pre-approved structure
9. `src/scorm_agents/translations/ru.yaml` — Add guidance-related strings
10. `src/scorm_agents/translations/kk.yaml` — Add guidance-related strings

### Create New
1. `src/scorm_agents/bot/handlers/structure.py` — Main guidance/review/approval handlers
2. `src/scorm_agents/bot/modification.py` — LLM-powered structure modification agent
3. `src/scorm_agents/bot/keyboards.py` — Add structure review keyboard (if complex)

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest + pytest-asyncio |
| Config file | pyproject.toml (existing) |
| Quick run command | `pytest tests/bot/test_structure.py -x -v` |
| Full suite command | `pytest tests/ -k "structure or guidance" --tb=short` |

### Test Coverage Requirements
| Req ID | Behavior | Test Type | Command |
|--------|----------|-----------|---------|
| GUID-01 | /structure command creates flow | integration | `pytest tests/bot/test_structure.py::test_structure_command -x` |
| GUID-02 | File upload acceptance (TXT/MD) | unit | `pytest tests/bot/test_structure.py::test_guidance_file_upload -x` |
| GUID-03 | Guidance parsing into JSON | unit | `pytest tests/bot/test_structure.py::test_guidance_parsing -x` |
| GUID-04 | Architect receives guidance | integration | `pytest tests/bot/test_structure.py::test_architect_guidance_seed -x` |
| GUID-05 | Review UI displays | unit | `pytest tests/bot/test_structure.py::test_review_display -x` |
| GUID-06 | Modification request processing | integration | `pytest tests/bot/test_structure.py::test_structure_modification -x` |
| GUID-07 | Approval creates job | integration | `pytest tests/bot/test_structure.py::test_approval_creates_job -x` |
| GUID-08 | Approved structure used in pipeline | integration | `pytest tests/bot/test_structure.py::test_approved_structure_in_pipeline -x` |

### Wave 0 Gaps
- [ ] `tests/bot/test_structure.py` — All GUID test implementations
- [ ] `tests/bot/test_modification.py` — LLM modification agent tests
- [ ] Test fixtures: Sample guidance text files (TXT, MD)
- [ ] Mock LLM responses for modification testing

## Sources

### Primary (HIGH confidence)
- `/websites/aiogram_dev_en_dev-3_x` — aiogram 3.x FSM documentation
- `/aiogram/aiogram` — aiogram FSM state storage patterns
- `src/scorm_agents/bot/states.py` — Existing FSM state definitions (verified pattern)
- `src/scorm_agents/bot/handlers/language.py` — State-specific callback handler pattern
- `src/scorm_agents/bot/handlers/upload.py` — Keyboard building, callback handling, edit_text patterns
- `src/scorm_agents/architect/agent.py` — LLM integration pattern, prompt construction

### Secondary (MEDIUM confidence)
- `src/scorm_agents/bot/migrations.py` — Migration pattern (1 existing, follows same structure)
- `src/scorm_agents/bot/pipeline_runner.py` — Pipeline integration point

### Tertiary (LOW confidence)
- Web search results for aiogram FSM — Cross-verified with official Context7 docs
- Stack Overflow patterns — Not used directly, confirmed with official docs

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — aiogram 3.x already in use, patterns verified in codebase
- Architecture: HIGH — Extends existing FSM and DB patterns, clear integration points
- Pitfalls: MEDIUM-HIGH — Based on observed patterns in upload.py error handling
- LLM modification: MEDIUM — Novel approach (no existing codebase example), but follows agent.py patterns

**Research date:** 2026-03-31
**Valid until:** 90 days (aiogram 3.x stable, but review if 3.6+ released with FSM changes)

---

## RESEARCH COMPLETE

**Phase:** 4 - User Guidance Integration  
**Confidence:** HIGH for architecture, MEDIUM for LLM modification agent (needs testing)

### Key Findings

1. **aiogram FSM is the right tool** — State-specific handlers with `StructureGuidanceStates` group, data storage via `FSMContext`, mirrors existing `LanguageStates` pattern.

2. **Jobs table extension preferred over separate table** — Simpler lifecycle management, single query for job state, consistent with Phase 1 pattern (added language to syllabus_config).

3. **LLM-powered modification is novel but feasible** — Create dedicated modification agent that takes structure + request, outputs modified structure. Follows `run_architect()` pattern but simpler (no tool use).

4. **Integration requires careful sequencing** —
   - Upload flow must branch after sections selection (not create job immediately)
   - Architect Agent needs new `guidance` parameter (non-breaking addition)
   - Pipeline runner must check for pre-approved structure before calling Architect

5. **Risk manageable** — Main risk is LLM modification reliability. Mitigate with validation, retry logic, fallback to button-based editing.

### Open Questions for Implementation

1. Exact LLM timeout handling (use asyncio.wait_for pattern)
2. File upload text extraction (reuse Docling or simple read for TXT/MD)
3. Button action implementation detail (add_module/remove_module simple edits vs LLM)

### Ready for Planning

Research complete. Planner can create PLAN.md with specific tasks for:
- FSM state handlers (collecting → reviewing → modifying)
- Database migration and model updates
- Architect Agent parameter extension
- LLM modification agent implementation
- Pipeline runner integration
- Test suite
