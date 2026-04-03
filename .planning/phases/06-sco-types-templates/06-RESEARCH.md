# Phase 6: SCO Types & Templates - Research

**Researched:** 2026-04-03
**Domain:** SCORM 1.2, Jinja2 Templates, Question Bank Integration
**Confidence:** HIGH

## Summary

This phase implements separate SCO (Sharable Content Object) types for the SCORM Agents v1.3 Question Bank architecture. The two primary SCO types are:

1. **LessonSCO** — Content-only SCOs with no internal navigation, relying entirely on LMS-provided navigation. These contain only educational content without embedded assessments.

2. **ModuleTestSCO** — Assessment SCOs containing 10 questions (5 MCQ + 3 True/False + 2 Matching) randomly selected from the Question Bank. These have an 80% mastery score requirement and delayed feedback (results shown only after submission).

**Primary recommendation:** Use a functional approach (separate renderer functions) rather than class inheritance, maintaining consistency with existing `src/scorm_agents/scorm/` patterns. Remove navigation completely from lesson.html.j2 (lines 115-130) and create new test.html.j2 template with single-page assessment layout.

## User Constraints (from CONTEXT.md)

### Locked Decisions

| ID | Decision | Constraint |
|----|----------|------------|
| D-01 | Separate rendering paths | Shared database, different rendering functions/templates per SCO type |
| D-02 | No class inheritance | Functional approach consistent with existing code |
| D-03 | SCO type at packaging time | Type determined based on content (lesson vs assessment) |
| D-04 | Complete navigation removal | Remove prev/next from lesson.html.j2 permanently |
| D-05 | No conditional flags | Permanent removal, no fallback navigation |
| D-06 | LMS exclusive navigation | LMS provides navigation via SCORM API |
| D-08 | Single-page assessments | All questions on one page, scrollable form |
| D-09 | Single submit button | One Submit button at bottom of test |
| D-12 | Quality rating 1-5 | LLM rates questions during 3rd pass generation |
| D-13 | quality_score field | Float 1.0-5.0 stored in Question Bank |
| D-16 | Delayed feedback | Results shown after entire test submission only |
| D-19 | mastery_score=80% | Hardcoded for all assessment SCOs |

### the agent's Discretion

| Area | Freedom | Guidance |
|------|---------|----------|
| HTML/CSS structure | HIGH | Single-page layout details not specified |
| Pass/fail messaging | MEDIUM | Visual design not locked |
| Quality score prompt | MEDIUM | Phrasing for LLM rating |
| Accessibility attributes | LOW | Should follow existing patterns |
| Loading states | LOW | During test submission |

### Deferred Ideas (OUT OF SCOPE)

- **Phase 7:** FinalTestSCO, manifest hierarchy (SCO-03, SCO-04, SCO-05)
- **Phase 7:** Random selection algorithm (QBANK-04)
- **Phase 7:** Question deduplication (QBANK-05)
- **Phase 8:** E2E LMS integration tests (TEST-11)
- **v1.4+:** Paginated test interface, configurable mastery scores

## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| SCO-01 | LessonSCO content-only | Remove assessment from lesson template; keep SCORM init/tracking |
| SCO-02 | ModuleTestSCO assessment | New test.html.j2 with 10 questions, SCORM interactions API |
| SCO-06 | mastery_score=80% | Manifest `<adlcp:masteryscore>80</adlcp:masteryscore>` |
| TMPL-01 | Remove navigation | Delete lines 115-130 from lesson.html.j2 |
| TMPL-03 | LMS navigation dependency | Keep `cmi.core.lesson_location` for bookmarking only |
| PIPE-03 | Quality scoring | Extend 3-pass generator to include LLM rating |

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Jinja2 | 3.1.x | Template rendering | Existing project dependency, battle-tested |
| markdown | 3.6.x | Content to HTML | Already used in renderer.py |
| Python 3.12 | 3.12.x | All application code | Project standard per .python-version |
| Pydantic | 2.x | Data validation | Used across project |
| aiosqlite | 0.20.x | Async SQLite | Question Bank already implemented |

### SCORM 1.2 Data Model Elements

