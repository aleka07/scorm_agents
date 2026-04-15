# Requirements: SCORM Agents — v1.3 Question Bank & Separate Assessment SCOs

**Milestone:** v1.3 — Question Bank & Assessment SCOs
**Defined:** 2026-04-03
**Core Value:** Users receive SCORM courses with comprehensive assessment coverage via Question Bank, separate SCO types for lessons and assessments, and randomized test generation.

---

## Question Bank Requirements

### QBANK-01: Question Bank SQLite Table Schema
Create database schema for storing question variations with proper indexing.

**Must Support:**
- Multiple question types (MCQ, True/False, Matching)
- 3+ variations per learning objective
- Metadata: lesson_id, module_id, course_id, difficulty, question_type, quality_score
- Fast lookup by lesson_id and module_id
- Brownfield migration from existing schema

**Acceptance:**
- Table exists with all required columns
- Indexes on lesson_id, module_id, course_id
- Migration tested on fresh and existing databases

### QBANK-02: 3-Pass Question Generation
Implement multi-pass generation strategy for each lesson.

**Must Support:**
- 3 distinct generation passes per lesson
- Each pass targets different aspects (recall, application, analysis)
- Variation in question stem phrasing
- Variation in distractor generation for MCQ
- Language consistency (ru/kk per user selection)

**Acceptance:**
- Each lesson generates 3× questions per learning objective
- All variations stored in Question Bank
- No identical questions (exact match) within same lesson

### QBANK-03: Question Storage with Metadata
Store all generated questions with searchable metadata.

**Metadata Fields:**
- `question_id`: UUID primary key
- `lesson_id`: Foreign key to lesson
- `module_id`: Foreign key to module
- `course_id`: Foreign key to course
- `question_type`: enum (mcq, true_false, matching)
- `difficulty`: enum (easy, medium, hard)
- `quality_score`: float (0-5, LLM-rated)
- `question_text`: Full question text
- `correct_answer`: Serialized correct answer
- `distractors`: Serialized distractors (for MCQ)
- `created_at`: Timestamp
- `used_in_tests`: Counter (how many times selected)

**Acceptance:**
- All fields populated during generation
- JSON serialization for complex fields
- Retrieval by any metadata field

### QBANK-04: Random Question Selection
Implement selection algorithm for test generation.

**Must Support:**
- Random selection from lesson's question pool
- Stratified selection by question type (respect test composition rules)
- Exclusion of recently used questions (per module)
- Quality threshold filtering (configurable, default include all)

**Test Composition Rules:**
- Module tests: 10 questions total = 5 MCQ + 3 True/False + 2 Matching
- Final test: 20 questions total = 10 MCQ + 6 True/False + 4 Matching
- Questions drawn proportionally from all lessons in scope

**Acceptance:**
- Selection produces required question type counts
- No duplicate questions in same test
- Random seed for reproducibility (optional)

### QBANK-05: Question Deduplication
Implement deduplication to avoid question repetition.

**Deduplication Levels:**
1. Exact text match (string comparison)
2. Semantic similarity (embedding-based, threshold 0.85)

**Scope:**
- Per-lesson deduplication (during generation)
- Per-module deduplication (during test assembly)

**Acceptance:**
- Identical questions flagged and merged
- Similarity-based deduplication on by default
- Deduplication stats logged

---

## SCO (Sharable Content Object) Requirements

### SCO-01: LessonSCO Type
Create content-only SCO type for lesson content.

**Characteristics:**
- No embedded assessments
- LMS-provided navigation only
- SCORM completion tracking via page views
- No mastery_score (completion-based)

**Output:**
- Separate HTML file per lesson
- No prev/next buttons in template
- Clean content presentation

**Acceptance:**
- Lesson SCOs load in LMS without navigation buttons
- Completion tracked via cmi.core.lesson_status

### SCO-02: ModuleTestSCO Type
Create assessment SCO for module-level tests.

**Characteristics:**
- 10 questions per module test
- mastery_score = 80%
- Randomized question order (optional, configurable)
- Immediate feedback after submission

