---
phase: 4
plan: 2
wave: 1
---

# Plan 4.2: Writer Query Augmentation

## Objective
Modify the Writer Agent to accept `relevant_headings` from the Lesson schema and inject them into the query generation prompt. When headings are present, the LLM generates queries biased toward those document sections via semantic similarity (ADR-047 — soft augmentation). When absent, behavior is unchanged (ADR-048 — silent fallback).

## Context
- .gsd/SPEC.md
- .gsd/phases/4/RESEARCH.md
- src/scorm_agents/writer/agent.py
- src/scorm_agents/architect/schema.py

## Tasks

<task type="auto">
  <name>Add relevant_headings parameter to _generate_queries</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    Update `_generate_queries()` signature (line 27) to accept an optional parameter:
    ```python
    async def _generate_queries(
        settings: Settings,
        lesson_title: str,
        objectives: list[str],
        module_title: str,
        course_title: str,
        relevant_headings: list[str] | None = None,
        callbacks: list | None = None,
    ) -> list[str]:
    ```
    
    AFTER the objectives_text line (line 33), add heading injection:
    ```python
    headings_hint = ""
    if relevant_headings:
        headings_text = "\n".join(f"- {h}" for h in relevant_headings)
        headings_hint = f"\n\nFocus your queries on content from these document sections:\n{headings_text}\nInclude section/chapter names in your queries to improve retrieval precision."
    ```
    
    Append `headings_hint` to the prompt string, BEFORE the "Output ONLY a JSON array" instruction:
    ```python
    prompt = f"""Generate 3 to 5 search queries...
    ...
    Context: This is part of module '{module_title}' in course '{course_title}'.{headings_hint}

    Output ONLY a JSON array..."""
    ```
    
    WHY "Focus" not "ONLY": Per research risk analysis — "Focus on" avoids over-constraining queries, allowing the LLM to still find broader context.
    WHY in prompt not in where clause: ADR-047 — soft augmentation via semantic similarity is more robust than hard metadata filtering with inexact heading names.
  </action>
  <verify>uv run python -c "import inspect; from scorm_agents.writer.agent import _generate_queries; sig = inspect.signature(_generate_queries); assert 'relevant_headings' in sig.parameters; print('OK')"</verify>
  <done>_generate_queries accepts relevant_headings parameter and includes heading text in prompt when provided</done>
</task>

<task type="auto">
  <name>Thread relevant_headings through write_lesson and write_course</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    Update `write_lesson()` signature (line 184-192) to accept:
    ```python
    async def write_lesson(
        settings: Settings,
        lesson_title: str,
        objectives: list[str],
        module_title: str,
        course_title: str,
        doc_ids: list[str] | None = None,
        relevant_headings: list[str] | None = None,
        callbacks: list | None = None,
    ) -> LessonContent:
    ```
    
    Pass `relevant_headings` to `_generate_queries()` call (line 199):
    ```python
    queries = await _generate_queries(
        settings, lesson_title, objectives, module_title, course_title,
        relevant_headings=relevant_headings, callbacks=callbacks,
    )
    ```
    
    Update `write_course()` (line 296-302) to pass lesson headings:
    ```python
    # Resolve per-lesson headings (silent fallback to None)
    lesson_headings = lesson.relevant_headings if lesson.relevant_headings else None
    
    content = await write_lesson(
        settings=settings,
        lesson_title=lesson.title,
        objectives=objectives,
        module_title=module.title,
        course_title=structure.title,
        doc_ids=doc_ids,
        relevant_headings=lesson_headings,
    )
    ```
    
    WHY `if lesson.relevant_headings else None`: Converts empty list to None so _generate_queries fallback logic is clean (just check `if relevant_headings:`).
  </action>
  <verify>uv run python -c "import inspect; from scorm_agents.writer.agent import write_lesson; sig = inspect.signature(write_lesson); assert 'relevant_headings' in sig.parameters; print('OK')"</verify>
  <done>write_lesson and write_course both thread relevant_headings through to _generate_queries</done>
</task>

## Success Criteria
- [ ] `_generate_queries` accepts `relevant_headings` parameter
- [ ] When headings provided, prompt includes "Focus your queries on content from these document sections"
- [ ] When headings absent/empty, prompt is identical to current behavior
- [ ] `write_lesson` accepts and passes `relevant_headings`
- [ ] `write_course` reads `lesson.relevant_headings` and passes to `write_lesson`
- [ ] Existing tests still pass (`uv run pytest tests/ -x -q`)
