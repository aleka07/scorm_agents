# Phase 7: Manifest & Assessment Integration - Research

**Researched:** 2026-04-03
**Domain:** SCORM 1.2 Manifest Structure, Random Question Selection, Deduplication
**Confidence:** HIGH

## Summary

This research covers the implementation of Phase 7: Manifest & Assessment Integration, which integrates Question Bank and SCO types into complete SCORM 1.2 packages. Key focus areas are: (1) SCORM 1.2 manifest updates supporting separate SCO items with mastery scores, (2) random question selection with stratified sampling and rebalancing, (3) exact-match deduplication, and (4) test assembly coordination during packaging.

**Primary recommendation:** Use Python's `random` module with configurable seed (not numpy) for simplicity and portability. Implement stratified sampling with proportional rebalancing when quotas can't be met. Apply deduplication per-test using normalized string comparison (strip whitespace, lowercase). Free navigation (no prerequisites) is confirmed as the correct SCORM 1.2 pattern for this use case.

---

## User Constraints (from CONTEXT.md)

### Locked Decisions

| ID | Decision | Impact on Phase 7 |
|----|----------|-------------------|
| D-01 | Free navigation (no prerequisites) | Manifest has no `adlcp:prerequisites` elements — users access any SCO in any order |
| D-02 | Manifest hierarchy with modules, lessons, tests | Organization: module_item → [lesson_items] + test_item, with final_test at root |
| D-04 | SCO identifier pattern: `item_m{module}_l{lesson}`, `item_m{module}_test`, `item_final_test` | Must update manifest.py to use these patterns |
| D-05 | Final test proportional distribution by lesson count | Quota per module = (lessons_in_module / total_lessons) × 20, rounded, remainder to largest modules |
| D-09 | Stratified sampling by type with target composition | Module: 5 MCQ + 3 T/F + 2 Matching; Final: 10 MCQ + 6 T/F + 4 Matching |
| D-10 | Rebalancing when insufficient questions of one type | Supplement with other types proportionally to reach total count |
| D-14 | Exact match deduplication only (string comparison) | No semantic similarity in Phase 7 — deferred to future |
| D-16 | Per-component deduplication scope | Deduplication within each test separately; no cross-test checking |
| D-18 | Static assembly during packaging | Questions selected and embedded in HTML during `package_course()` |
| D-23 | Single-page assessment layout | All questions displayed at once, scrollable form |

### the agent's Discretion

| Area | Options to Research |
|------|---------------------|
| HTML/CSS layout | Single-page scrollable form with delayed feedback |
| Random number generator | Python `random` vs `numpy.random` |
| Remainder distribution algorithm | When quotas don't sum exactly to target |
| Error message wording | When insufficient questions in bank |
| Question caching | Whether to cache selected questions for regeneration |

### Deferred Ideas (OUT OF SCOPE)

- Semantic similarity deduplication (requires Qwen3-Embedding with LAST pooling)
- Paginated test interface
- Configurable mastery scores per course
- Question difficulty filtering by quality_score
- Time limits per test
- Per-session question randomization

---

## Standard Stack

### Core
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| Python `random` | stdlib | Random selection with seed | Simple, portable, sufficient for non-cryptographic use |
| `xml.etree.ElementTree` | stdlib | Manifest XML generation | Already used in `manifest.py`, no external deps |
| `hashlib` | stdlib | Seed generation from course_id | Deterministic hash for reproducibility |

### Supporting
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| `jinja2` | 3.x | Assessment template rendering | Rendering `test.html.j2` for test SCOs |

### Not Using
| Instead of | Could Use | Tradeoff |
|------------|-------------|----------|
| `numpy.random` | Python `random` | numpy adds dependency for simple sampling use case |
| `pandas` | native Python | Heavy dependency, overkill for this selection logic |

---

## Architecture Patterns

### Recommended Project Structure

```
src/scorm_agents/
├── scorm/
│   ├── manifest.py          # Updated: generate_manifest() with separate SCO items
│   ├── packager.py          # Updated: package_course() with test assembly
│   ├── renderer.py          # Updated: add test renderer
│   └── templates/
│       ├── lesson.html.j2   # Modified: navigation removed (Phase 6)
│       └── test.html.j2     # NEW: assessment template
├── question_bank/
│   ├── selection.py         # NEW: random selection algorithm
│   └── ... (existing)
└── config.py                # Updated: add question_seed setting
```

### Pattern 1: Separate SCO Items in Manifest

