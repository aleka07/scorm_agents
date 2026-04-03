# Phase 8: Testing & Validation - Research

**Researched:** 2026-04-03
**Domain:** E2E Testing, Statistical Validation, SCORM LMS Testing
**Confidence:** MEDIUM-HIGH (verified against official SCORM docs, LLM testing patterns)

## Summary

Phase 8 validates the Question Bank implementation and separate SCO functionality through a **three-tier testing strategy**: E2E tests with real vLLM calls, integration tests with real SQLite, and manual LMS validation. Unlike traditional testing approaches, this phase requires **non-deterministic testing patterns** due to LLM variability, making property-based and statistical approaches essential rather than exact assertions.

**Primary recommendations:**
1. **E2E Testing:** Use subprocess-based pattern (existing `test_e2e_pipeline.py`) with real document input, real vLLM calls, and database state assertions
2. **Statistical Validation:** Use integration-level checks (not 100+ runs) — verify question type counts and no-duplicates rather than distribution analysis
3. **LMS Testing:** Manual checklist pattern — SCORM 1.2 LMSs like Chamilo lack APIs, requiring human-in-the-loop validation
4. **Test Deduplication:** Exact text match at storage time, not semantic similarity (deferred to future optimization)

**Key insight:** LLM application testing requires **evaluator functions** that score outputs on continuous scales rather than exact matches. A test passes when evaluation scores meet thresholds (e.g., ≥80% accuracy), not when outputs match exactly.

---

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions
- **D-01:** Use existing real document: `/home/gx10-5/projects/scorm_agents/input/Цифровой двойник и OpenEgiz.docx` for E2E testing
- **D-02:** Manual checklist for Chamilo LMS validation (no API available)
- **D-03:** Full verification level for Question Bank — verify 3-pass generation, metadata fields, exact deduplication, stratified selection
- **D-04:** Integration check (not statistical analysis) for random selection — verify counts and no-duplicates, not distribution
- **D-05:** Balanced test approach — 1-2 E2E tests, 5-10 integration tests, manual LMS checklist
- **D-06:** Extend existing test patterns using `tests/e2e/` and `tests/question_bank/` directories
- **D-07:** Real tests only — no mocks for core functionality (real document, real vLLM, real SQLite)

### the agent's Discretion
- Exact assertion thresholds for question counts (allow ±1 variance?)
- Specific error messages to verify
- Test timeout values for E2E tests (suggest: 600s)
- LMS checklist format (markdown vs HTML) — recommend markdown
- How to handle vLLM unavailability in CI environment

### Deferred Ideas (OUT OF SCOPE)
- Automated LMS testing (if Chamilo API becomes available)
- Performance benchmarks (track generation time)
- Visual regression tests (screenshot comparison)
- Cross-LMS testing (Moodle, SCORM Cloud)
</user_constraints>

---

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| TEST-09 | Question Bank E2E Tests — real document → question generation → bank storage | E2E testing pattern with subprocess + database assertions |
| TEST-10 | Random Selection Tests — verify selection algorithm correctness | Integration tests with mocked Question Bank, verify type counts and no-duplicates |
| TEST-11 | Separate SCO LMS Integration Tests — verify SCOs load correctly in Chamilo | Manual checklist covering import, lesson display, assessment tracking, mastery score |
</phase_requirements>

---

## Standard Stack

### Core Testing Libraries
| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| pytest | 8.x+ | Test runner | De facto Python standard, auto-discovery, 1300+ plugins |
| pytest-asyncio | 0.21+ | Async test support | Required for testing async Question Bank operations |
| aiosqlite | 0.20+ | Async SQLite | Already used in codebase, no new dependencies |
| unittest.mock | stdlib | Mocking | Standard library, AsyncMock/MagicMock for external APIs |

### Supporting Libraries
| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| hypothesis | 6.x+ | Property-based testing | Alternative for random selection statistical validation |
| pytest-benchmark | 4.x+ | Performance testing | If adding generation time benchmarks (deferred) |
| zipfile | stdlib | SCORM ZIP validation | Already used in `test_e2e_pipeline.py` |
| xml.etree.ElementTree | stdlib | Manifest XML validation | Already used for imsmanifest.xml parsing |

### No Additional Libraries Required
- **No Playwright/Selenium:** LMS testing is manual (no automation possible)
- **No VCR.py:** Real LLM calls required per D-07
- **No pytest-xdist:** Risk of race conditions with shared vLLM state