**Output:**
- HTML with assessment template
- SCORM interaction tracking for each question
- Pass/fail determination

**Acceptance:**
- Module test SCO loads independently
- Score calculation correct (80% = 8/10 correct to pass)
- Results reported to LMS via SCORM API

### SCO-03: FinalTestSCO Type
Create comprehensive final exam SCO.

**Characteristics:**
- 20 questions covering all modules
- mastery_score = 80%
- Questions drawn from all module question banks
- Higher stakes — comprehensive assessment

**Output:**
- Single HTML file for final test
- Question distribution: 10 MCQ, 6 True/False, 4 Matching
- Certificate or completion marker on pass

**Acceptance:**
- Final test draws from all modules
- 80% threshold calculated correctly (16/20 to pass)
- Independent tracking in LMS gradebook

### SCO-04: Separate Manifest Items
Update manifest.xml generator for separate SCO items.

**Structure:**
```xml
<organization>
  <!-- Module 1 -->
  <item identifier="M1"> <!-- Module 1 folder -->
    <item identifier="M1-L1"> <!-- Lesson 1.1 SCO -->
    <item identifier="M1-L2"> <!-- Lesson 1.2 SCO -->
    <item identifier="M1-TEST"> <!-- Module 1 Test SCO -->
  </item>
  
  <!-- Module 2 -->
  <item identifier="M2">
    ...
    <item identifier="M2-TEST">
  </item>
  
  <!-- Final Test -->
  <item identifier="FINAL-TEST">
  </item>
</organization>
```

**Acceptance:**
- Each SCO has separate identifier
- Organization structure clear and navigable
- Prerequisites set appropriately (module test after lessons)

### SCO-05: Manifest Structure Hierarchy
Implement proper manifest structure: lessons → module tests → final test.

**Hierarchy Rules:**
- Lessons grouped under module items
- Module test follows lessons in same module
- Final test at end, after all modules
- No prerequisites for lessons (free navigation)
- Module test prerequisite: all module lessons completed

**Acceptance:**
- LMS displays hierarchy correctly
- Navigation follows intended sequence
- Prerequisites enforced by LMS

### SCO-06: Mastery Score Configuration
Set mastery_score=80% for all assessment SCOs.

**Implementation:**
- mastery_score in manifest <adlcp:masteryscore>
- JavaScript validation in assessment templates
- Pass/fail messaging based on 80% threshold

**Acceptance:**
- Manifest includes mastery_score="80"
- LMS respects mastery threshold
- User sees pass/fail correctly

---

## Template Requirements

### TMPL-01: Remove Navigation from Lesson Template
Remove prev/next lesson buttons from lesson.html.j2.

**Changes:**
- Delete navigation bar HTML/CSS
- Remove prev/next button logic
- Keep LMS-compliant SCORM API calls

**Rationale:**
- LMS provides navigation controls
- Reduces template complexity
- Better SCORM compliance

**Acceptance:**
- Lesson pages show no internal navigation
- LMS navigation controls work correctly

### TMPL-02: Create Assessment Template
Create test.html.j2 for assessment SCOs.

**Features:**
- Question presentation (all types)
- Answer selection/capture
- Submit button with validation
- Results display (score, pass/fail)
- SCORM API integration for interactions

**Localization:**
- Russian/Kazakh UI strings via translation system
- Terminology from glossary (Верно/Неверно, etc.)

**Acceptance:**
- All question types render correctly
- SCORM tracking functional
- UI fully localized

### TMPL-03: LMS Navigation Dependency
Ensure lesson templates rely on LMS navigation exclusively.

**Requirements:**
- No JavaScript navigation between lessons
- cmi.core.lesson_location for bookmarking only
- Exit behavior: return to LMS menu

**Acceptance:**
- Lessons work standalone in LMS
- Navigation handled by LMS, not content

---

## Pipeline Requirements

### PIPE-01: Sequential Module Question Generation
Implement sequential dependency: module tests after lessons complete.

**Workflow:**
1. Generate all lessons in parallel (existing behavior)
2. Wait for all lessons in module to complete
3. Generate module test questions from lesson banks
4. Generate module test SCO