**What:** Each lesson, module test, and final test is a separate `<item>` with its own `<resource>`.

**When to use:** When LMS needs to track completion/scoring separately per SCO.

**Example:**
```python
# Source: CONTEXT.md D-02, D-04
# Organization hierarchy:
# organization/
#   module_0/
#     M0-L1 (SCO) — lesson
#     M0-L2 (SCO) — lesson
#     M0-TEST (SCO) — module test
#   FINAL-TEST (SCO) — comprehensive test

# XML structure per CONTEXT.md:
# <item identifier="module_0" isvisible="true">
#   <title>Module 1</title>
#   <item identifier="item_m0_l0" identifierref="res_m0_l0">
#     <title>Lesson 1.1</title>
#   </item>
#   <item identifier="item_m0_l1" identifierref="res_m0_l1">
#     <title>Lesson 1.2</title>
#   </item>
#   <item identifier="item_m0_test" identifierref="res_m0_test">
#     <title>Module 1 Test</title>
#     <adlcp:masteryscore>80</adlcp:masteryscore>
#   </item>
# </item>
```

### Pattern 2: Stratified Sampling with Rebalancing

**What:** Select questions by type with quotas, redistribute deficits proportionally.

**When to use:** When you need specific question type composition but may have insufficient questions.

**Pseudocode (from CONTEXT.md D-09, D-10):**
```python
# Source: CONTEXT.md D-09, D-10
# Target: Module test (10): 5 MCQ + 3 T/F + 2 Matching
#         Final test (20): 10 MCQ + 6 T/F + 4 Matching

import random
from typing import Literal

def select_questions_stratified(
    questions_by_type: dict[QuestionType, list[Question]],
    target: dict[QuestionType, int],
    seed: int | None = None
) -> list[Question]:
    """Stratified sampling with proportional rebalancing."""
    rng = random.Random(seed) if seed else random.Random()
    
    selected: list[Question] = []
    deficits: dict[QuestionType, int] = {}
    
    # First pass: take available up to target
    for qtype, quota in target.items():
        available = questions_by_type.get(qtype, [])
        if len(available) >= quota:
            selected.extend(rng.sample(available, quota))
        else:
            selected.extend(available)  # Take all available
            deficits[qtype] = quota - len(available)
    
    # Second pass: redistribute deficits proportionally
    if deficits and len(selected) < sum(target.values()):
        remaining = sum(target.values()) - len(selected)
        surplus_types = [t for t in target if t not in deficits]
        
        if surplus_types:
            # Proportional redistribution
            total_surplus_quota = sum(
                target[t] - len([q for q in selected if q.question_type == t])
                for t in surplus_types
            )
            
            for qtype in surplus_types:
                surplus_available = [
                    q for q in questions_by_type.get(qtype, [])
                    if q not in selected
                ]
                # Calculate additional questions needed
                share = target[qtype] / total_surplus_quota
                additional = min(
                    int(remaining * share) + (1 if remaining * share % 1 > 0.5 else 0),
                    len(surplus_available)
                )
                if additional > 0:
                    selected.extend(rng.sample(surplus_available, additional))
    
    return selected
```

### Pattern 3: Per-Test Deduplication

**What:** Exact string match deduplication within a single test (not cross-test).

**When to use:** Preventing duplicate questions in the same assessment.

**Pseudocode (from CONTEXT.md D-14, D-16, D-17):**
```python
# Source: CONTEXT.md D-14, D-16, D-17
# Exact match: string comparison of question_text
# Normalization: strip whitespace, lowercase

def normalize_question_text(text: str) -> str:
    """Normalize text for comparison."""
    return text.strip().lower()

def deduplicate_exact(
    questions: list[Question]
) -> list[Question]:
    """Remove exact duplicates by normalized question text."""
    seen: set[str] = set()
    unique: list[Question] = []
    
    for q in questions:
        normalized = normalize_question_text(q.question_text)
        if normalized not in seen:
            seen.add(normalized)
            unique.append(q)
    
    return unique
```

### Anti-Patterns to Avoid