**For Lesson SCOs:**
| Element | Type | Purpose |
|---------|------|---------|
| cmi.core.lesson_location | CMIString (255), RW | Bookmark position |
| cmi.core.lesson_status | vocabulary, RW | "incomplete" → "completed" |
| cmi.core.session_time | CMITimespan, WO | Time spent |
| cmi.suspend_data | CMIString (4096), RW | Resume state |

**For Assessment SCOs (additional):**
| Element | Type | Purpose |
|---------|------|---------|
| cmi.core.score.raw | CMIDecimal, RW | Correct count (0-10 for module test) |
| cmi.core.score.max | CMIDecimal, RW | Total questions (10) |
| cmi.core.score.min | CMIDecimal, RW | 0 |
| cmi.core.lesson_status | vocabulary, RW | "passed" (≥80%) or "failed" (<80%) |
| cmi.interactions.n.id | CMIIdentifier, WO | Question identifier |
| cmi.interactions.n.type | vocabulary, WO | "choice" (MCQ), "true-false", "matching" |
| cmi.interactions.n.student_response | format varies, WO | User's answer |
| cmi.interactions.n.result | vocabulary, WO | "correct" or "wrong" |

**SCORM 1.2 Interaction Types (per official spec):**
- `"true-false"` — True/False questions
- `"choice"` — Multiple choice (MCQ)
- `"matching"` — Matching pairs
- `"fill-in"` — Fill in blank
- `"performance"` — Performance steps
- `"sequencing"` — Ordered sequence
- `"likert"` — Likert scale
- `"numeric"` — Numeric response

## Architecture Patterns

### SCO Type Separation Pattern

```python
# Source: SCORM.com specification, existing project patterns
# LessonSCO: Content only, no navigation, no assessment
# ModuleTestSCO: Assessment only, delayed feedback, 80% mastery

# Renderer function signatures:

# LessonSCO renderer (modified existing)
def render_lesson(
    lesson_content: LessonContent,
    lesson_index: int,
    module_index: int,
    course_title: str,
    total_lessons: int,
    language: str = "ru",
) -> str:
    """Render content-only lesson SCO."""
    # Uses lesson.html.j2 (navigation removed)
    pass

# ModuleTestSCO renderer (new)
def render_module_test(
    questions: list[Question],
    mcq_options_map: dict[str, list[MCQOption]],
    matching_pairs_map: dict[str, list[MatchingPair]],
    module_title: str,
    course_title: str,
    language: str = "ru",
) -> str:
    """Render assessment SCO with 10 questions."""
    # Uses test.html.j2 (single-page layout)
    pass
```

### Template File Structure

```
src/scorm_agents/scorm/templates/
├── lesson.html.j2          # MODIFIED: Remove navigation (lines 115-130)
├── test.html.j2            # NEW: Module assessment template
├── manifest.xml.j2         # EXISTING: Extend for SCO hierarchy (Phase 7)
└── base.html.j2            # (optional) Shared base template
```

### SCORM API Integration Pattern (from existing scorm_api.js)

```javascript
// Source: src/scorm_agents/scorm/static/scorm_api.js
// Assessment SCO tracking:

// Initialize
SCORM.init();
SCORM.setStatus("incomplete");

// After each interaction
SCORM.setInteraction(
    interactionIndex,     // 0, 1, 2...
    "q_" + questionId,    // Unique ID
    type,                 // "choice", "true-false", "matching"
    response,             // User's answer
    result                // "correct" or "wrong"
);

// After submission
SCORM.setScore(rawScore, maxScore);  // e.g., 8, 10
SCORM.setStatus(rawScore >= 8 ? "passed" : "failed");
SCORM.finish();
```

### Quality Scoring Pattern (from CONTEXT.md D-12 to D-15)