**Coordination:**
- LangGraph state tracks lesson completion
- Module test generation as separate node
- Sequential edge: all lessons → module test

**Acceptance:**
- Module tests only generate after lessons complete
- Question bank populated before test generation
- Pipeline completes without deadlock

### PIPE-02: Real Tests Only (No Mocks)
Ensure question generation uses real LLM calls.

**Requirements:**
- No mock question generators
- Real vLLM calls for all 3 passes
- Real assessment agent (existing)
- Actual question storage in database

**Acceptance:**
- Question bank contains real generated questions
- No placeholder or dummy questions
- Tests verify real generation

### PIPE-03: Question Quality Filtering (Optional)
Add optional quality scoring mechanism.

**Implementation:**
- LLM rates each question 1-5 during generation
- Store quality_score in Question Bank
- Optional filter: exclude questions below threshold
- Default: include all (quality_score for information only)

**Acceptance:**
- Quality scores populated
- Filtering configurable (on/off, threshold)
- Stats on quality distribution available

---

## Testing Requirements

### TEST-09: Question Bank E2E Tests
End-to-end tests verifying question bank functionality.

**Test Scenarios:**
- Real document → question generation → bank storage
- 3-pass generation produces variations
- Deduplication merges similar questions
- Random selection produces valid test sets

**Acceptance:**
- Tests use real documents
- Tests use real LLM calls
- Database state verified

### TEST-10: Random Selection Tests
Verify random selection algorithm correctness.

**Test Scenarios:**
- Selection produces correct question type counts
- No duplicates in selected set
- Stratified sampling works (proportional representation)
- Edge case: insufficient questions in bank

**Acceptance:**
- Statistical distribution verified over multiple runs
- Edge cases handled gracefully
- Reproducible with seed (if implemented)

### TEST-11: Separate SCO LMS Integration Tests
Verify separate SCOs load correctly in LMS.

**Test Scenarios:**
- Package imports into Chamilo
- Lesson SCOs display without navigation
- Assessment SCOs track scores correctly
- Mastery score 80% respected

**Acceptance:**
- Manual LMS test checklist
- SCORM API calls verified
- Gradebook integration functional

---

## Out of Scope

| Feature | Reason |
|---------|--------|
| xAPI support | SCORM 1.2 sufficient, defer to future |
| Adaptive questioning | Complex algorithm, v1.4 candidate |
| Manual question curation UI | Bot-only for now |
| External question formats (QTI, etc.) | Internal storage only |
| Real-time analytics dashboard | LMS provides tracking |
| Video/audio questions | Text-only focus for v1.3 |
| Question preview before generation | Automatic generation only |
| User-defined question counts | Fixed counts per test type |

---

## Traceability Matrix

| Requirement | Phase | Status |
|-------------|-------|--------|
| QBANK-01 | Phase 5 | Pending |
| QBANK-02 | Phase 5 | Pending |
| QBANK-03 | Phase 5 | Pending |
| QBANK-04 | Phase 6 | Complete |
| QBANK-05 | Phase 6 | Complete |
| SCO-01 | Phase 6 | Complete |
| SCO-02 | Phase 6 | Complete |
| SCO-03 | Phase 7 | Pending |
| SCO-04 | Phase 7 | Complete |
| SCO-05 | Phase 7 | Complete |
| SCO-06 | Phase 6 | Complete |
| TMPL-01 | Phase 6 | Complete |
| TMPL-02 | Phase 7 | Pending |
| TMPL-03 | Phase 6 | Complete |
| PIPE-01 | Phase 5 | Pending |
| PIPE-02 | Phase 5 | Pending |
| PIPE-03 | Phase 6 | Pending |
| TEST-09 | Phase 8 | Complete |
| TEST-10 | Phase 8 | Complete |
| TEST-11 | Phase 8 | Pending |

**Coverage:**
- v1.3 requirements: 20 total
- Mapped to phases: 20
- Unmapped: 0 ✓

---

*Last updated: 2026-04-03 — v1.3 milestone initialization*
