# Phase 7: Manifest & Assessment Integration - Context

**Gathered:** 2026-04-03
**Status:** Ready for planning

<domain>
## Phase Boundary

Complete SCO packaging with manifest updates for separate SCO types (lessons, module tests, final test), random question selection from Question Bank, and deduplication. This phase integrates all prior Question Bank and SCO work into final SCORM 1.2 packages.

**Requirements covered:** SCO-03, SCO-04, SCO-05, TMPL-02, QBANK-04, QBANK-05

**SCO Types to finalize:**
- **LessonSCO** (SCO-01 from Phase 6): Content-only, no assessments, no navigation
- **ModuleTestSCO** (SCO-02 from Phase 6): 10 questions per module, mastery_score=80%
- **FinalTestSCO** (SCO-03): 20 questions from all modules, mastery_score=80%

**Deliverables:**
- Updated manifest.xml with separate SCO items and hierarchy
- Random question selection algorithm with stratified sampling
- Question deduplication (exact match only)
- Complete test assembly during packaging

</domain>

<decisions>
## Implementation Decisions

### Manifest Structure (SCO-04, SCO-05)

- **D-01:** Free navigation (no prerequisites) — users can access any lesson or test in any order
- **D-02:** Manifest hierarchy with separate SCO items:
  ```
  organization/
    module_0/
      M0-L1 (SCO) — lesson, content-only
      M0-L2 (SCO) — lesson, content-only
      M0-TEST (SCO) — module test (10 questions)
    module_1/
      M1-L1 (SCO)
      M1-L2 (SCO)
      M1-TEST (SCO)
    FINAL-TEST (SCO) — comprehensive test (20 questions)
  ```
- **D-03:** No `adlcp:prerequisites` in manifest — LMS displays full tree, navigation unrestricted
- **D-04:** Each SCO has unique identifier following pattern: `item_m{module}_l{lesson}` for lessons, `item_m{module}_test` for module tests, `item_final_test` for final

### Final Test Question Distribution (SCO-03)

- **D-05:** Proportional distribution by number of lessons per module
- **D-06:** Algorithm: quota per module = (lessons_in_module / total_lessons) × 20, rounded, with remainder distributed to largest modules
- **D-07:** Example: 3 modules (2, 3, 1 lessons) → quotas ~6, 10, 4 questions respectively
- **D-08:** Adaptive assembly: if module has insufficient questions, redistribute its quota to other modules proportionally

### Random Question Selection Algorithm (QBANK-04)

- **D-09:** Stratified sampling by question type with target composition:
  - Module test (10 questions): 5 MCQ (50%) + 3 True/False (30%) + 2 Matching (20%)
  - Final test (20 questions): 10 MCQ + 6 True/False + 4 Matching
- **D-10:** Flexible selection with rebalancing: if insufficient questions of one type, supplement with other types to reach total count
- **D-11:** Quality scores ignored for selection — all questions available regardless of quality_score value (used for analytics only)
- **D-12:** Configurable random seed via environment variable `SCORM_QUESTION_SEED` for reproducibility
- **D-13:** Default seed: course_id hash for consistent test generation across re-runs

### Question Deduplication (QBANK-05)