**Installation verification:**
```bash
# Verify existing stack (already in project)
uv run pytest --version  # Should show 8.x+
uv run python -c "import pytest_asyncio; print(pytest_asyncio.__version__)"
uv run python -c "import aiosqlite; print(aiosqlite.__version__)"
```

---

## Architecture Patterns

### E2E Testing Pattern (TEST-09)

**Recommended structure:**
```
tests/
├── e2e/
│   ├── __init__.py
│   ├── test_question_bank_e2e.py      # TEST-09: Full pipeline test
│   └── conftest.py                     # E2E-specific fixtures
```

**Pattern (from existing codebase, verified):**
```python
# Source: tests/test_e2e_pipeline.py (verified working pattern)
@pytest.mark.e2e
@pytest.mark.asyncio
async def test_question_bank_e2e_with_real_document(
    tmp_path, 
    ru_document: Path,
    question_bank_db: aiosqlite.Connection
):
    """
    E2E test: Real document → Question Bank populated with variations.
    
    Pattern:
    1. Run subprocess CLI command with real document
    2. Verify Question Bank has expected question counts
    3. Verify 3-pass generation metadata
    4. Verify stratified selection produces valid test composition
    """
    output_dir = tmp_path / "e2e_output"
    
    # Step 1: Run full pipeline via subprocess
    result = subprocess.run(
        [
            "uv", "run", "scorm-agents", "create",
            "--docs", str(ru_document.parent),
            "--output", str(output_dir),
            "--config", str(create_test_config(output_dir)),
        ],
        capture_output=True,
        text=True,
        timeout=600,  # 10 min for E2E
    )
    assert result.returncode == 0, f"Pipeline failed: {result.stderr}"
    
    # Step 2: Database state assertions (non-deterministic counts)
    questions = await get_questions_by_module(question_bank_db, "M1")
    assert len(questions) >= 18, f"Expected ≥18 questions, got {len(questions)}"
    
    # Step 3: Verify metadata (deterministic)
    for q in questions:
        assert q.quality_score >= 1.0, "Quality score must be 1-5 range"
        assert q.generation_pass in (1, 2, 3), "Must have generation pass"
```

**Key characteristics:**
- Subprocess-based (isolates from test runner)
- Real vLLM calls (no mocking per D-07)
- Database assertions focus on **properties** not exact counts
- 10-minute timeout for full pipeline

### Integration Testing Pattern (TEST-10)

**Recommended structure:**
```
tests/question_bank/
├── test_selection.py       # TEST-10: Random selection algorithm
├── test_deduplication.py   # Deduplication logic
└── conftest.py             # Question Bank fixtures (exists)
```

**Pattern for selection testing:**
```python
# Pattern: Integration test with real SQLite, mocked LLM
@pytest.mark.asyncio
async def test_selection_produces_valid_test_composition(
    question_bank_db: aiosqlite.Connection
):
    """
    Test: Selection produces correct question type counts.
    
    Approach: Pre-populate bank with known questions, verify selection logic.
    LLM is NOT called — test the selection algorithm in isolation.
    """
    # Arrange: Pre-populate with known question distribution
    await populate_mock_questions(
        question_bank_db,
        module_id="M1",
        mcq_count=15,
        tf_count=9,
        matching_count=6,
    )
    
    # Act: Select questions for module test (10 questions: 5+3+2)
    selected = await select_questions_for_test(
        db=question_bank_db,
        module_id="M1",
        test_type="module",
        composition={"mcq": 5, "true_false": 3, "matching": 2},
    )
    
    # Assert: Verify composition (deterministic)
    type_counts = count_by_type(selected)
    assert type_counts["mcq"] == 5, f"Expected 5 MCQ, got {type_counts['mcq']}"
    assert type_counts["true_false"] == 3
    assert type_counts["matching"] == 2
    
    # Assert: No duplicates (deterministic)
    question_ids = [q.question_id for q in selected]
    assert len(question_ids) == len(set(question_ids)), "Duplicate questions found"
```

### LMS Manual Testing Checklist (TEST-11)

**Format:** Markdown document (`.planning/phases/08-testing-validation/LMS-CHECKLIST.md`)