```python
# Source: .planning/phases/06-sco-types-templates/06-CONTEXT.md § Quality Scoring

# LLM prompt addition (3rd pass):
"""
After generating the question, rate its quality on a scale of 1-5:
- 5 = Excellent: clear, unambiguous, directly tests the learning objective
- 4 = Good: clear, tests the objective with minor phrasing issues
- 3 = Acceptable: tests the objective but has some ambiguity
- 2 = Poor: confusing or doesn't clearly test the objective
- 1 = Invalid: broken, nonsensical, or completely off-topic

Return quality_score as a float between 1.0 and 5.0.
"""

# Storage: quality_score field (float, nullable) in questions table
```

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SCORM API | Custom LMS communication | `scorm_api.js` (existing) | Already implements all 8 mandatory SCORM 1.2 functions |
| JSON Schema | Manual validation | ASSESSMENT_RESPONSE_FORMAT (existing) | Already validated with vLLM structured output |
| Markdown → HTML | Regex/string replacement | `markdown.Markdown` (existing) | `renderer.py` already configured with fenced_code, tables, toc |
| Question storage | Raw SQL strings | `question_bank.db` CRUD functions | Already implemented with proper async patterns |
| Localization | Hardcoded strings | `translations.get_text()` | Already supports ru/kk |
| Answer key | Manual JSON construction | `_build_answer_key()` pattern | Already working in renderer.py |

**Key insight:** The assessment generator from Phase 5 (`assessment/generator.py`) already produces questions in Question Bank format. The main work is:
1. Retrieving questions by module (already implemented in `db.py:get_questions_by_module()`)
2. Rendering them in new test.html.j2 template
3. Setting up SCORM interactions tracking

## Common Pitfalls

### Pitfall 1: Incomplete Navigation Removal
**What goes wrong:** Leaving vestigial navigation code (JavaScript functions, CSS classes) causes confusion and LMS compatibility issues.
**Why it happens:** Partial edits leaving behind `prev_file`/`next_file` references in template or renderer.
**How to avoid:** Delete the entire navigation block (lesson.html.j2 lines 115-130) and remove `prev_file`/`next_file` from renderer signature.

### Pitfall 2: Wrong cmi.interactions.type Values
**What goes wrong:** Using non-standard interaction types causes LMS tracking failures.
**Why it happens:** SCORM 1.2 has specific vocabulary: "choice" (not "mcq"), "true-false" (not "tf"), "matching".
**How to avoid:** Map internal types to SCORM vocabulary:
- `mcq` → `"choice"`
- `true_false` → `"true-false"`
- `matching` → `"matching"`

### Pitfall 3: Mastery Score Calculation
**What goes wrong:** Calculating 80% of 10 questions as 8.0 but storing raw score as 8 (int) causes LMS confusion.
**Why it happens:** SCORM 1.2 expects consistent score types.
**How to avoid:** Store `cmi.core.score.raw` as integer (8), `cmi.core.score.max` as integer (10). Let LMS calculate percentage.

### Pitfall 4: Immediate Feedback in Assessment SCO
**What goes wrong:** Per-question green/red indicators violate delayed feedback requirement (D-16).
**Why it happens:** Existing lesson.html.j2 has immediate feedback — don't copy that pattern.
**How to avoid:** Assessment template shows all questions neutral → submit → results section reveals pass/fail + correct/incorrect markings.

### Pitfall 5: Interaction Index Conflicts
**What goes wrong:** Reusing interaction indices (0, 1, 2...) causes LMS to overwrite previous responses.
**Why it happens:** Each interaction needs unique index per SCO session.
**How to avoid:** Use sequential index 0..N-1 for N questions. Reset to 0 on new attempt.

## Code Examples

### Modified lesson.html.j2 (Navigation Removed)

```html
<!-- lesson.html.j2 - Navigation section DELETED (was lines 115-130) -->

<!-- BEFORE (delete this entire block): -->
<nav class="nav-bar">
  {% if prev_file %}
  <a class="nav-link" href="{{ prev_file }}">← {{ nav_previous }}</a>
  {% else %}
  <span class="nav-link disabled">← {{ nav_previous }}</span>
  {% endif %}
  <span class="nav-progress">Lesson {{ global_lesson_number }} of {{ total_lessons }}</span>
  {% if next_file %}
  <a class="nav-link" href="{{ next_file }}">{{ nav_next }} →</a>
  {% else %}
  <span class="nav-link disabled">{{ nav_next }} →</span>
  {% endif %}
</nav>

<!-- AFTER: No navigation element. LMS provides navigation. -->
<!-- Keep only: SCORM init, bookmark, completion tracking -->

<script>
(function() {
  "use strict";
  SCORM.init();
  // Set status to incomplete on load
  SCORM.setStatus("incomplete");
  
  // On unload, finish
  window.addEventListener("beforeunload", function() {
    SCORM.finish();
  });
})();
</script>
```