- **D-14:** Exact match only — string comparison of question text
- **D-15:** No semantic similarity deduplication (deferred to future phase — requires proper Qwen3-Embedding configuration with LAST pooling)
- **D-16:** Per-component scope: deduplication applied within each test separately (module tests don't check against other module tests or final test)
- **D-17:** Deduplication during selection: if selected question matches any already-selected in current test, skip and select next random

### Test Assembly Coordination

- **D-18:** Static assembly: questions selected and embedded in HTML during packaging phase
- **D-19:** Selection happens in `package_course()` after all lessons processed
- **D-20:** Module tests: select from questions where `module_id = current_module` in Question Bank
- **D-21:** Final test: select from questions across all modules, respecting per-module quotas
- **D-22:** Edge case handling: if total available questions < required, include all available and log warning

### Assessment Template (TMPL-02)

- **D-23:** Single-page layout: all questions displayed at once, scrollable form
- **D-24:** Sequential numbering (1-10 for module, 1-20 for final)
- **D-25:** One Submit button at bottom
- **D-26:** Delayed feedback: results shown only after submission (score, pass/fail, review)
- **D-27:** SCORM interaction tracking: cmi.interactions.n.* for each question

### the agent's Discretion

- Exact HTML/CSS layout of test.html.j2 (single-page scrollable form)
- Visual design of pass/fail messaging and results review
- Specific random number generator implementation (Python random vs numpy)
- Exact algorithm for distributing remainder questions when rounding quotas
- Error message wording when insufficient questions in bank
- Whether to cache selected questions for potential regeneration

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Phase 7 Requirements
- `.planning/REQUIREMENTS.md` § SCO-03 — FinalTestSCO requirements
- `.planning/REQUIREMENTS.md` § SCO-04 — Separate manifest items requirements
- `.planning/REQUIREMENTS.md` § SCO-05 — Manifest hierarchy requirements
- `.planning/REQUIREMENTS.md` § TMPL-02 — Assessment template requirements
- `.planning/REQUIREMENTS.md` § QBANK-04 — Random question selection requirements
- `.planning/REQUIREMENTS.md` § QBANK-05 — Question deduplication requirements

### Prior Phase Context (Carry Forward)
- `.planning/phases/05-question-bank-infrastructure/05-CONTEXT.md` — Question Bank schema, 3-pass generation (D-01 to D-12)
- `.planning/phases/06-sco-types-templates/06-CONTEXT.md` — LessonSCO, ModuleTestSCO, quality scoring (D-01 to D-21)
- `.planning/phases/05-question-bank-infrastructure/05-CONTEXT.md` § D-09 — Module as sub-graph pattern for sequencing

### Existing SCORM Implementation
- `src/scorm_agents/scorm/manifest.py` — Current manifest generation (single SCO per lesson)
- `src/scorm_agents/scorm/packager.py` — SCORM packaging logic
- `src/scorm_agents/scorm/renderer.py` — HTML rendering patterns
- `src/scorm_agents/scorm/templates/` — Jinja2 templates (lesson.html.j2 to be extended)

### Question Bank Schema
- `src/scorm_agents/question_bank/schema.py` — Question dataclasses
- `src/scorm_agents/question_bank/db.py` — Database queries for question retrieval
- `src/scorm_agents/question_bank/storage.py` — Batch storage operations

### Configuration
- `.planning/codebase/STACK.md` — SCORM 1.2 technology constraints
- `.planning/codebase/CONVENTIONS.md` — Python patterns, Jinja2 conventions

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets

- **Manifest generator** (`src/scorm_agents/scorm/manifest.py`):
  - `generate_manifest()` — extend to support separate SCO items for lessons, module tests, final test
  - Current structure: module_item → lesson_items — need to add test items per module
  - XML namespace handling already configured for adlcp:masteryscore

- **SCORM Packager** (`src/scorm_agents/scorm/packager.py`):
  - `package_course()` — main entry point
  - Lesson iteration pattern — insert test generation after each module's lessons
  - Flattened lesson_files list — similar pattern needed for test files

- **Question Bank Storage** (`src/scorm_agents/question_bank/db.py`, `src/scorm_agents/question_bank/storage.py`):
  - Query by module_id for module test assembly
  - Query all questions for final test assembly
  - Filter by question_type for stratified selection

### Established Patterns

- **Manifest XML:** ElementTree with registered namespaces, pretty-printed output
- **File naming:** `m{module}_l{lesson}.html` for lessons, `m{module}_test.html` for module tests, `final_test.html` for final
- **Resource identifiers:** `res_m{module}_l{lesson}` pattern — extend to `res_m{module}_test`, `res_final_test`

### Integration Points

- **Manifest:** Add ModuleTestSCO and FinalTestSCO items alongside existing LessonSCO items
- **Packager:** Insert test generation loop after lesson rendering, before ZIP creation
- **Renderer:** Create `render_test()` function or extend `create_renderer()` with sco_type parameter
- **Templates:** Create new `test.html.j2` for assessment SCOs (distinct from lesson.html.j2)

### Files to Modify/Create

1. `src/scorm_agents/scorm/manifest.py` — Add separate SCO items for tests, update hierarchy
2. `src/scorm_agents/scorm/packager.py` — Add test assembly logic, question selection
3. `src/scorm_agents/scorm/renderer.py` — Add test rendering function
4. `src/scorm_agents/scorm/templates/test.html.j2` — NEW: Assessment template
5. `src/scorm_agents/question_bank/selection.py` — NEW: Random selection algorithm with stratified sampling
6. `src/scorm_agents/config.py` — Add `question_seed` setting for reproducibility

</code_context>

<specifics>
## Specific Requirements

### Manifest Structure (SCO-04, SCO-05)

**Required XML structure:**
```xml
<organization identifier="org_default">
  <title>{course_title}</title>
  
  <!-- Module 1 -->
  <item identifier="module_0" isvisible="true">
    <title>Module 1 Title</title>
    <item identifier="item_m0_l0" identifierref="res_m0_l0" isvisible="true">
      <title>Lesson 1.1</title>
    </item>
    <item identifier="item_m0_l1" identifierref="res_m0_l1" isvisible="true">
      <title>Lesson 1.2</title>
    </item>
    <item identifier="item_m0_test" identifierref="res_m0_test" isvisible="true">
      <title>Module 1 Test</title>
      <adlcp:masteryscore>80</adlcp:masteryscore>
    </item>
  </item>
  
  <!-- Module 2 -->
  <item identifier="module_1" ...>...</item>
  
  <!-- Final Test -->
  <item identifier="item_final_test" identifierref="res_final_test" isvisible="true">
    <title>Final Test</title>
    <adlcp:masteryscore>80</adlcp:masteryscore>
  </item>
</organization>
```

### Random Selection Algorithm Details

**Stratified sampling with rebalancing:**
```python
# Target composition for module test (10 questions)
target = {'mcq': 5, 'true_false': 3, 'matching': 2}

# Selection with fallback
selected = []
for qtype, count in target.items():
    available = query_by_type(module_id, qtype)
    if len(available) >= count:
        selected.extend(random.sample(available, count))
    else:
        # Take all available of this type
        selected.extend(available)
        # Redistribute deficit to other types proportionally
        deficit = count - len(available)
        # ... redistribute logic

# Deduplication (exact match)
final = []
seen_texts = set()
for q in selected:
    if q.question_text not in seen_texts:
        final.append(q)
        seen_texts.add(q.question_text)
```

### Configurable Seed Implementation

**Environment-based seed:**
- `SCORM_QUESTION_SEED=auto` — use course_id hash (default)
- `SCORM_QUESTION_SEED=random` — new random each run
- `SCORM_QUESTION_SEED=12345` — fixed seed for reproducibility

</specifics>

<deferred>
## Deferred Ideas

### Semantic Deduplication (v1.4+)

- Semantic similarity deduplication with 0.85 threshold
- Requires proper Qwen3-Embedding configuration:
  - vLLM with `--override-pooler-config '{"pooling_type": "LAST", "normalize": true}'`
  - Instruct prefix for queries: `"Instruct: Find similar questions\nQuery:{text}"`
- Deferred due to embedding service configuration complexity

### Enhanced Test Features (v1.4+)

- Paginated test interface (if single-page proves problematic)
- Configurable mastery scores per course
- Question difficulty calibration and filtering
- Time limits per test
- Question randomization per user session (dynamic vs static)

### Analytics Integration (v1.4+)

- Question usage analytics via `used_in_tests` counter
- Question quality score aggregation and reporting
- Difficult question identification (low success rate)

### Reviewed Todos (not folded)

None — no pending todos matched Phase 7 scope.

</deferred>

---

*Phase: 07-manifest-assessment-integration*
*Context gathered: 2026-04-03*