**Structure:**
```markdown
# Chamilo LMS Validation Checklist

**Test Document:** `Цифровой двойник и OpenEgiz` (Russian)
**Date:** ___________
**Tester:** ___________

## 1. Package Import
- [ ] SCORM ZIP imports without errors
- [ ] All SCOs appear in course outline:
  - [ ] Module 1 Lessons (M1-L1, M1-L2...)
  - [ ] Module 1 Test (M1-TEST)
  - [ ] Module 2... (if applicable)
  - [ ] Final Test (FINAL-TEST)

## 2. Lesson SCO Validation
- [ ] Open Lesson 1.1
- [ ] Verify: NO prev/next buttons in content
- [ ] Verify: LMS navigation works (if Chamilo provides nav)
- [ ] Complete lesson → status saved
- [ ] Re-open lesson → resumes at correct location

## 3. Module Test SCO Validation
- [ ] Open Module 1 Test
- [ ] Verify: 10 questions displayed
- [ ] Verify: Question type distribution visible (MCQ, TF, Matching)
- [ ] Submit test → score calculated
- [ ] Verify: Pass at 8/10 (80%), Fail below
- [ ] Check gradebook → score recorded

## 4. Final Test SCO Validation
- [ ] Open Final Test
- [ ] Verify: 20 questions from all modules
- [ ] Verify: Pass at 16/20 (80%)

## 5. SCORM API Verification (Browser DevTools)
- [ ] `cmi.interactions.n.*` calls present
- [ ] `cmi.core.lesson_status` updates correctly
- [ ] `cmi.core.score.raw` populated
- [ ] `cmi.core.score.max` = 100
- [ ] `cmi.student_data.mastery_score` = 80

## Sign-off
- [ ] All checks passed
- [ ] Issues documented (if any)
```

---

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| Statistical distribution testing | 100+ run statistical analysis | Integration check with deterministic assertions | QBANK-04 requires correct counts, not Gaussian distribution |
| SCORM manifest validation | Custom XML schema validator | xml.etree.ElementTree | stdlib, already used in codebase |
| Temporary database per test | Global test database | `tmp_path` fixture + `question_bank_db` fixture | Test isolation, automatic cleanup |
| LMS automation | Selenium/Playwright scripts | Manual checklist | Chamilo has no API; automation brittle |
| Test deduplication | Semantic similarity (embedding-based) | Exact text match | Semantic deduplication deferred per D-04 |
| E2E orchestration | Custom test framework | pytest + subprocess | Existing pattern, proven in codebase |

**Key insight:** The biggest trap in Phase 8 is over-engineering statistical validation. Per D-04, "integration check (not statistical analysis)" — verify that selection produces correct question type counts and no duplicates, not that random distribution matches expected variance over 100 runs.

---

## Common Pitfalls

### Pitfall 1: Testing LLM Outputs as Deterministic
**What goes wrong:** Writing assertions like `assert question.text == "expected text"` for LLM-generated questions.
**Why it happens:** Traditional testing assumes deterministic outputs; LLMs are inherently non-deterministic.
**How to avoid:** 
- Test **properties** not exact outputs: `assert len(question.text) > 20`
- Test **metadata** that is deterministic: `assert question.generation_pass in (1, 2, 3)`
- Test **structure**: `assert question.question_type in ("mcq", "true_false", "matching")`

### Pitfall 2: Statistical Over-Engineering
**What goes wrong:** Running 100+ iterations to verify random selection distribution.
**Why it happens:** Misunderstanding D-04 — "statistical validation" sounds rigorous but isn't required.
**How to avoid:**
- Integration check approach: Pre-populate bank with known questions, verify selection produces exact counts
- Single run assertions: `assert type_counts["mcq"] == 5`
- Optional: Run 5-10 times with different seeds, verify variance acceptable

### Pitfall 3: LMS API Assumptions
**What goes wrong:** Attempting to automate Chamilo validation via Selenium/Playwright.
**Why it happens:** Assuming LMSs provide APIs for programmatic testing.
**How to avoid:**
- Accept manual checklist pattern per D-02
- Focus automation on package validation (ZIP structure, manifest XML)
- Document browser DevTools verification steps for manual tester

### Pitfall 4: Test Isolation Failures
**What goes wrong:** E2E tests sharing database state, causing flaky failures.
**Why it happens:** Using global test database instead of per-test temp DB.
**How to avoid:**
- Use `tmp_path` fixture for each E2E test
- `question_bank_db` fixture already provides isolation (verified in conftest.py)
- Clean up output directories between runs

