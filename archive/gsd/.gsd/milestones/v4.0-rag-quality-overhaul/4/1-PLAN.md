---
phase: 4
plan: 1
wave: 1
---

# Plan 4.1: Schema + Architect Prompt

## Objective
Add `relevant_headings: list[str]` to the `Lesson` dataclass and update the Architect Agent's system prompt JSON example so the LLM learns to populate it. This is the data plumbing that enables Writer-side query augmentation in Plan 4.2.

## Context
- .gsd/SPEC.md
- .gsd/phases/4/RESEARCH.md
- src/scorm_agents/architect/schema.py
- src/scorm_agents/architect/agent.py

## Tasks

<task type="auto">
  <name>Add relevant_headings to Lesson dataclass</name>
  <files>src/scorm_agents/architect/schema.py</files>
  <action>
    Add field to the `Lesson` dataclass (line 20-26):
    ```python
    relevant_headings: list[str] = field(default_factory=list)
    ```
    Add it AFTER `source_doc_ids` to maintain logical ordering.
    
    Update `_from_dict()` (line 106-131) to parse the new field:
    ```python
    relevant_headings=l.get("relevant_headings", []),
    ```
    Add this to the `Lesson()` constructor call alongside `source_doc_ids`.
    
    WHY default_factory=list: Follows ADR-042 pattern (source_doc_ids). Empty list = silent fallback to current behavior.
    WHY NOT required: Backward compatibility — existing YAML configs and Architect outputs without this field must still work.
  </action>
  <verify>uv run python -c "from scorm_agents.architect.schema import Lesson; l = Lesson(title='X'); assert l.relevant_headings == []; print('OK')"</verify>
  <done>Lesson(title='X').relevant_headings == [] AND _from_dict correctly parses {"relevant_headings": ["H1"]} into the field</done>
</task>

<task type="auto">
  <name>Update Architect system prompt JSON example</name>
  <files>src/scorm_agents/architect/agent.py</files>
  <action>
    Update the JSON example in SYSTEM_PROMPT (lines 49-68) to include `relevant_headings`:
    ```json
    {
      "title": "Lesson Title",
      "description": "Brief lesson description",
      "objectives": [
        {"text": "Learner will be able to ..."}
      ],
      "source_doc_ids": ["doc-stem-1"],
      "relevant_headings": ["Chapter 3: Topic Name", "3.2 Subtopic"]
    }
    ```
    
    Add explanatory text after the existing `source_doc_ids` explanation (after line 73):
    ```
    For each lesson, optionally include `relevant_headings` — a list of heading titles \
    from the document TOC that are most relevant to this lesson's topic. These help the \
    Writer Agent focus its search on the right sections. Use headings exactly as they \
    appear in `get_document_toc()` output. If unsure, use an empty array `[]`.
    ```
    
    WHY in the JSON example: The Architect LLM learns available fields from this example only (no structured outputs per ADR-031). This is the established pattern for source_doc_ids.
    WHY "optionally": Follows ADR-048 — silent fallback when absent.
  </action>
  <verify>uv run python -c "from scorm_agents.architect.agent import SYSTEM_PROMPT; assert 'relevant_headings' in SYSTEM_PROMPT; print('OK')"</verify>
  <done>SYSTEM_PROMPT contains "relevant_headings" in both the JSON example and explanatory text</done>
</task>

## Success Criteria
- [ ] `Lesson(title='X').relevant_headings` returns `[]`
- [ ] `CourseStructure._from_dict(...)` correctly parses `relevant_headings` from dict
- [ ] `SYSTEM_PROMPT` contains `relevant_headings` in JSON example and explanation
- [ ] Existing tests still pass (`uv run pytest tests/ -x -q`)
