---
phase: 13
plan: 1
wave: 1
---

# Plan 13.1: Assessment Grounding + Reranker top_n

## Objective
Two independent scope-reduction changes (ADR-032, ADR-033): (1) Remove raw `source_chunks` from the assessment prompt so assessments are grounded 100% in the **generated lesson text** only — no possibility of testing material that wasn't taught, and (2) lower `reranker_top_n` from 20 to 15, reducing Writer LLM context by ~10K tokens while per-lesson doc_id filtering (Plan 13.2) ensures focused results.

## Context
- .gsd/DECISIONS.md (ADR-032: reranker_top_n 20→15, ADR-033: split into independent tasks)
- src/scorm_agents/assessment/agent.py (lines 141-166: source_chunks in prompt)
- src/scorm_agents/config.py (line 43: `reranker_top_n: int = 20`)

## Tasks

<task type="auto">
  <name>Remove source_chunks from assessment prompt</name>
  <files>src/scorm_agents/assessment/agent.py</files>
  <action>
    In `generate_lesson_assessment()` (lines 145-157):
    - REMOVE the `source_text` variable construction (lines 145-147) that joins `source_chunks`
    - REMOVE the `**Source Material**:` section from `user_prompt` (lines 156-157)
    - Keep `**Content**:` section — this is the generated lesson markdown, which IS the grounded material
    - Update system prompt (line 141): replace "lesson content and source material" with "lesson content"
    - Update docstring (line 138): remove "and source chunks"
  </action>
  <verify>
    grep -n "source_chunks\|Source Material\|source material" src/scorm_agents/assessment/agent.py
    # Should return 0 matches in the prompt area (source_chunks is still a field on LessonContent, just unused in assessment)
  </verify>
  <done>Assessment prompt contains only lesson title + content[:8000]. No source_chunks in assessment context.</done>
</task>

<task type="auto">
  <name>Change reranker_top_n default from 20 to 15</name>
  <files>src/scorm_agents/config.py</files>
  <action>
    In `Settings` class (line 43):
    - Change `reranker_top_n: int = 20` → `reranker_top_n: int = 15`
    - Add comment: `# ADR-032: focused context (configurable via SCORM_RERANKER_TOP_N)`
  </action>
  <verify>
    grep "reranker_top_n" src/scorm_agents/config.py
    # Should show: reranker_top_n: int = 15
  </verify>
  <done>Default reranker_top_n is 15. Still overridable via SCORM_RERANKER_TOP_N env var.</done>
</task>

## Success Criteria
- [ ] Assessment prompt does NOT contain source_chunks — only lesson content
- [ ] `reranker_top_n` default is 15 in config.py
- [ ] Existing tests pass (no structural breaks)