### Pitfall 5: Timeout Issues with Real LLM Calls
**What goes wrong:** E2E tests timing out due to slow vLLM responses.
**Why it happens:** Default pytest timeout too short for full pipeline.
**How to avoid:**
- Set explicit timeout: `timeout=600` (10 minutes)
- Add health check at start to fail fast if vLLM unavailable
- Skip E2E tests in CI if `SCORM_LLM_BASE_URL` not available (use `@pytest.mark.skipif`)

---

## Code Examples

### Verified E2E Test Pattern
```python
# Source: Adapted from tests/test_e2e_pipeline.py
# Verified against: PROJECT.md, TESTING.md

import subprocess
import zipfile
from pathlib import Path
import pytest
import aiosqlite

@pytest.mark.e2e
@pytest.mark.asyncio
async def test_question_bank_e2e(
    tmp_path: Path,
    question_bank_db: aiosqlite.Connection,
    ru_document: Path
):
    """E2E: Real document → Question Bank populated."""
    output_dir = tmp_path / "output"
    
    # Pre-check: Health
    health = subprocess.run(
        ["uv", "run", "scorm-agents", "health"],
        capture_output=True, text=True, timeout=30
    )
    assert health.returncode == 0, "vLLM not available"
    
    # Run pipeline
    result = subprocess.run(
        ["uv", "run", "scorm-agents", "create",
         "--docs", str(ru_document.parent),
         "--output", str(output_dir)],
        capture_output=True, text=True, timeout=600
    )
    assert result.returncode == 0
    
    # Verify database state (property-based, not exact)
    from scorm_agents.question_bank.db import get_question_count_by_module
    count = await get_question_count_by_module(question_bank_db, "M1")
    assert count >= 18, f"Expected ≥18 questions for module, got {count}"
```

### Verified Selection Test Pattern
```python
# Source: Pattern from Phase 7 selection algorithm
# Verified against: QBANK-04 requirements

@pytest.mark.asyncio
async def test_stratified_selection(question_bank_db):
    """Test: Stratified selection produces correct composition."""
    # Pre-populate with test data
    questions = [
        Question(question_id="q1", question_type="mcq", ...),
        Question(question_id="q2", question_type="mcq", ...),
        # ... 15 MCQ, 9 TF, 6 Matching
    ]
    await save_questions_batch(question_bank_db, questions, {}, {})
    
    # Select for module test (10 questions: 5 MCQ + 3 TF + 2 Matching)
    selected = await select_questions_for_test(
        question_bank_db, 
        module_id="M1",
        composition={"mcq": 5, "true_false": 3, "matching": 2}
    )
    
    # Verify composition (deterministic)
    types = [q.question_type for q in selected]
    assert types.count("mcq") == 5
    assert types.count("true_false") == 3
    assert types.count("matching") == 2
    
    # Verify no duplicates
    ids = [q.question_id for q in selected]
    assert len(ids) == len(set(ids))
```

### Verified Deduplication Test Pattern
```python
# Source: QBANK-05 requirements
# Verified against: D-04 (exact deduplication only)

@pytest.mark.asyncio
async def test_exact_deduplication(question_bank_db):
    """Test: Exact text match removes duplicates."""
    # Add duplicate questions
    q1 = Question(question_id="a", question_text="What is SCORM?")
    q2 = Question(question_id="b", question_text="What is SCORM?")  # Exact duplicate
    q3 = Question(question_id="c", question_text="What is SCORM 1.2?")  # Different
    
    await save_question(question_bank_db, q1)
    await save_question(question_bank_db, q2)
    await save_question(question_bank_db, q3)
    
    # Query and verify deduplication
    all_questions = await get_questions_by_lesson(question_bank_db, "L1")
    texts = [q.question_text for q in all_questions]
    
    # Exact match: "What is SCORM?" appears once
    assert texts.count("What is SCORM?") == 1
    assert "What is SCORM 1.2?" in texts
```

---

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Exact assertion on LLM outputs | Property-based assertions (len, range, structure) | 2025 | LLM testing standard |
| Statistical distribution testing (100+ runs) | Integration check with deterministic assertions | Phase 8 D-04 | Faster, sufficient for requirements |
| Mock LLM calls for E2E | Real LLM calls with health checks | D-07 | Tests real behavior, catches model drift |
| Automated LMS testing | Manual checklist | D-02 | Chamilo has no API; manual required |
| Semantic similarity deduplication | Exact text match | D-04 | Simpler, meets v1.3 requirements |

