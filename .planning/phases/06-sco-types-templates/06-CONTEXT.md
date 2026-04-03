# Phase 6: SCO Types & Templates - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Create separate SCO (Sharable Content Object) types and update lesson templates to support the Question Bank architecture. This phase implements content-only Lesson SCOs (no assessments), module-level assessment SCOs with mastery scoring, and optional quality scoring for generated questions.

**Requirements covered:** SCO-01, SCO-02, SCO-06, TMPL-01, TMPL-03, PIPE-03

**SCO Types to implement:**
- **LessonSCO** (SCO-01, TMPL-01, TMPL-03): Content-only SCOs, no internal navigation, LMS-provided navigation only
- **ModuleTestSCO** (SCO-02, SCO-06): Assessment SCO with 10 questions (5 MCQ + 3 True/False + 2 Matching), mastery_score=80%

**Template updates:**
- Remove navigation from lesson.html.j2 (TMPL-01, TMPL-03)
- Create new test.html.j2 for assessments (TMPL-02 from Phase 7)
- All templates fully localized (ru/kk)

**Quality scoring (PIPE-03):**
- LLM-based quality rating (1-5 scale) during question generation
- Quality scores stored in Question Bank but not used for filtering
- For information/analytics only

</domain>

<decisions>
## Implementation Decisions

### SCO Type Implementation Strategy

- **D-01:** Separate rendering paths approach — shared database structure, different rendering functions and templates per SCO type
- **D-02:** No class inheritance hierarchy — functional approach consistent with existing `src/scorm_agents/scorm/` patterns
- **D-03:** SCO type determined at packaging time based on content (lesson vs assessment)

### Navigation Removal from Lessons

- **D-04:** Complete removal of prev/next buttons from lesson.html.j2 template (TMPL-01)
- **D-05:** No conditional flags — permanent removal, no fallback
- **D-06:** LMS exclusively provides navigation via SCORM API
- **D-07:** JavaScript navigation between lessons removed entirely

### Assessment Template Layout

- **D-08:** All questions displayed on single page — scrollable form (no pagination)
- **D-09:** One Submit button at bottom of test
- **D-10:** Questions numbered sequentially (1-10 for module test, 1-20 for final test)
- **D-11:** No question-level navigation (next/prev per question) — all visible at once

### Question Quality Scoring (PIPE-03)

- **D-12:** Simple LLM rating 1-5 during 3-pass generation
- **D-13:** Quality score stored in `quality_score` field (float 1.0-5.0)
- **D-14:** No filtering based on quality — all questions available for selection
- **D-15:** Quality scores for analytics/information only, not used in test assembly

### Feedback Timing in Assessments

- **D-16:** Delayed feedback only — results shown after entire test submission
- **D-17:** No immediate per-question feedback (no green/red indicators during test)
- **D-18:** After submit: show total score, pass/fail status, and review of all answers with correct/incorrect marking

### Mastery Score Configuration

- **D-19:** mastery_score=80% hardcoded for all assessment SCOs (SCO-06)
- **D-20:** 80% = 8/10 correct to pass module test, 16/20 for final test
- **D-21:** Score calculation in JavaScript assessment template, also in manifest

### the agent's Discretion

- Exact HTML/CSS structure of test.html.j2 (single-page layout details)
- Visual design of pass/fail messaging after test submission
- How quality score prompt is phrased for LLM rating
- Specific accessibility attributes for assessment forms
- Loading state during test submission

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### SCO Requirements
- `.planning/REQUIREMENTS.md` § SCO-01 — LessonSCO content-only requirements
- `.planning/REQUIREMENTS.md` § SCO-02 — ModuleTestSCO assessment requirements
- `.planning/REQUIREMENTS.md` § SCO-06 — Mastery score 80% requirements
- `.planning/REQUIREMENTS.md` § TMPL-01 — Navigation removal requirements
- `.planning/REQUIREMENTS.md` § TMPL-03 — LMS navigation dependency requirements
- `.planning/REQUIREMENTS.md` § PIPE-03 — Quality scoring requirements

### Prior Phase Context
- `.planning/phases/05-question-bank-infrastructure/05-CONTEXT.md` — Question Bank schema and 3-pass generation decisions (carries forward)
- `.planning/phases/05-question-bank-infrastructure/05-CONTEXT.md` § D-06 — Iterative 3-pass approach
- `.planning/phases/05-question-bank-infrastructure/05-CONTEXT.md` § D-07 — Question counts per pass

### Existing SCORM Implementation
- `src/scorm_agents/scorm/packager.py` — Current SCORM packaging logic
- `src/scorm_agents/scorm/renderer.py` — HTML rendering patterns
- `src/scorm_agents/scorm/templates/` — Existing Jinja2 templates (lesson.html.j2, etc.)

### Template Patterns (from Phase 4)
- `.planning/milestones/v1.2-phases/04-user-guidance-integration/04-CONTEXT.md` § D-28-D-30 — UX patterns for progress indication

### Code Conventions
- `.planning/codebase/CONVENTIONS.md` — Python 3.12, Jinja2 patterns
- `.planning/codebase/ARCHITECTURE.md` § SCORM Packaging Layer — Renderer/packager architecture

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- **SCORM Packager** (`src/scorm_agents/scorm/packager.py`):
  - `package_course()` function — extend to support multiple SCO types
  - Manifest generation logic — add separate SCO items
  - Template rendering via `create_renderer()`

- **HTML Renderer** (`src/scorm_agents/scorm/renderer.py`):
  - `create_renderer()` factory — can create separate renderers per SCO type
  - `HtmlRenderer` callable type alias — supports multiple implementations

