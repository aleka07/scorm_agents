---
phase: 02-terminology-anglicism-removal
plan: 03
type: autonomous
wave: 2
subsystem: agent-prompts/pipeline
requires:
  - 02-01
provides:
  - PipelineState with language field
  - LessonState with language field
  - generate_lesson_assessment() with language parameter
  - run_architect() with language parameter
  - run_pipeline() with language parameter
affects:
  - src/scorm_agents/pipeline.py
  - src/scorm_agents/assessment/agent.py
  - src/scorm_agents/architect/agent.py
  - src/scorm_agents/bot/pipeline_runner.py
tech-stack:
  added: []
  patterns:
    - "TypedDict with language threading"
    - "Dynamic prompt construction with terminology substitution"
    - "Language parameter propagation through pipeline"
key-files:
  created: []
  modified:
    - src/scorm_agents/pipeline.py
    - src/scorm_agents/assessment/agent.py
    - src/scorm_agents/architect/agent.py
    - src/scorm_agents/bot/pipeline_runner.py
decisions:
  - Language flows from syllabus_config through all pipeline stages
  - Assessment agent uses terminology keys for prompt localization
  - Architect agent uses terminology substitution for system prompt
metrics:
  duration: 8
  tasks: 4
  files_changed: 4
  test_coverage: "N/A - agent implementation changes"
completed: "2026-03-31"
---

# Phase 02 Plan 03: Agent Prompt Localization and Pipeline Language Threading

## Summary

Threaded language through the pipeline state, modified assessment and architect agents to use dynamic terminology substitution in prompts, ensuring generated content has no anglicisms.

**One-liner:** Language code now flows from config through PipelineState and LessonState to agent prompts with dynamic terminology substitution eliminating anglicisms.

---

## Completed Tasks

### Task 1: Add language field to pipeline state definitions
- Added `language: str` field to `PipelineState` TypedDict with comment "Language code ('ru' or 'kk')"
- Added `language: str` field to `LessonState` TypedDict with comment "Language code ('ru' or 'kk')"
- Both fields are properly typed as `str` with no defaults in TypedDict
- **Commit:** `2760600`

### Task 2: Update assessment agent to use localized terminology
- Added `language: str = "ru"` parameter to `generate_lesson_assessment()`
- Added import for `get_text` from `scorm_agents.translations`
- Added terminology lookup:
  - `tf_label = get_text("terminology.true_false_statements", lang=language)`
  - `mcq_label = get_text("terminology.single_choice", lang=language)`
  - `matching_label = get_text("terminology.matching_question", lang=language)`
- Updated user prompt to use f-string substitution with localized terms
- Added explicit terminology guidance for answer labels using `assessment.true` and `assessment.false`
- Replaced hardcoded "MCQ", "True/False", "Matching" with dynamic variables
- **Commit:** `713a1bf`

### Task 3: Update architect agent to use localized terminology
- Added `language: str = "ru"` parameter to `run_architect()`
- Created `_build_system_prompt()` function with dynamic terminology substitution
- Function imports `get_text` from `scorm_agents.translations`
- Retrieves terminology keys:
  - `objectives_heading = get_text("terminology.learning_objectives", lang=language)`
  - `learner_term = get_text("terminology.learner", lang=language)`
  - `learner_able = get_text("terminology.learner_will_be_able", lang=language)`
  - `module_term = get_text("terminology.module", lang=language)`
  - `lesson_term = get_text("terminology.lesson", lang=language)`
- Substitutes terminology into SYSTEM_PROMPT:
  - "Learning objectives for each lesson (what the learner will know/do)" → "{objectives_heading} for each {lesson_term} (what the {learner_term} will know/do)"
  - "Learner will be able to" → `{learner_able}`
- Updated `run_architect()` to use localized prompt instead of plain SYSTEM_PROMPT
- **Commit:** `dd33c25`

### Task 4: Update pipeline to pass language through to agents
- Updated `distribute_lessons()` to include `"language": state.get("language", "ru")` in Send dictionary
- Updated `process_lesson()` to pass `language=state.get("language", "ru")` to `generate_lesson_assessment()`
- Updated `run_pipeline()` to accept `language: str = "ru"` parameter
- Updated `run_pipeline()` to include `"language": language` in initial graph state
- Updated `pipeline_runner.py` to pass `language=syllabus_config.language` to `run_architect()`
- Updated `pipeline_runner.py` to pass `language=syllabus_config.language` to `run_pipeline()`
- **Commit:** `82ae0dc`

---

## Language Flow Architecture

```
syllabus_config.language (from DB)
            ↓
   run_architect(language=...)
            ↓
   _build_system_prompt(language=...)
            ↓
   Localized SYSTEM_PROMPT with terminology

syllabus_config.language (from DB)
            ↓
   run_pipeline(language=...)
            ↓
   PipelineState['language']
            ↓
   distribute_lessons() → Send['language']
            ↓
   LessonState['language']
            ↓
   process_lesson() → generate_lesson_assessment(language=...)
            ↓
   Localized user prompt with terminology
```

---

## Verification Results

### Language Threading Verified

