# Research: Question Bank Patterns for SCORM Assessment

**Milestone:** v1.3 Question Bank & Assessment SCOs  
**Date:** 2026-04-03  
**Status:** Reference document for phase planning

---

## 1. Question Bank Data Models

### 1.1 Core Entity: Question

Common fields across assessment systems:

```
question_id (UUID/PK)
course_id (FK)
module_id (FK)  
lesson_id (FK)
question_type (enum: mcq, true_false, matching, fill_blank)
difficulty (enum: easy, medium, hard OR int 1-5)
question_text (text)
correct_answer (jsonb - varies by type)
distractors (jsonb - for mcq)
metadata (jsonb - source, tags, bloom_level)
quality_score (float 0-5, optional)
usage_count (int - times used in tests)
created_at (timestamp)
updated_at (timestamp)
```

### 1.2 Variation Storage Strategies

**Strategy A: Single Table with Variations Array**
- Store variations as JSON array in question record
- Pros: Simple retrieval, atomic
- Cons: Query complexity, indexing challenges

**Strategy B: Separate Variations Table**
- Base questions + variations linked by parent_id
- Pros: Clean normalization, easy filtering
- Cons: Join overhead

**Strategy C: Duplicate Records with Variation Metadata** ⭐ RECOMMENDED
- Each variation is full question record
- Add `variation_of` field linking to canonical question
- Add `variation_index` (1, 2, 3) for tracking
- Pros: Simple queries, flexible filtering, easy deduplication
- Cons: Slightly more storage

**v1.3 Decision:** Use Strategy C — each 3-pass generation creates separate records with `variation_of` and `variation_number` fields.

---

## 2. Multi-Pass Generation Patterns

### 2.1 Pass Strategies

**Cognitive Level Progression:**
- Pass 1: Remember/Understand (factual recall)
- Pass 2: Apply/Analyze (scenario-based)
- Pass 3: Evaluate/Create (critical thinking)

**Variation Dimensions:**
- Pass 1: Direct question from content
- Pass 2: Paraphrased question, different distractors
- Pass 3: Applied scenario, same concept

### 2.2 Prompt Engineering for Variation

```
Pass 1: "Generate a straightforward question testing [objective]"
Pass 2: "Generate a question testing [objective] in a workplace scenario"
Pass 3: "Generate a question testing [objective] requiring comparison of alternatives"
```

### 2.3 Parallel vs Sequential Generation

**Parallel (Faster):**
- Fire 3 LLM calls simultaneously
- Race condition risk for duplicate questions
- Requires post-generation deduplication

**Sequential (Better Quality):**
- Pass N+1 can reference Pass N output
- Avoids exact duplicates naturally
- Slower but more controlled

**v1.3 Decision:** Start with sequential for quality, profile for performance, consider parallel optimization later.

---

## 3. Deduplication Strategies

### 3.1 Exact Match Deduplication

```python
def exact_deduplicate(questions):
    seen = set()
    unique = []
    for q in questions:
        key = normalize(q.question_text)
        if key not in seen:
            seen.add(key)
            unique.append(q)
    return unique

def normalize(text):
    # lowercase, remove punctuation, normalize whitespace
    return ' '.join(text.lower().split())
```

**Pros:** Fast, deterministic, catches obvious duplicates  
**Cons:** Misses semantic duplicates (paraphrases)

### 3.2 Semantic Similarity Deduplication

```python
def semantic_deduplicate(questions, threshold=0.85):
    embeddings = model.encode([q.question_text for q in questions])
    # pairwise cosine similarity
    # cluster questions above threshold
    # pick representative from each cluster
```

**Pros:** Catches paraphrased duplicates  
**Cons:** Requires embeddings, slower, threshold tuning

### 3.3 Hybrid Approach ⭐ RECOMMENDED

1. **Exact match dedup** (fast filter)
2. **Semantic dedup** on remaining (quality filter)
3. **Per-module scope** (not global — allows reuse across modules)

**v1.3 Decision:** Implement both: exact match during generation, semantic similarity during test assembly.

---

## 4. Random Selection Algorithms

### 4.1 Simple Random
```python
def select_random(questions, count):
    return random.sample(questions, count)
```

### 4.2 Stratified Random ⭐ RECOMMENDED

Ensure representation across dimensions:

```python
def select_stratified(questions, type_counts, difficulty_mix=None):
    """
    type_counts: {'mcq': 5, 'true_false': 3, 'matching': 2}
    """
    selected = []
    for qtype, count in type_counts.items():
        pool = [q for q in questions if q.type == qtype]
        selected.extend(random.sample(pool, min(count, len(pool))))
    return selected
```

### 4.3 Proportional Representation

Select questions proportional to lesson coverage:

```python
def select_proportional(lessons, total_count):
    """Each lesson contributes proportionally to test"""
    per_lesson = total_count // len(lessons)
    selected = []
    for lesson in lessons:
        pool = get_questions(lesson)
        selected.extend(random.sample(pool, min(per_lesson, len(pool))))
    return selected
```

**v1.3 Decision:** Use stratified random with proportional representation for final test.

---

## 5. SCORM 1.2 SCO Patterns

### 5.1 SCO Types in SCORM 1.2

SCORM 1.2 supports multiple SCOs in a single package:

```xml
<organization>
  <item identifier="lesson-1">
    <title>Lesson 1</title>
    <item identifier="sco-1-1" identifierref="resource-1-1">
      <title>Section 1.1</title>
    </item>
  </item>
</organization>
```

