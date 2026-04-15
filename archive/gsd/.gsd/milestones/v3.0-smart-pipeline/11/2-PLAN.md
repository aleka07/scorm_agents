---
phase: 11
plan: 2
wave: 1
---

# Plan 11.2: Architect Constraints + Progressive Syllabus Display

## Objective
Wire the user's course_hours and num_sections into the Architect Agent's system prompt so it generates a structure matching the user's constraints. After the architect generates the `CourseStructure`, display it progressively in Telegram (compact view first, expandable per module) per ADR-022 before continuing to content generation. No approval gate per ADR-024.

## Context
- .gsd/DECISIONS.md (ADR-021 through ADR-024)
- src/scorm_agents/architect/agent.py
- src/scorm_agents/bot/pipeline_runner.py
- src/scorm_agents/architect/schema.py

## Tasks

<task type="auto">
  <name>Add course_hours + num_sections to architect system prompt</name>
  <files>
    src/scorm_agents/architect/agent.py
  </files>
  <action>
    1. Add `course_hours` and `num_sections` parameters to `run_architect()`:
       ```python
       async def run_architect(
           settings: Settings,
           on_message: Callable[[str], None] | None = None,
           doc_ids: list[str] | None = None,
           callbacks: list | None = None,
           goals: list[str] | None = None,
           course_hours: float | None = None,
           num_sections: int | None = None,
       ) -> CourseStructure:
       ```
    
    2. Add `course_hours` and `num_sections` to `build_system_prompt()`:
       ```python
       def build_system_prompt(
           goals: list[str] | None = None,
           course_hours: float | None = None,
           num_sections: int | None = None,
       ) -> str:
       ```
    
    3. When either parameter is provided, append a constraints section to the system prompt:
       ```
       ## Course Constraints
       
       The user has specified the following constraints for this course:
       - Target course duration: {course_hours} hours
       - Number of modules/sections: {num_sections}
       
       You MUST structure the course to have EXACTLY {num_sections} modules.
       Distribute lessons across modules so the total course duration is approximately {course_hours} hours.
       Assume each lesson takes approximately 10-15 minutes of study time.
       ```
    
    4. Pass the params through in `run_architect()`:
       ```python
       prompt = build_system_prompt(goals, course_hours=course_hours, num_sections=num_sections)
       ```
    
    - Keep backward compatibility: if neither param is set, prompt is unchanged
    - Do NOT change the existing `goals` handling
  </action>
  <verify>uv run python -c "from scorm_agents.architect.agent import build_system_prompt; p = build_system_prompt(course_hours=4.0, num_sections=5); assert 'EXACTLY 5 modules' in p; print('OK')"</verify>
  <done>Architect generates structures matching user's hour/section constraints.</done>
</task>

<task type="auto">
  <name>Progressive syllabus display in Telegram after architect</name>
  <files>
    src/scorm_agents/bot/pipeline_runner.py
  </files>
  <action>
    1. After the architect generates `structure` (after retry loop, ~line 328), add syllabus display:
       
       a. Build a compact syllabus message:
       ```python
       def _build_syllabus_compact(structure: CourseStructure) -> str:
           """Build compact syllabus view: module titles + lesson counts."""
           lines = [f"📋 <b>Структура курса: {structure.title}</b>\n"]
           if structure.description:
               lines.append(f"<i>{structure.description}</i>\n")
           for i, mod in enumerate(structure.modules, 1):
               lesson_count = len(mod.lessons)
               word = _pluralize_lessons(lesson_count)
               lines.append(f"📕 <b>Модуль {i}:</b> {mod.title} ({lesson_count} {word})")
           lines.append(f"\n📊 Всего: {sum(len(m.lessons) for m in structure.modules)} уроков")
           return "\n".join(lines)
       ```
       
       b. Helper for Russian pluralization:
       ```python
       def _pluralize_lessons(n: int) -> str:
           if 11 <= n % 100 <= 14:
               return "уроков"
           last = n % 10
           if last == 1:
               return "урок"
           if 2 <= last <= 4:
               return "урока"
           return "уроков"
       ```
       
       c. Build a detailed view function for individual modules (for "Show details" drill-down):
       ```python
       def _build_module_detail(mod: Module, index: int) -> str:
           """Build detailed view for one module."""
           lines = [f"📕 <b>Модуль {index}: {mod.title}</b>\n"]
           for j, lesson in enumerate(mod.lessons, 1):
               lines.append(f"  📝 {j}. {lesson.title}")
               for obj in lesson.objectives:
                   lines.append(f"      • {obj.text}")
           return "\n".join(lines)
       ```
    
    2. In `run_pipeline_job`, after architect success (line ~335), send the compact syllabus message:
       ```python
       syllabus_text = _build_syllabus_compact(structure)
       # Build module detail buttons
       detail_rows = []
       for i, mod in enumerate(structure.modules):
           detail_rows.append([types.InlineKeyboardButton(
               text=f"📕 Модуль {i+1}: {mod.title[:30]}",
               callback_data=f"syllabus_mod_{job_id}_{i}",
           )])
       syllabus_kb = types.InlineKeyboardMarkup(inline_keyboard=detail_rows)
       
       await bot.send_message(
           chat_id=chat_id,
           text=syllabus_text,
           parse_mode="HTML",
           reply_markup=syllabus_kb,
       )
       ```
    
    3. The "syllabus_mod_{job_id}_{i}" callback needs a handler. Add it in upload.py (or a new syllabus.py handler file):
       - Register new router handler for `F.data.startswith("syllabus_mod_")`
       - Parse job_id and module index from callback data
       - Load the `course_structure.json` from `data/output/{user_id}/{job_id}/`
       - Display `_build_module_detail()` with a "◀️ Назад" button that shows the compact view again
       
       IMPORTANT: This is a non-blocking display — the pipeline continues generating content in parallel. The user can browse the structure while content is being generated.
    
    - Do NOT add an approval/edit step (ADR-024)
    - The pipeline continues to content generation immediately after sending the syllabus message
  </action>
  <verify>uv run python -c "from scorm_agents.bot.pipeline_runner import _build_syllabus_compact, _pluralize_lessons; assert _pluralize_lessons(1) == 'урок'; assert _pluralize_lessons(3) == 'урока'; assert _pluralize_lessons(5) == 'уроков'; print('OK')"</verify>
  <done>Syllabus displayed progressively in Telegram after architect. Module details expandable via inline buttons. Pipeline continues without blocking.</done>
</task>

## Success Criteria
- [ ] Architect prompt includes course_hours and num_sections constraints when provided
- [ ] `build_system_prompt()` remains backward-compatible (no constraints = unchanged prompt)
- [ ] Compact syllabus view sent to Telegram after architect completes
- [ ] Module detail buttons show expanded lesson/objective info
- [ ] Pipeline continues to content generation without pausing for approval
- [ ] Russian pluralization correct (1 урок, 2 урока, 5 уроков, 11 уроков)