- **Using `numpy` for simple random selection:** Adds dependency overhead for basic sampling.
- **Global deduplication across all tests:** Prevents valid re-use of questions in different module tests.
- **Hardcoded seed values:** Use course_id hash for default reproducibility.
- **Prerequisites in manifest:** Phase 7 uses free navigation (D-01) — no prerequisites.

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| XML generation | String concatenation | `xml.etree.ElementTree` | Proper namespace handling, escaping, pretty-printing |
| Random sampling | Custom shuffle + slice | `random.sample()` | O(n) reservoir sampling, handles large pools efficiently |
| Seed generation | `hash(course_id)` | `hashlib.sha256(course_id.encode()).hexdigest()[:16]` | Deterministic, platform-independent hash |
| Deduplication | List comprehension with `in` | `set()` with normalized strings | O(1) lookup vs O(n) scan |

**Key insight:** Python's `random.sample(population, k)` uses reservoir sampling when population is large, making it efficient even for Question Banks with thousands of questions.

---

## Common Pitfalls

### Pitfall 1: Undersampling Due to Rounding

**What goes wrong:** Quotas calculated proportionally don't sum exactly to target count.

**Why it happens:** Example: 3 modules with 2, 3, 1 lessons → quotas 6.67, 10, 3.33 → round to 7, 10, 3 = 20 ✓, but 2, 2, 1 → 6.67, 6.67, 3.33 → round to 7, 7, 3 = 17 ≠ 20.

**How to avoid:** Round down all quotas, then distribute remainder (target - sum) one by one to modules with largest fractional parts.

**Warning signs:** Final test has fewer than 20 questions despite sufficient bank.

### Pitfall 2: Mutable Default Random State

**What goes wrong:** Tests become non-reproducible because `random` module state is shared globally.

**Why it happens:** Calling `random.sample()` without creating a `Random` instance uses global state that other code may have altered.

**How to avoid:** Always create `rng = random.Random(seed)` and use `rng.sample()`.

**Warning signs:** Same course_id produces different question sets on different runs.

### Pitfall 3: XML Namespace Errors in Manifest

**What goes wrong:** LMS fails to parse manifest because `adlcp:masteryscore` isn't properly namespaced.

**Why it happens:** ElementTree requires explicit namespace registration and qualified element names.

**How to avoid:** Register namespaces with `ET.register_namespace()` and use fully qualified names like `f"{{{ns_adlcp}}}masteryscore"`.

**Warning signs:** Package imports but mastery score not respected by LMS.

### Pitfall 4: Cross-Test Question Collision

**What goes wrong:** Overly aggressive deduplication removes valid questions that appear in different tests.

**Why it happens:** Implementing global deduplication instead of per-test scope.

**How to avoid:** Each test (module_test_N, final_test) maintains its own `seen_texts` set.

**Warning signs:** Module tests have fewer questions than expected despite sufficient bank per-module.

### Pitfall 5: Infinite Rebalancing Loops

**What goes wrong:** Algorithm keeps trying to fill deficits from types that also have deficits.

**Why it happens:** Logic doesn't track which types actually have surplus questions.

**How to avoid:** Calculate surplus types as those with `available_count > already_selected_count_of_type`.

**Warning signs:** Selection hangs or takes excessive time with small question banks.

---

## Code Examples

### Configurable Seed Implementation

```python
# Source: CONTEXT.md D-12, D-13
# config.py addition:
from pydantic import Field

class Settings(BaseSettings):
    # ... existing settings ...
    
    question_seed: str = Field(
        default="auto",  # "auto", "random", or specific integer
        alias="SCORM_QUESTION_SEED"
    )

# selection.py:
import random
import hashlib
from typing import Literal

def get_seed(
    seed_config: str,
    course_id: str
) -> int | None:
    """Determine seed value from configuration.
    
    Args:
        seed_config: "auto", "random", or integer string
        course_id: For "auto" mode hashing
    
    Returns:
        Integer seed or None for non-reproducible
    """
    if seed_config == "auto":
        # Deterministic hash of course_id
        hash_bytes = hashlib.sha256(course_id.encode()).digest()
        return int.from_bytes(hash_bytes[:8], 'big')
    elif seed_config == "random":
        return None  # Use system entropy
    else:
        # Specific seed value
        return int(seed_config)
```

### Test File Rendering in Packager

```python
# Source: CONTEXT.md D-18, D-19
# packager.py integration:

def package_course(..., db: aiosqlite.Connection):
    # ... existing lesson rendering ...
    
    # NEW: Test assembly after lessons
    test_files: list[tuple[str, str]] = []  # (filename, title)
    
    for mi, module in enumerate(course_structure.modules):
        # Module test
        module_questions = select_module_questions(db, module.module_id, seed)
        test_html = render_test(module_questions, module.title, language)
        test_filename = f"m{mi}_test.html"
        (tmp / test_filename).write_text(test_html, encoding="utf-8")
        test_files.append((test_filename, f"{module.title} Test"))
    
    # Final test
    final_questions = select_final_questions(
        db, course_structure, target=20, seed=seed
    )
    final_html = render_test(final_questions, "Final Test", language)
    (tmp / "final_test.html").write_text(final_html, encoding="utf-8")
    test_files.append(("final_test.html", "Final Test"))
```