### 5.2 Assessment SCO Specifics

**Required for Assessment SCOs:**
- `cmi.core.score.raw` — raw score
- `cmi.core.score.min` — min score (0)
- `cmi.core.score.max` — max score (question count)
- `cmi.core.lesson_status` — "passed", "failed", "completed"
- `cmi.core.exit` — "" (empty for normal exit)
- `adlcp:masteryscore` — passing threshold (80)

**Interaction Tracking (Optional but Recommended):**
- `cmi.interactions.n.id` — question identifier
- `cmi.interactions.n.type` — "choice", "true-false", "matching"
- `cmi.interactions.n.correct_responses` — correct answer pattern
- `cmi.interactions.n.student_response` — user's answer
- `cmi.interactions.n.result` — "correct" or "incorrect"

### 5.3 Navigation Patterns

**SCO-Controlled Navigation (Old Pattern):**
- SCO calls `LMSTerminate()` then LMS launches next SCO
- Requires prev/next buttons in content

**LMS-Controlled Navigation (Recommended):**
- SCO focuses on content presentation
- LMS provides table of contents / navigation
- SCO signals completion, LMS handles flow

**v1.3 Decision:** Adopt LMS-controlled navigation — remove prev/next from lessons.

---

## 6. Test Composition Patterns

### 6.1 Fixed Composition

Module Test: 10 questions (fixed types)
- 5 MCQ
- 3 True/False  
- 2 Matching

Final Test: 20 questions (fixed types)
- 10 MCQ
- 6 True/False
- 4 Matching

### 6.2 Flexible Composition

Allow configuration per course:
```yaml
test_composition:
  module_test:
    total: 10
    mcq: 50%      # 5 questions
    true_false: 30%  # 3 questions
    matching: 20%    # 2 questions
  final_test:
    total: 20
    mcq: 50%
    true_false: 30%
    matching: 20%
```

**v1.3 Decision:** Start with fixed composition (simpler), add flexible config in v1.4.

---

## 7. Quality Scoring Approaches

### 7.1 LLM Self-Assessment

```
Rate this question 1-5 on:
- Clarity (is the question unambiguous?)
- Relevance (does it test the learning objective?)
- Difficulty calibration (is it appropriately leveled?)
- Distractor quality (are wrong answers plausible?)
```

### 7.2 Statistical Quality

Post-deployment metrics:
- Item difficulty (% correct)
- Discrimination index (correlation with total score)
- Distractor analysis (frequency of each choice)

**v1.3 Decision:** Implement LLM self-assessment during generation, store score for future filtering. Statistical quality deferred to v1.4.

---

## 8. Storage & Performance

### 8.1 SQLite for v1.3

**Schema:**
```sql
CREATE TABLE questions (
    question_id TEXT PRIMARY KEY,
    course_id TEXT NOT NULL,
    module_id TEXT NOT NULL,
    lesson_id TEXT NOT NULL,
    variation_of TEXT,  -- null if canonical
    variation_number INTEGER,  -- 1, 2, 3
    question_type TEXT CHECK(question_type IN ('mcq','true_false','matching')),
    difficulty TEXT CHECK(difficulty IN ('easy','medium','hard')),
    question_text TEXT NOT NULL,
    correct_answer TEXT NOT NULL,  -- JSON
    distractors TEXT,  -- JSON for MCQ
    quality_score REAL,
    usage_count INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (variation_of) REFERENCES questions(question_id)
);

CREATE INDEX idx_lesson ON questions(lesson_id);
CREATE INDEX idx_module ON questions(module_id);
CREATE INDEX idx_course ON questions(course_id);
CREATE INDEX idx_type ON questions(question_type);
```

**Estimated Storage:**
- 100 courses × 10 modules × 5 lessons × 3 objectives × 3 variations = 45,000 questions
- ~2KB per question = ~90MB (acceptable for SQLite)

### 8.2 Migration Strategy

**Brownfield Path:**
```sql
-- Migration: Add questions table
-- Existing jobs table unaffected
-- New column in jobs: question_generation_status
```

**Fresh Install:**
- Create full schema on init_db()

---

## 9. Integration with Existing Architecture

### 9.1 Current Pipeline (v1.2)

```
Upload → Ingestion → Architect → Parallel Lessons → Assessment → Package
```

### 9.2 v1.3 Pipeline

```
Upload → Ingestion → Architect → Parallel Lessons → 
  ↓ (lessons populate question bank)
Sequential Module Tests → Final Test → Package
```

**Key Change:** Module test generation as separate LangGraph node after lesson completion.

### 9.3 State Management

```python
class PipelineState(TypedDict):
    # ... existing fields
    lesson_results: list[LessonResult]
    question_bank_populated: bool  # new
    module_test_results: list[TestResult]  # new
    final_test_result: TestResult | None  # new
```

---

## 10. Decision Summary

| Area | Decision | Rationale |
|------|----------|-----------|
| Variation storage | Strategy C (duplicate records) | Simple queries, flexible |
| Generation order | Sequential 3-pass | Quality over speed |
| Deduplication | Exact + semantic hybrid | Catches all duplicates |
| Selection | Stratified random | Balanced test composition |
| Navigation | LMS-controlled | SCORM best practice |
| Test composition | Fixed (10/20 questions) | Simpler v1 implementation |
| Quality scoring | LLM self-assessment | Quick to implement |
| Storage | SQLite (existing) | No new dependencies |

---

*Research document for v1.3 phase planning*
*Last updated: 2026-04-03*