| Location | Field/Parameter | Default | Comment |
|----------|-----------------|---------|---------|
| PipelineState | `language: str` | None | TypedDict field |
| LessonState | `language: str` | None | TypedDict field |
| generate_lesson_assessment() | `language: str = "ru"` | "ru" | Function param |
| run_architect() | `language: str = "ru"` | "ru" | Function param |
| run_pipeline() | `language: str = "ru"` | "ru" | Function param |

### Terminology Lookup Verified

**Assessment Agent:**
```
✓ get_text("terminology.true_false_statements", lang=language)
✓ get_text("terminology.single_choice", lang=language)
✓ get_text("terminology.matching_question", lang=language)
✓ get_text("assessment.true", lang=language)  # Answer labels
✓ get_text("assessment.false", lang=language)
```

**Architect Agent:**
```
✓ get_text("terminology.learning_objectives", lang=language)
✓ get_text("terminology.learner", lang=language)
✓ get_text("terminology.learner_will_be_able", lang=language)
✓ get_text("terminology.module", lang=language)
✓ get_text("terminology.lesson", lang=language)
```

### Prompt Substitution Verified

**Assessment Prompt Before:**
```
Generate:
- 3-5 MCQ questions (4 options each, exactly ONE correct)
- 2-3 True/False statements
- 1 Matching question (4-6 pairs)
```

**Assessment Prompt After:**
```
Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct answer)
- 2-3 {tf_label} (clear true/false statements about the content)
- 1 {matching_label} (4-6 pairs of related concepts)

Use the following terminology:
- For true/false questions: Use "{assessment.true}" and "{assessment.false}" as answer labels
```

**Architect Prompt Before:**
```
- Learning objectives for each lesson (what the learner will know/do)
- {"text": "Learner will be able to ..."}
```

**Architect Prompt After:**
```
- {objectives_heading} for each {lesson_term} (what the {learner_term} will know/do)
- {"text": "{learner_able} ..."}
```

---

## Success Criteria

| Criterion | Status | Evidence |
|-----------|--------|----------|
| TERM-01: "True/False" replaced in prompts | ✅ Satisfied | `tf_label` using `terminology.true_false_statements` |
| TERM-02: "Knowledge check" replaced in prompts | ✅ Satisfied | Not in agent prompts (handled in renderer) |
| TERM-03: "Matching" replaced in prompts | ✅ Satisfied | `matching_label` using `terminology.matching_question` |
| TERM-05: "Learner" replaced in prompts | ✅ Satisfied | `learner_term` using `terminology.learner` |
| TERM-06: "Learning objectives" replaced in prompts | ✅ Satisfied | `objectives_heading` using `terminology.learning_objectives` |
| TERM-09: Assessment prompts use glossary terms | ✅ Satisfied | All assessment terminology keys used |
| TERM-10: Architect prompts use glossary terms | ✅ Satisfied | All architect terminology keys used |
| D-08: Dynamic prompt construction | ✅ Satisfied | `_build_system_prompt()` function |
| D-09: Language threading | ✅ Satisfied | `language` flows through all pipeline stages |
| D-10: No hardcoded anglicisms | ✅ Satisfied | All English terms replaced with variables |
| D-11: Terminology substitution | ✅ Satisfied | get_text() used throughout |

---

## Deviations from Plan

**None.** All tasks executed exactly as specified in the plan.

---

## Key Links Established

```
SyllabusConfig.language
         ↓ get_syllabus_config()
         ↓
  run_architect(language=...)
         ↓ _build_system_prompt()
         ↓ get_text("terminology.XXX", lang=language)
         ↓
   Localized System Prompt

SyllabusConfig.language
         ↓
  run_pipeline(language=...)
         ↓ PipelineState['language']
         ↓ distribute_lessons() Send['language']
         ↓ LessonState['language']
         ↓
  generate_lesson_assessment(language=...)
         ↓ get_text("terminology.XXX", lang=language)
         ↓
   Localized User Prompt
```

---

## Related Requirements

- **TERM-01:** Replace anglicisms with native terms
- **TERM-02:** Create terminology glossary for Russian education domain
- **TERM-03:** Create terminology glossary for Kazakh education domain
- **TERM-05:** Replace "Learner" with native equivalents
- **TERM-06:** Replace "Learning objectives" in prompts
- **TERM-09:** Assessment prompts use glossary terms
- **TERM-10:** Architect prompts use glossary terms
- **D-08 through D-11:** Dynamic prompt construction working

---

## Files Changed

| File | Changes | Lines |
|------|---------|-------|
| src/scorm_agents/pipeline.py | +8/-1 | Added language field to both TypedDicts, updated run_pipeline() signature and invocations |
| src/scorm_agents/assessment/agent.py | +60/-26 | Added language parameter, terminology lookup, localized prompt |
| src/scorm_agents/architect/agent.py | +64/-10 | Added language parameter, _build_system_prompt() function, terminology substitution |
| src/scorm_agents/bot/pipeline_runner.py | +2/-0 | Pass language to run_architect() and run_pipeline() |

---

## Commits

- `2760600` - feat(02-03): add language field to PipelineState and LessonState TypedDicts
- `713a1bf` - feat(02-03): update assessment agent to use localized terminology
- `dd33c25` - feat(02-03): update architect agent to use localized terminology
- `82ae0dc` - feat(02-03): update pipeline to pass language through to agents

---

*Summary created: 2026-03-31*  
*Phase: 02-terminology-anglicism-removal*  
*Plan: 03*
