---
phase: 4
plan: 2
wave: 1
---

# Plan 4.2: Assessment Agent — Question Generation from Source Chunks

## Objective
Build the Assessment Agent that generates MCQ, True/False, and Matching questions for each lesson. Questions must be grounded in the source chunks retrieved during writing, with correct answers traceable to the source text.

## Context
- .gsd/SPEC.md — REQ-15 (assessments), REQ-04 (document grounding)
- src/scorm_agents/writer/schema.py — `LessonContent` with `source_chunks`
- src/scorm_agents/clients/llm.py — `create_llm()`
- src/scorm_agents/config.py — `Settings`

## Tasks

<task type="auto">
  <name>Create assessment schema and generator</name>
  <files>src/scorm_agents/assessment/__init__.py, src/scorm_agents/assessment/schema.py, src/scorm_agents/assessment/agent.py</files>
  <action>
    Create `src/scorm_agents/assessment/` package:

    **schema.py** — Dataclass models:
    - `MCQOption`: text (str), is_correct (bool)
    - `MCQQuestion`: question (str), options (list[MCQOption]), explanation (str)
    - `TrueFalseQuestion`: statement (str), is_true (bool), explanation (str)
    - `MatchingPair`: left (str), right (str)
    - `MatchingQuestion`: instruction (str), pairs (list[MatchingPair])
    - `LessonAssessment`: lesson_title (str), mcq (list[MCQQuestion]), true_false (list[TrueFalseQuestion]), matching (list[MatchingQuestion])
    - `CourseAssessment`: assessments (list[LessonAssessment])
    - All classes have `to_dict()` / `from_dict()` classmethods

    **agent.py** — Async assessment generator:

    **`generate_lesson_assessment(settings, lesson_content) -> LessonAssessment`**:
    1. Build prompt with lesson content + source chunks:
       - System: "You are an assessment designer. Create questions based ONLY on the provided lesson content and source material. Every correct answer must be verifiable from the source text. Write in the SAME LANGUAGE as the lesson content."
       - User: lesson title, content (markdown), source chunks, then request:
         - 3-5 MCQ questions (4 options each, one correct)
         - 2-3 True/False statements
         - 1 Matching question (4-6 pairs)
       - Output format: JSON with structure matching schema
    2. Parse LLM JSON output into `LessonAssessment`
    3. Validate: ensure MCQ has exactly 1 correct answer per question

    **`generate_course_assessment(settings, course_content, on_progress) -> CourseAssessment`**:
    - Iterate through all lessons sequentially
    - Call `generate_lesson_assessment()` per lesson
    - Return assembled `CourseAssessment`

    **__init__.py** — Re-export `generate_course_assessment`.

    **Prompt engineering notes**:
    - Use structured JSON output format with clear schema in prompt
    - Force the LLM to output valid JSON by specifying exact format
    - Include "explanation" field so answers can be traced to source
    - Include source chunks in prompt so LLM stays grounded
  </action>
  <verify>python -c "from scorm_agents.assessment.schema import LessonAssessment, MCQQuestion, TrueFalseQuestion, MatchingQuestion; print('Schema OK')"</verify>
  <done>Assessment schema classes exist. generate_lesson_assessment() produces grounded questions from lesson content + source chunks. generate_course_assessment() assembles all lesson assessments.</done>
</task>

<task type="auto">
  <name>Answer validation against source material</name>
  <files>src/scorm_agents/assessment/agent.py</files>
  <action>
    Add validation logic to `generate_lesson_assessment()`:

    After generating and parsing the assessment:
    1. For each MCQ: verify exactly one `is_correct=True` option exists
    2. For each MatchingQuestion: verify no duplicate left or right values
    3. If validation fails, log a warning and attempt one retry with a corrective prompt
    4. If retry also fails, return what we have with a warning logged

    This is simple structural validation — not semantic verification against source text (that would require additional RAG calls and is deferred to future improvements).
  </action>
  <verify>python -c "from scorm_agents.assessment.agent import generate_lesson_assessment; print('Validation OK')"</verify>
  <done>Assessment validation checks MCQ correct-answer count and matching-pair uniqueness. Retry logic handles malformed LLM output.</done>
</task>

## Success Criteria
- [ ] Assessment schema classes (MCQ, T/F, Matching) exist with serialization
- [ ] `generate_lesson_assessment()` produces grounded questions from lesson content
- [ ] Questions are generated in the same language as source material
- [ ] MCQ validation ensures exactly 1 correct answer per question
- [ ] Matching validation ensures no duplicate pairs