- **Templates** (`src/scorm_agents/scorm/templates/`):
  - `lesson.html.j2` — modify to remove navigation
  - `manifest.xml.j2` — already supports dynamic structure
  - Assessment templates — new test.html.j2 needed

- **Question Bank Storage** (from Phase 5):
  - `src/scorm_agents/question_bank/db.py` — retrieve questions by lesson_id/module_id
  - `src/scorm_agents/question_bank/schema.py` — QualityScore field available

### Established Patterns

- **Template rendering:** Jinja2 with custom filters, localized strings via `get_text()`
- **SCORM manifest:** XML generation with `adlcp:masteryscore` attribute support
- **Assessment generation:** Existing agent in `src/scorm_agents/assessment/`

### Integration Points

- **Packager:** Extend to generate 3 SCO types: LessonSCO (per lesson), ModuleTestSCO (per module), FinalTestSCO (Phase 7)
- **Renderer:** Create separate renderer callables or add `sco_type` parameter
- **Templates:** Remove navigation block from lesson.html.j2, create test.html.j2
- **Question Bank:** Query by module_id for test assembly, include quality_score in storage

### Files to Modify/Create

1. `src/scorm_agents/scorm/templates/lesson.html.j2` — Remove navigation bar
2. `src/scorm_agents/scorm/templates/test.html.j2` — NEW: Assessment template (single-page)
3. `src/scorm_agents/scorm/renderer.py` — Add test renderer or extend create_renderer()
4. `src/scorm_agents/scorm/packager.py` — Multi-SCO packaging logic
5. `src/scorm_agents/assessment/generator.py` — Add quality scoring to 3-pass generation
6. `src/scorm_agents/question_bank/storage.py` — Ensure quality_score storage (likely already exists from Phase 5)
7. `src/scorm_agents/translations/ru.yaml` — Add assessment UI strings
8. `src/scorm_agents/translations/kk.yaml` — Add Kazakh assessment UI strings

</code_context>

<specifics>
## Specific Requirements

### Lesson Template Changes (TMPL-01)

**Remove from lesson.html.j2:**
- Navigation bar HTML/CSS (prev/next buttons)
- `window.prevLesson()` and `window.nextLesson()` JavaScript functions
- Any internal lesson-to-lesson navigation logic

**Keep:**
- SCORM API initialization (`API.LMSInitialize`)
- `cmi.core.lesson_location` for bookmarking
- `cmi.core.lesson_status` completion tracking
- LMS exit behavior (`API.LMSFinish`)

### Assessment Template Requirements (TMPL-02)

**test.html.j2 structure:**
```html
<!-- Single page, all questions -->
<form id="test-form">
  {% for question in questions %}
  <div class="question" data-question-id="{{ question.id }}">
    <h3>Вопрос {{ loop.index }} из {{ questions|length }}</h3>
    <!-- Question rendering based on type (MCQ/TrueFalse/Matching) -->
  </div>
  {% endfor %}
  
  <button type="submit">Отправить тест</button>
</form>

<!-- Results section (hidden initially) -->
<div id="results" style="display: none;">
  <h2>Результат: <span id="score"></span>%</h2>
  <p id="pass-fail"></p>
  <!-- Review of all answers -->
</div>
```

**SCORM tracking for assessments:**
- `cmi.interactions.n.id` — question identifier
- `cmi.interactions.n.type` — "choice" for MCQ, "true-false", "matching"
- `cmi.interactions.n.student_response` — user's answer
- `cmi.interactions.n.result` — "correct" or "incorrect"
- `cmi.core.score.raw` — total correct count
- `cmi.core.score.max` — total questions
- `cmi.core.lesson_status` — "passed" (≥80%) or "failed" (<80%)

### Quality Scoring Implementation (PIPE-03)

**LLM prompt addition (3rd pass):**
```
After generating the question, rate its quality on a scale of 1-5:
- 5 = Excellent: clear, unambiguous, directly tests the learning objective
- 4 = Good: clear, tests the objective with minor phrasing issues
- 3 = Acceptable: tests the objective but has some ambiguity
- 2 = Poor: confusing or doesn't clearly test the objective
- 1 = Invalid: broken, nonsensical, or completely off-topic

Return quality_score as a float between 1.0 and 5.0.
```

**Storage:**
- Field `quality_score` in `questions` table (float, nullable)
- Populated during 3-pass generation (already implemented in Phase 5, just needs LLM integration)

### Localization Strings Needed

**Russian (ru.yaml):**
- "Начать тест"
- "Отправить тест"
- "Вопрос X из Y"
- "Верно" / "Неверно" (already in glossary)
- "Тест пройден" / "Тест не пройден"
- "Результат: X%"
- "Правильных ответов: X из Y"

**Kazakh (kk.yaml):**
- Equivalent strings in Kazakh

</specifics>

<deferred>
## Deferred Ideas

### Reviewed Todos (not folded)
None — no pending todos matched Phase 6 scope.

### Future Phase Ideas
- **Phase 7 (Manifest & Assessment Integration):**
  - Separate manifest items (SCO-04)
  - Hierarchy structure lessons → module tests → final test (SCO-05)
  - FinalTestSCO with 20 questions (SCO-03)
  - Random question selection algorithm (QBANK-04)
  - Question deduplication (QBANK-05)

- **Phase 8 (Testing):**
  - E2E tests with real documents
  - LMS validation checklist (TEST-11)

- **v1.4+ enhancements:**
  - Paginated test interface (if single-page proves problematic)
  - Configurable mastery scores per course
  - Question difficulty calibration
  - Manual question editing UI

</deferred>

---

*Phase: 06-sco-types-templates*
*Context gathered: 2026-04-03*