**Deprecated/outdated:**
- **100+ run statistical validation:** Not required per D-04; integration check sufficient
- **Selenium/Playwright for Chamilo:** No API available; manual testing required
- **Mock-based E2E tests:** D-07 mandates real tests; mocks only for unit tests

---

## Open Questions

1. **vLLM Unavailability in CI**
   - What we know: D-07 requires real LLM calls; CI may not have vLLM
   - What's unclear: Should E2E tests skip if vLLM unavailable, or fail?
   - Recommendation: Use `@pytest.mark.skipif(not os.getenv("SCORM_LLM_BASE_URL"))` pattern

2. **Question Count Variance**
   - What we know: 3-pass generation should produce 18-30 questions per lesson
   - What's unclear: Allow ±1 variance or require exact minimum?
   - Recommendation: Property check `>= 18`, not exact count; LLM variability expected

3. **Test Timeout Values**
   - What we know: Full pipeline with real LLM calls takes time
   - What's unclear: 600s sufficient, or need longer for large documents?
   - Recommendation: Start with 600s, monitor actual times, adjust if needed

---

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| pytest | All tests | ✓ | 8.x | — |
| pytest-asyncio | Async tests | ✓ | 0.21+ | — |
| vLLM (LLM) | E2E tests | ? | — | Skip E2E tests if unavailable |
| vLLM (Embedding) | E2E tests | ? | — | Skip E2E tests if unavailable |
| SQLite | All tests | ✓ | 3.x+ | — |
| Chamilo LMS | LMS checklist | ✗ (manual) | — | Manual testing only |

**Missing dependencies with no fallback:**
- Chamilo LMS: Manual testing required (no API)

**Missing dependencies with fallback:**
- vLLM: Skip E2E tests with `skipif` decorator

---

## Validation Architecture

### Test Framework
| Property | Value |
|----------|-------|
| Framework | pytest 8.x + pytest-asyncio 0.21+ |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/question_bank/ -v` |
| Full suite command | `uv run pytest tests/ -v -m "not e2e"` |
| E2E run command | `uv run pytest tests/e2e/ -v -m e2e` |

### Phase Requirements → Test Map
| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| TEST-09 | Question Bank E2E | e2e | `pytest tests/e2e/test_question_bank_e2e.py -v` | ❌ Wave 0 |
| TEST-09 | 3-pass generation | integration | `pytest tests/question_bank/test_generation.py -v` | ✅ |
| TEST-09 | Metadata population | integration | `pytest tests/question_bank/test_storage.py -v` | ✅ |
| TEST-10 | Random selection | integration | `pytest tests/question_bank/test_selection.py -v` | ❌ Wave 0 |
| TEST-10 | Stratified sampling | integration | `pytest tests/question_bank/test_selection.py::test_stratified -v` | ❌ Wave 0 |
| TEST-10 | No duplicates | integration | `pytest tests/question_bank/test_deduplication.py -v` | ❌ Wave 0 |
| TEST-11 | Package import | manual | `.planning/phases/08-testing-validation/LMS-CHECKLIST.md` | ❌ Wave 0 |
| TEST-11 | Lesson SCO display | manual | LMS-CHECKLIST.md Step 2 | ❌ Wave 0 |
| TEST-11 | Assessment tracking | manual | LMS-CHECKLIST.md Step 3 | ❌ Wave 0 |
| TEST-11 | SCORM API calls | manual | LMS-CHECKLIST.md Step 5 | ❌ Wave 0 |

### Sampling Rate
- **Per task commit:** `pytest tests/question_bank/ -v -x` (fast feedback)
- **Per wave merge:** `pytest tests/ -v -m "not e2e"` (full integration suite)
- **Phase gate:** Full suite + manual LMS checklist complete before `/gsd-verify-work`

### Wave 0 Gaps
- [ ] `tests/e2e/test_question_bank_e2e.py` — covers TEST-09
- [ ] `tests/question_bank/test_selection.py` — covers TEST-10
- [ ] `tests/question_bank/test_deduplication.py` — covers QBANK-05
- [ ] `.planning/phases/08-testing-validation/LMS-CHECKLIST.md` — covers TEST-11

*(If no gaps: 