### New test.html.j2 (Assessment Template)

```html
<!DOCTYPE html>
<html lang="{{ language }}">
<head>
  <meta charset="UTF-8">
  <title>{{ module_title }} — {{ test_title }}</title>
  <link rel="stylesheet" href="style.css">
  <script src="scorm_api.js"></script>
</head>
<body>

<div class="test-container">
  <header>
    <h1>{{ test_title }}</h1>
    <p class="test-subtitle">{{ module_title }}</p>
  </header>

  <!-- Questions form (all visible at once) -->
  <form id="test-form">
    {% for question in questions %}
    <div class="question-card" data-question-index="{{ loop.index0 }}">
      <h3>{{ ui_strings.question_x_of_y.format(loop.index, questions|length) }}</h3>
      
      {% if question.question_type == "mcq" %}
      <!-- MCQ rendering -->
      <p class="question-text">{{ question.question_text }}</p>
      <div class="mcq-options">
        {% for option in mcq_options_map[question.question_id] %}
        <label>
          <input type="radio" name="q-{{ loop.index0 }}" value="{{ option.option_id }}">
          <span>{{ option.option_text }}</span>
        </label>
        {% endfor %}
      </div>
      
      {% elif question.question_type == "true_false" %}
      <!-- True/False rendering -->
      <p class="question-text">{{ question.question_text }}</p>
      <div class="tf-options">
        <button type="button" class="tf-btn" data-value="true">{{ ui_strings.true_label }}</button>
        <button type="button" class="tf-btn" data-value="false">{{ ui_strings.false_label }}</button>
      </div>
      
      {% elif question.question_type == "matching" %}
      <!-- Matching rendering -->
      <p class="question-text">{{ question.question_text }}</p>
      <div class="matching-pairs">
        {% for pair in matching_pairs_map[question.question_id] %}
        <div class="matching-row">
          <span class="matching-left">{{ pair.left_text }}</span>
          <select name="match-{{ loop.index0 }}">
            <option value="">{{ ui_strings.select_option }}</option>
            {% for right in shuffled_rights[question.question_id] %}
            <option value="{{ right }}">{{ right }}</option>
            {% endfor %}
          </select>
        </div>
        {% endfor %}
      </div>
      {% endif %}
    </div>
    {% endfor %}

    <button type="submit" class="btn-submit">{{ ui_strings.submit_test }}</button>
  </form>

  <!-- Results section (hidden until submit) -->
  <div id="results" class="results-section" style="display: none;">
    <h2>{{ ui_strings.result }}: <span id="score-percent"></span>%</h2>
    <p id="pass-fail-message"></p>
    <div id="review-section"></div>
  </div>
</div>

<script>
(function() {
  "use strict";
  
  // Answer key injected from Python
  var ANSWERS = {{ answers_json | safe }};
  var MASTERY_PCT = 80;
  var TOTAL = ANSWERS.length;
  
  SCORM.init();
  SCORM.setStatus("incomplete");
  
  // Handle TF selection
  document.querySelectorAll('.tf-btn').forEach(function(btn) {
    btn.addEventListener('click', function() {
      var parent = this.closest('.tf-options');
      parent.querySelectorAll('.tf-btn').forEach(function(b) {
        b.classList.remove('selected');
      });
      this.classList.add('selected');
    });
  });
  
  // Form submission
  document.getElementById('test-form').addEventListener('submit', function(e) {
    e.preventDefault();
    var correct = 0;
    
    ANSWERS.forEach(function(ans, idx) {
      var card = document.querySelector('[data-question-index="' + idx + '"]');
      var isCorrect = false;
      var response = "";
      
      if (ans.type === "mcq") {
        var selected = card.querySelector('input[type="radio"]:checked');
        if (selected) {
          response = selected.value;
          isCorrect = (response === ans.correct_option_id);
        }
      } else if (ans.type === "true_false") {
        var btn = card.querySelector('.tf-btn.selected');
        if (btn) {
          response = btn.getAttribute('data-value');
          isCorrect = (response === ans.correct_answer);
        }
      } else if (ans.type === "matching") {
        var selects = card.querySelectorAll('select');
        var responses = [];
        var allCorrect = true;
        selects.forEach(function(sel, si) {
          responses.push(sel.value);
          if (sel.value !== ans.correct_pairs[si]) allCorrect = false;
        });
        response = responses.join(",");
        isCorrect = allCorrect;
      }
      
      if (isCorrect) correct++;
      
      // Report to LMS
      SCORM.setInteraction(
        idx,
        "q_" + idx,
        ans.scorm_type,  // "choice", "true-false", "matching"
        String(response),
        isCorrect ? "correct" : "wrong"
      );
    });
    
    var pct = Math.round((correct / TOTAL) * 100);
    var passed = pct >= MASTERY_PCT;
    
    // Show results
    document.getElementById('test-form').style.display = 'none';
    document.getElementById('results').style.display = 'block';
    document.getElementById('score-percent').textContent = pct;
    document.getElementById('pass-fail-message').textContent = passed ? 
      "{{ ui_strings.test_passed }}" : "{{ ui_strings.test_failed }}";
    
    // Report final score
    SCORM.setScore(correct, TOTAL);
    SCORM.setStatus(passed ? "passed" : "failed");
  });
  
  window.addEventListener('beforeunload', function() {
    SCORM.finish();
  });
})();
</script>

</body>
</html>
```