### Stratified Selection Algorithm

```python
# Source: QBANK-04 requirements
# selection.py:

from dataclasses import dataclass
from typing import Literal
import random

QuestionType = Literal["mcq", "true_false", "matching"]

@dataclass
class Question:
    question_id: str
    question_type: QuestionType
    question_text: str
    # ... other fields ...

def stratified_select(
    questions: list[Question],
    target_composition: dict[QuestionType, int],
    seed: int | None = None
) -> list[Question]:
    """Select questions with stratified sampling.
    
    Args:
        questions: Pool of available questions
        target_composition: {type: count} mapping
        seed: Optional seed for reproducibility
    
    Returns:
        Selected questions meeting target composition
    """
    rng = random.Random(seed)
    target_total = sum(target_composition.values())
    
    # Group by type
    by_type: dict[QuestionType, list[Question]] = {
        "mcq": [], "true_false": [], "matching": []
    }
    for q in questions:
        by_type[q.question_type].append(q)
    
    selected: list[Question] = []
    
    # First pass: fill quotas or take all available
    for qtype, quota in target_composition.items():
        available = by_type[qtype]
        to_select = min(quota, len(available))
        if to_select > 0:
            selected.extend(rng.sample(available, to_select))
    
    # If under target, supplement from available types
    while len(selected) < target_total:
        # Find type with most surplus questions not yet selected
        surplus_candidates = []
        for qtype in target_composition:
            all_of_type = by_type[qtype]
            selected_of_type = [q for q in selected if q.question_type == qtype]
            available_not_selected = [q for q in all_of_type if q not in selected]
            if available_not_selected:
                surplus_candidates.append((qtype, available_not_selected))
        
        if not surplus_candidates:
            break  # No more questions available
        
        # Pick one from each surplus type round-robin
        for qtype, available in surplus_candidates:
            if len(selected) >= target_total:
                break
            selected.append(rng.choice(available))
            # Refresh available list for this type
            by_type[qtype] = [q for q in by_type[qtype] if q not in selected]
    
    return selected
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Single SCO per lesson (with embedded assessment) | Separate LessonSCO (content-only) and ModuleTestSCO (assessment) | Phase 7 | Better LMS tracking, independent mastery scoring |
| Fixed assessment per lesson | Random selection from Question Bank | Phase 7 | Test variety, reduced predictability |
| 70% default mastery score | 80% for assessments (Phase 6) | Phase 6 | Standard corporate training threshold |
| No deduplication | Exact-match deduplication | Phase 7 | Eliminates duplicate questions in same test |

**Deprecated/outdated:**
- Prerequisites in manifest: Phase 7 uses free navigation (D-01) — no prerequisites needed.
- Semantic similarity deduplication: Deferred to Phase 8+ due to embedding configuration complexity (D-15).

---

## Open Questions

1. **Remainder Distribution Algorithm**
   - What we know: When proportional quotas don't sum to target, remainder must be distributed
   - What's unclear: Largest fractional parts? Largest module? Round-robin?
   - Recommendation: Use largest fractional parts (standard statistical approach) — implement in discretion

2. **Question Bank Query Pattern for Final Test**
   - What we know: Final test needs questions from all modules with per-module quotas
   - What's unclear: Single query with GROUP BY, or separate queries per module?
   - Recommendation: Separate queries per module for clearer logic and error handling

3. **Seed Scope for Tests**
   - What we know: Seed should be configurable (auto/random/fixed)
   - What's unclear: Same seed for all tests in a course, or per-test seeds?
   - Recommendation: Same base seed for reproducibility, but derive per-test seeds to avoid identical question sets

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python `random` | Stratified sampling | ✓ | stdlib | — |
| Python `hashlib` | Seed generation | ✓ | stdlib | — |
| `xml.etree.ElementTree` | Manifest generation | ✓ | stdlib | — |
| aiosqlite | Question Bank queries | ✓ | From Phase 5 | — |

**Missing dependencies with no fallback:** None.

**Missing dependencies with fallback:** None.

---

## Validation Architecture

Per `.planning/config.json`: `nyquist_validation: true` — this section is required.

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x with pytest-asyncio |
| Config file | `tests/conftest.py` |
| Quick run command | `pytest tests/question_bank/test_selection.py -x` |
| Full suite command | `pytest tests/ -k "question_bank or scorm" --tb=short` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| SCO-04 | Separate manifest items for lessons/tests | unit | `pytest tests/scorm/test_manifest.py::test_separate_sco_items -x` | ❌ Wave 0 |
| SCO-05 | Manifest hierarchy with nested modules | unit | `pytest tests/scorm/test_manifest.py::test_manifest_hierarchy -x` | ❌ Wave 0 |
| QBANK-04 | Stratified sampling produces correct counts | unit | `pytest tests/question_bank/test_selection.py::test_stratified_composition -x` | ❌ Wave 0 |
| QBANK-04 | Rebalancing when insufficient questions | unit | `pytest tests/question_bank/test_selection.py::test_rebalancing -x` | ❌ Wave 0 |
| QBANK-05 | Exact deduplication removes duplicates | unit | `pytest tests/question_bank/test_selection.py::test_exact_deduplication -x` | ❌ Wave 0 |
| TMPL-02 | Assessment template renders all question types | unit | `pytest tests/scorm/test_templates.py::test_test_template -x` | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/question_bank/test_selection.py -x --tb=short`
- **Per wave merge:** `pytest tests/scorm/ tests/question_bank/ -x`
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/scorm/test_manifest.py` — manifest structure tests for SCO-04, SCO-05
- [ ] `tests/question_bank/test_selection.py` — stratified sampling and deduplication tests for QBANK-04, QBANK-05
- [ ] `tests/scorm/test_templates.py` — assessment template tests for TMPL-02
- [ ] `tests/scorm/test_packager_integration.py` — end-to-end packaging tests

---

## Sources

### Primary (HIGH confidence)
- `/home/gx10-5/projects/scorm_agents/.planning/phases/07-manifest-assessment-integration/07-CONTEXT.md` — Locked decisions D-01 through D-27
- `/home/gx10-5/projects/scorm_agents/.planning/REQUIREMENTS.md` — SCO-03, SCO-04, SCO-05, TMPL-02, QBANK-04, QBANK-05
- `src/scorm_agents/scorm/manifest.py` — Current manifest generation patterns
- `src/scorm_agents/scorm/packager.py` — Packaging flow and integration points
- `src/scorm_agents/question_bank/db.py` — Query patterns for question retrieval
- `src/scorm_agents/question_bank/schema.py` — Question dataclass structure
- https://edutechwiki.unige.ch/en/SCORM_1.2 — SCORM 1.2 specification details

### Secondary (MEDIUM confidence)
- NumPy documentation via Context7 — Random seed patterns (confirmed Python random is sufficient)
- Web search on stratified sampling — Proportional rebalancing approaches

### Tertiary (LOW confidence)
- None — all key decisions sourced from CONTEXT.md (locked decisions)

---

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — stdlib only, verified by CONTEXT.md
- Architecture patterns: HIGH — locked decisions in CONTEXT.md
- Pitfalls: MEDIUM-HIGH — derived from algorithm analysis and CONTEXT.md edge cases

**Research date:** 2026-04-03
**Valid until:** 30 days (stable domain — SCORM 1.2 unchanged since 2001)

---

## Phase Requirements Cross-Reference

| ID | Description | Research Support |
|----|-------------|------------------|
| SCO-03 | FinalTestSCO with 20 questions, mastery_score=80% | D-05, D-06, D-07 for proportional distribution; manifest.py extension for new SCO item |
| SCO-04 | Separate manifest items for lessons, module tests, final test | D-02, D-04 for identifier patterns; manifest.py ElementTree patterns for implementation |
| SCO-05 | Manifest hierarchy (modules → lessons → tests) | D-02 for structure; EduTech Wiki confirms nested items in SCORM 1.2 |
| TMPL-02 | Assessment template (test.html.j2) with single-page layout | D-23 through D-27; renderer.py create_renderer() pattern for new template |
| QBANK-04 | Random question selection with stratified sampling | D-09, D-10 for algorithm; db.py query patterns for retrieval |
| QBANK-05 | Question deduplication (exact match) | D-14, D-16, D-17 for approach; Python set patterns for implementation |

---

*Phase: 07-manifest-assessment-integration*
*Research complete: 2026-04-03*