### Quality Rating Integration in Generator

```python
# Source: Extension to assessment/generator.py for PIPE-03

QUALITY_RATING_PROMPT = """
After generating the question, rate its quality on a scale of 1-5:
- 5 = Excellent: clear, unambiguous, directly tests the learning objective
- 4 = Good: clear, tests the objective with minor phrasing issues
- 3 = Acceptable: tests the objective but has some ambiguity
- 2 = Poor: confusing or doesn't clearly test the objective
- 1 = Invalid: broken, nonsensical, or completely off-topic

Return quality_score as a float between 1.0 and 5.0.
"""

# Update JSON schema to include quality_score
ASSESSMENT_JSON_SCHEMA_WITH_QUALITY = {
    # ... existing schema ...
    "properties": {
        # ... existing properties ...
        "quality_score": {
            "type": "number",
            "minimum": 1.0,
            "maximum": 5.0,
            "description": "Quality rating 1-5"
        }
    }
}

# In _convert_to_question_bank_format(), use real quality_score instead of 3.0 placeholder
```

## Translation Strings Needed

### Russian (ru.yaml)

```yaml
assessment_test:
  start_test: "Начать тест"
  submit_test: "Отправить тест"
  question_x_of_y: "Вопрос {current} из {total}"
  test_passed: "Тест пройден"
  test_failed: "Тест не пройден"
  result: "Результат"
  correct_count: "Правильных ответов: {correct} из {total}"
  review_answers: "Проверка ответов"
  select_option: "Выберите вариант"
  true_label: "Верно"
  false_label: "Неверно"
  module_test_title: "Проверочный тест модуля"
```

### Kazakh (kk.yaml)

```yaml
assessment_test:
  start_test: "Тестті бастау"
  submit_test: "Тестті жіберу"
  question_x_of_y: "Сұрақ {current} / {total}"
  test_passed: "Тест сәтті өтілді"
  test_failed: "Тест сәтсіз аяқталды"
  result: "Нәтиже"
  correct_count: "Дұрыс жауаптар: {correct} / {total}"
  review_answers: "Жауаптарды тексеру"
  select_option: "Нұсқаны таңдаңыз"
  true_label: "Дұрыс"
  false_label: "Қате"
  module_test_title: "Модульді тексеру тесті"
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Combined lesson+assessment SCO | Separate SCO types | Phase 6 | Better LMS tracking, independent mastery scores |
| Lesson-level assessment | Module-level tests | Phase 6 | Better coverage of module content |
| Single question generation | 3-pass generation | Phase 5 | More variety, better question bank |
| Hardcoded questions | Random selection from bank | Phase 6 | Different tests each attempt |
| Placeholder quality (3.0) | LLM-rated quality | Phase 6 | Analytics on question quality |

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Jinja2 | Template rendering | ✓ | 3.1.x | — |
| markdown | Content HTML conversion | ✓ | 3.6.x | — |
| Question Bank DB | Question storage | ✓ | SQLite | — |
| SCORM API JS | LMS communication | ✓ | Existing | — |
| Translations (ru/kk) | UI localization | ✓ | Existing | Default to ru |

**No missing dependencies with no fallback identified.**

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x with pytest-asyncio |
| Config file | tests/conftest.py |
| Quick run | `pytest tests/scorm/ -x` |
| Full suite | `pytest tests/ -x` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | Wave 0 |
|--------|----------|-----------|-------------------|--------|
| SCO-01 | LessonSCO has no navigation | unit | `pytest tests/scorm/test_templates.py::test_lesson_no_navigation -x` | Need |
| SCO-01 | LessonSCO has no assessment | unit | `pytest tests/scorm/test_templates.py::test_lesson_content_only -x` | Need |
| SCO-02 | ModuleTestSCO renders 10 questions | integration | `pytest tests/scorm/test_assessment_sco.py -x` | Need |
| SCO-06 | 80% mastery score enforced | unit | `pytest tests/scorm/test_mastery_score.py -x` | Need |
| TMPL-01 | Navigation removed from lesson.html.j2 | unit | `pytest tests/scorm/test_templates.py -x` | Need |
| TMPL-03 | Bookmark tracking works | unit | `pytest tests/scorm/test_scorm_api.py -x` | Need |
| PIPE-03 | Quality scores populated | integration | `pytest tests/question_bank/test_quality_scoring.py -x` | Need |

### Wave 0 Gaps
- [ ] `tests/scorm/test_templates.py` — verify navigation removal
- [ ] `tests/scorm/test_assessment_sco.py` — ModuleTestSCO rendering
- [ ] `tests/scorm/test_mastery_score.py` — 80% threshold calculation
- [ ] `tests/question_bank/test_quality_scoring.py` — quality rating integration

## Open Questions

1. **Question Selection Algorithm for Module Tests**
   - What we know: Need 10 questions (5 MCQ + 3 TF + 2 Matching) per module test
   - What's unclear: Exact selection algorithm — random, stratified by lesson, or round-robin?
   - Recommendation: Implement simple stratified random: select proportionally from all module lessons, ensuring type counts met

2. **Assessment Template HTML/CSS Structure**
   - What we know: Single-page layout, delayed feedback
   - What's unclear: Exact visual design of question cards, results section
   - Recommendation: Follow existing lesson.html.j2 styling patterns for consistency

3. **Quality Score Usage**
   - What we know: Store 1-5 float in quality_score field
   - What's unclear: Whether to implement filtering threshold in Phase 6 or defer to Phase 7
   - Recommendation: Store only (per D-14 "for information only"), filtering in Phase 7

## Sources

### Primary (HIGH confidence)
- `src/scorm_agents/scorm/packager.py` — Current packaging logic and HtmlRenderer signature
- `src/scorm_agents/scorm/renderer.py` — Template rendering patterns
- `src/scorm_agents/scorm/templates/lesson.html.j2` — Current template structure
- `src/scorm_agents/scorm/static/scorm_api.js` — SCORM API implementation
- `src/scorm_agents/question_bank/schema.py` — Question Bank data models
- `src/scorm_agents/question_bank/db.py` — Database queries and CRUD
- `src/scorm_agents/assessment/generator.py` — 3-pass generation pattern
- `src/scorm_agents/translations/ru.yaml` & `kk.yaml` — Localization patterns

### Secondary (MEDIUM confidence)
- SCORM.com Run-Time Reference Chart (https://scorm.com/scorm-explained/technical-scorm/run-time/run-time-reference/) — SCORM 1.2 data model specifications
- `.planning/phases/06-sco-types-templates/06-CONTEXT.md` — User decisions and scope

### Tertiary (LOW confidence)
- None — all findings verified against primary sources

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — All dependencies already in project
- Architecture: HIGH — Clear patterns from existing code
- SCORM 1.2 compliance: HIGH — Based on official SCORM.com reference
- Template structure: MEDIUM — Design decisions at agent's discretion per CONTEXT.md

**Research date:** 2026-04-03
**Valid until:** 2026-05-03 (30 days — stable SCORM 1.2 spec)
