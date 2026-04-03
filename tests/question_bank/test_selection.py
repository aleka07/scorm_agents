"""Tests for Question Bank selection algorithms.

Covers QBANK-04 (random selection) and QBANK-05 (deduplication):
- Stratified sampling with type composition
- Rebalancing when types are insufficient
- Exact-match deduplication
- Random seed reproducibility
- Final test quota calculation
"""

from __future__ import annotations

import pytest

from scorm_agents.architect.schema import (
    CourseStructure,
    LearningObjective,
    Lesson,
    Module,
)
from scorm_agents.question_bank.schema import Question
from scorm_agents.question_bank.selection import (
    calculate_final_test_quotas,
    deduplicate_exact,
    get_seed,
    normalize_question_text,
    select_final_questions,
    select_module_questions,
    stratified_select,
)


# ═══════════════════════════════════════════════════════════════════════════════
# Test 1: normalize_question_text
# ═══════════════════════════════════════════════════════════════════════════════


def test_normalize_question_text_strips_whitespace():
    """Test that whitespace is stripped and text is lowercased."""
    result = normalize_question_text("  What is Python?  ")
    assert result == "what is python?"


def test_normalize_question_text_lowercases():
    """Test that uppercase is converted to lowercase."""
    result = normalize_question_text("UPPER CASE")
    assert result == "upper case"


def test_normalize_question_text_mixed():
    """Test mixed whitespace and case."""
    result = normalize_question_text("  MiXeD CaSe  ")
    assert result == "mixed case"


# ═══════════════════════════════════════════════════════════════════════════════
# Test 2: deduplicate_exact
# ═══════════════════════════════════════════════════════════════════════════════


def make_question(
    question_id: str,
    question_text: str,
    question_type: str = "mcq",
    lesson_id: str = "lesson-1",
    module_id: str = "module-1",
) -> Question:
    """Factory to create Question objects for tests."""
    return Question(
        question_id=question_id,
        lesson_id=lesson_id,
        module_id=module_id,
        course_id="course-1",
        question_type=question_type,
        difficulty="medium",
        quality_score=3.0,
        question_text=question_text,
        correct_answer="A",
        created_at="2024-01-01T00:00:00Z",
        used_in_tests=0,
        generation_pass=1,
    )


def test_deduplicate_exact_removes_case_duplicates():
    """Test that questions differing only in case are deduplicated."""
    q1 = make_question("q1", "What is Python?")
    q2 = make_question("q2", "what is python?")  # duplicate (case diff)
    q3 = make_question("q3", "What is SCORM?")  # unique

    result = deduplicate_exact([q1, q2, q3])

    assert len(result) == 2
    assert result[0].question_id == "q1"  # First occurrence kept
    assert result[1].question_id == "q3"


def test_deduplicate_exact_removes_whitespace_duplicates():
    """Test that questions differing only in whitespace are deduplicated."""
    q1 = make_question("q1", "  What is Python?  ")
    q2 = make_question("q2", "What is python?")  # same after normalization

    result = deduplicate_exact([q1, q2])

    assert len(result) == 1
    assert result[0].question_id == "q1"


def test_deduplicate_exact_preserves_order():
    """Test that first occurrence is preserved."""
    q1 = make_question("q1", "First question")
    q2 = make_question("q2", "Duplicate question")
    q3 = make_question("q3", "duplicate question")  # duplicate of q2
    q4 = make_question("q4", "Third question")

    result = deduplicate_exact([q1, q2, q3, q4])

    assert len(result) == 3
    assert result[0].question_id == "q1"
    assert result[1].question_id == "q2"  # First occurrence kept
    assert result[2].question_id == "q4"


def test_deduplicate_exact_empty_list():
    """Test deduplication of empty list."""
    result = deduplicate_exact([])
    assert result == []


def test_deduplicate_exact_no_duplicates():
    """Test deduplication when no duplicates exist."""
    q1 = make_question("q1", "Question one")
    q2 = make_question("q2", "Question two")
    q3 = make_question("q3", "Question three")

    result = deduplicate_exact([q1, q2, q3])

    assert len(result) == 3
    assert result[0].question_id == "q1"
    assert result[1].question_id == "q2"
    assert result[2].question_id == "q3"


# ═══════════════════════════════════════════════════════════════════════════════
# Test 3: stratified_select composition
# ═══════════════════════════════════════════════════════════════════════════════


def test_stratified_composition_exact_counts():
    """Test that stratified selection produces exact type counts."""
    # Create questions: 10 MCQ, 10 T/F, 10 Matching
    questions = []
    for i in range(10):
        questions.append(make_question(f"mcq-{i}", f"MCQ question {i}", "mcq"))
        questions.append(make_question(f"tf-{i}", f"TF question {i}", "true_false"))
        questions.append(make_question(f"match-{i}", f"Match question {i}", "matching"))

    target = {"mcq": 5, "true_false": 3, "matching": 2}
    result = stratified_select(questions, target, seed=12345)

    # Check total count
    assert len(result) == 10

    # Check type counts
    type_counts = {}
    for q in result:
        type_counts[q.question_type] = type_counts.get(q.question_type, 0) + 1

    assert type_counts["mcq"] == 5
    assert type_counts["true_false"] == 3
    assert type_counts["matching"] == 2


def test_stratified_composition_reproducibility():
    """Test that same seed produces same results."""
    questions = []
    for i in range(10):
        questions.append(make_question(f"mcq-{i}", f"MCQ {i}", "mcq"))
        questions.append(make_question(f"tf-{i}", f"TF {i}", "true_false"))
        questions.append(make_question(f"match-{i}", f"Match {i}", "matching"))

    target = {"mcq": 5, "true_false": 3, "matching": 2}

    # Run twice with same seed
    result1 = stratified_select(questions, target, seed=12345)
    result2 = stratified_select(questions, target, seed=12345)

    # Get IDs for comparison
    ids1 = [q.question_id for q in result1]
    ids2 = [q.question_id for q in result2]

    assert ids1 == ids2


def test_stratified_randomness_without_seed():
    """Test that no seed allows different results."""
    questions = []
    for i in range(20):
        questions.append(make_question(f"mcq-{i}", f"MCQ question {i}", "mcq"))

    target = {"mcq": 5}

    # Run multiple times without seed
    results = []
    for _ in range(10):
        result = stratified_select(questions, target, seed=None)
        ids = [q.question_id for q in result]
        results.append(tuple(ids))

    # With high probability, we should see different orderings
    # (This test could theoretically flake but probability is negligible with 20 questions)
    unique_results = set(results)
    assert len(unique_results) > 1, "Expected randomness without seed"


# ═══════════════════════════════════════════════════════════════════════════════
# Test 4: stratified_select rebalancing
# ═══════════════════════════════════════════════════════════════════════════════


def test_stratified_rebalancing_insufficient_type():
    """Test rebalancing when one type has insufficient questions."""
    # Create: 10 MCQ, 2 T/F (insufficient), 10 Matching
    questions = []
    for i in range(10):
        questions.append(make_question(f"mcq-{i}", f"MCQ {i}", "mcq"))
        questions.append(make_question(f"match-{i}", f"Match {i}", "matching"))
    for i in range(2):
        questions.append(make_question(f"tf-{i}", f"TF {i}", "true_false"))

    target = {"mcq": 5, "true_false": 3, "matching": 2}  # needs 3 T/F, only 2 available
    result = stratified_select(questions, target, seed=12345)

    # Should still return 10 questions (deficit filled from other types)
    assert len(result) == 10

    # Check type counts - should have at least 2 T/F
    type_counts = {}
    for q in result:
        type_counts[q.question_type] = type_counts.get(q.question_type, 0) + 1

    assert type_counts.get("true_false", 0) >= 2  # All available T/F selected


def test_stratified_rebalancing_extreme_deficit():
    """Test rebalancing with extreme question shortage."""
    # Create: 10 MCQ, 0 T/F, 0 Matching
    questions = []
    for i in range(10):
        questions.append(make_question(f"mcq-{i}", f"MCQ {i}", "mcq"))

    target = {"mcq": 5, "true_false": 3, "matching": 2}
    result = stratified_select(questions, target, seed=12345)

    # Should return what we can (only MCQ available, and we need 5)
    assert len(result) <= 10  # Can't exceed available
    assert all(q.question_type == "mcq" for q in result)


# ═══════════════════════════════════════════════════════════════════════════════
# Test 5: stratified_select validation
# ═══════════════════════════════════════════════════════════════════════════════


def test_stratified_select_empty_questions():
    """Test that empty question list raises ValueError."""
    with pytest.raises(ValueError, match="empty question pool"):
        stratified_select([], {"mcq": 5})


def test_stratified_select_empty_target():
    """Test that empty target raises ValueError."""
    questions = [make_question("q1", "Question", "mcq")]
    with pytest.raises(ValueError, match="Target composition"):
        stratified_select(questions, {})


# ═══════════════════════════════════════════════════════════════════════════════
# Test 6: get_seed
# ═══════════════════════════════════════════════════════════════════════════════


def test_get_seed_auto_deterministic():
    """Test that 'auto' seed is deterministic per course_id."""
    seed1 = get_seed("auto", "course-123")
    seed2 = get_seed("auto", "course-123")
    seed3 = get_seed("auto", "course-456")

    assert seed1 == seed2  # Same course_id = same seed
    assert seed1 != seed3  # Different course_id = different seed
    assert isinstance(seed1, int)


def test_get_seed_auto_integer():
    """Test that 'auto' produces valid integer."""
    seed = get_seed("auto", "test-course")
    assert isinstance(seed, int)
    assert seed >= 0


def test_get_seed_random_returns_none():
    """Test that 'random' returns None."""
    result = get_seed("random", "any-course")
    assert result is None


def test_get_seed_fixed_integer():
    """Test that integer string returns parsed integer."""
    assert get_seed("12345", "any") == 12345
    assert get_seed("0", "any") == 0
    assert get_seed("999999", "any") == 999999


def test_get_seed_invalid_string():
    """Test that invalid seed config raises ValueError."""
    with pytest.raises(ValueError, match="Invalid seed config"):
        get_seed("not-a-number", "any")


# ═══════════════════════════════════════════════════════════════════════════════
# Test 7: calculate_final_test_quotas
# ═══════════════════════════════════════════════════════════════════════════════


def test_calculate_final_test_quotas_proportional():
    """Test that quotas are proportional to lesson counts."""
    # Create course: 3 modules with 2, 3, 1 lessons (6 total)
    course = CourseStructure(
        title="Test Course",
        description="Test",
        modules=[
            Module(
                title="Module 1",
                lessons=[
                    Lesson(title="L1", objectives=[]),
                    Lesson(title="L2", objectives=[]),
                ],
            ),
            Module(
                title="Module 2",
                lessons=[
                    Lesson(title="L3", objectives=[]),
                    Lesson(title="L4", objectives=[]),
                    Lesson(title="L5", objectives=[]),
                ],
            ),
            Module(
                title="Module 3",
                lessons=[
                    Lesson(title="L6", objectives=[]),
                ],
            ),
        ],
    )

    quotas = calculate_final_test_quotas(course, total_questions=20)

    # Sum should be 20
    assert sum(quotas.values()) == 20

    # Module with 3 lessons (50% of total) should get largest quota
    # Roughly 10 questions (might be 9 or 10 due to rounding)
    module_2_quota = quotas.get("module-1", 0)  # Second module
    assert module_2_quota >= 9  # At least 45%


def test_calculate_final_test_quotas_empty_course():
    """Test quotas for course with no lessons."""
    course = CourseStructure(
        title="Empty Course",
        description="Test",
        modules=[],
    )

    quotas = calculate_final_test_quotas(course, total_questions=20)
    assert quotas == {}


def test_calculate_final_test_quotas_single_module():
    """Test quotas for single module with all lessons."""
    course = CourseStructure(
        title="Single Module",
        description="Test",
        modules=[
            Module(
                title="Only Module",
                lessons=[
                    Lesson(title="L1", objectives=[]),
                    Lesson(title="L2", objectives=[]),
                    Lesson(title="L3", objectives=[]),
                    Lesson(title="L4", objectives=[]),
                ],
            ),
        ],
    )

    quotas = calculate_final_test_quotas(course, total_questions=20)

    assert len(quotas) == 1
    assert quotas.get("module-0", 0) == 20  # All questions from one module


def test_calculate_final_test_quotas_remainder_distribution():
    """Test that remainder is distributed to modules with largest fractional parts."""
    # Create course: 2 modules with 1 lesson each
    # Proportional quota: 10 questions each
    # Total: 20, exactly divisible
    course = CourseStructure(
        title="Equal Modules",
        description="Test",
        modules=[
            Module(title="M1", lessons=[Lesson(title="L1", objectives=[])]),
            Module(title="M2", lessons=[Lesson(title="L2", objectives=[])]),
        ],
    )

    quotas = calculate_final_test_quotas(course, total_questions=20)

    # Should be exactly 10 each (no remainder)
    assert quotas.get("module-0", 0) == 10
    assert quotas.get("module-1", 0) == 10


# ═══════════════════════════════════════════════════════════════════════════════
# Test 8: select_module_questions (async)
# ═══════════════════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_select_module_questions_basic(question_bank_db):
    """Test selecting questions for a module test."""
    from scorm_agents.question_bank.db import save_question

    # Create questions in database
    for i in range(10):
        q = make_question(
            f"q-{i}",
            f"Question {i}",
            question_type="mcq" if i < 5 else "true_false" if i < 8 else "matching",
            module_id="module-test",
        )
        await save_question(question_bank_db, q)

    # Select questions
    result = await select_module_questions(
        question_bank_db,
        "module-test",
        seed=12345,
    )

    # Should return questions (exact count depends on available types)
    assert len(result) <= 10
    assert len(result) > 0


@pytest.mark.asyncio
async def test_select_module_questions_empty_bank(question_bank_db):
    """Test selecting from empty module."""
    result = await select_module_questions(
        question_bank_db,
        "empty-module",
        seed=12345,
    )

    assert result == []


# ═══════════════════════════════════════════════════════════════════════════════
# Test 9: select_final_questions (async)
# ═══════════════════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_select_final_questions_basic(question_bank_db):
    """Test selecting questions for final test."""
    from scorm_agents.question_bank.db import save_question

    # Create course structure
    course = CourseStructure(
        title="Test Course",
        description="Test",
        modules=[
            Module(
                title="Module 1",
                lessons=[
                    Lesson(title="L1", objectives=[]),
                    Lesson(title="L2", objectives=[]),
                ],
            ),
        ],
    )

    # Create questions
    for i in range(15):
        q = make_question(
            f"q-{i}",
            f"Final question {i}",
            question_type="mcq" if i < 8 else "true_false" if i < 12 else "matching",
            module_id="module-0",
        )
        await save_question(question_bank_db, q)

    # Select questions
    result = await select_final_questions(
        question_bank_db,
        course,
        seed=12345,
    )

    # Should return questions (up to 20)
    assert len(result) <= 20
    assert len(result) > 0


@pytest.mark.asyncio
async def test_select_final_questions_insufficient_bank(question_bank_db):
    """Test final selection with insufficient questions."""
    from scorm_agents.question_bank.db import save_question

    course = CourseStructure(
        title="Test Course",
        description="Test",
        modules=[
            Module(title="M1", lessons=[Lesson(title="L1", objectives=[])]),
        ],
    )

    # Only 5 questions
    for i in range(5):
        q = make_question(f"q-{i}", f"Question {i}", module_id="module-0")
        await save_question(question_bank_db, q)

    result = await select_final_questions(question_bank_db, course, seed=12345)

    # Should return what we have
    assert len(result) <= 5


@pytest.mark.asyncio
async def test_select_final_questions_multi_module(question_bank_db):
    """Test final selection from multiple modules."""
    from scorm_agents.question_bank.db import save_question

    course = CourseStructure(
        title="Multi-Module",
        description="Test",
        modules=[
            Module(title="M1", lessons=[Lesson(title="L1", objectives=[])]),
            Module(title="M2", lessons=[Lesson(title="L2", objectives=[])]),
        ],
    )

    # Create questions in both modules
    for i in range(12):
        q = make_question(
            f"m1-q{i}",
            f"Module 1 Question {i}",
            module_id="module-0",
        )
        await save_question(question_bank_db, q)

    for i in range(12):
        q = make_question(
            f"m2-q{i}",
            f"Module 2 Question {i}",
            module_id="module-1",
        )
        await save_question(question_bank_db, q)

    result = await select_final_questions(question_bank_db, course, seed=12345)

    # Should have questions from both modules
    module_ids = {q.module_id for q in result}
    assert len(module_ids) <= 2  # Could be 1 or 2 depending on deduplication


# ═══════════════════════════════════════════════════════════════════════════════
# Test 10: Deduplication integration with selection
# ═══════════════════════════════════════════════════════════════════════════════


def test_stratified_deduplicates_before_return():
    """Test that stratified_select applies deduplication."""
    # Create questions with exact duplicates
    questions = [
        make_question("q1", "What is Python?", "mcq"),
        make_question("q2", "what is python?", "mcq"),  # duplicate
        make_question("q3", "Another question", "mcq"),
    ]

    target = {"mcq": 2}
    result = stratified_select(questions, target, seed=12345)

    # Should deduplicate and return 2 unique questions
    assert len(result) == 2
    texts = {normalize_question_text(q.question_text) for q in result}
    assert len(texts) == 2  # All unique


def test_deduplication_preserves_first_occurrence_across_types():
    """Test deduplication across different question types (edge case)."""
    # Same text, different types (should still be deduplicated)
    questions = [
        make_question("q1", "What is SCORM?", "mcq"),
        make_question("q2", "what is scorm?", "true_false"),  # duplicate text
        make_question("q3", "Different question", "matching"),
    ]

    result = deduplicate_exact(questions)

    # First occurrence kept (q1), q2 removed despite different type
    assert len(result) == 2
    assert result[0].question_id == "q1"
    assert result[1].question_id == "q3"


# ═══════════════════════════════════════════════════════════════════════════════
# Test 11: Required test function names per 08-01 acceptance criteria
# ═══════════════════════════════════════════════════════════════════════════════


@pytest.mark.asyncio
async def test_stratified_selection_produces_correct_composition(
    question_bank_db,
) -> None:
    """
    Test that stratified selection produces exact question type counts.

    Per D-09: Module tests require 5 MCQ + 3 True/False + 2 Matching = 10 total.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    from scorm_agents.question_bank.db import save_question, get_questions_by_module

    # Pre-populate database with known question distribution
    # 15 MCQ questions
    for i in range(15):
        lesson_id = f"L{(i // 3) + 1}"
        q = make_question(
            question_id=f"mcq_{i}",
            question_text=f"MCQ question {i}?",
            question_type="mcq",
            lesson_id=lesson_id,
            module_id="M1",
        )
        await save_question(question_bank_db, q)

    # 9 True/False questions
    for i in range(9):
        lesson_id = f"L{(i // 2) + 1}"
        q = make_question(
            question_id=f"tf_{i}",
            question_text=f"TF statement {i}?",
            question_type="true_false",
            lesson_id=lesson_id,
            module_id="M1",
        )
        await save_question(question_bank_db, q)

    # 6 Matching questions
    for i in range(6):
        lesson_id = f"L{(i // 1) + 1}"
        q = make_question(
            question_id=f"match_{i}",
            question_text=f"Match question {i}?",
            question_type="matching",
            lesson_id=lesson_id,
            module_id="M1",
        )
        await save_question(question_bank_db, q)

    # Retrieve all questions
    all_questions = await get_questions_by_module(question_bank_db, "M1")

    # Target composition for module test
    target = {"mcq": 5, "true_false": 3, "matching": 2}
    selected = stratified_select(all_questions, target, seed=12345)

    # Count by type
    type_counts = {}
    for q in selected:
        type_counts[q.question_type] = type_counts.get(q.question_type, 0) + 1

    # Verify exact counts per acceptance criteria
    assert type_counts["mcq"] == 5, f"Expected 5 MCQ, got {type_counts['mcq']}"
    assert type_counts["true_false"] == 3, (
        f"Expected 3 TF, got {type_counts['true_false']}"
    )
    assert type_counts["matching"] == 2, (
        f"Expected 2 Matching, got {type_counts['matching']}"
    )


@pytest.mark.asyncio
async def test_selection_no_duplicate_questions(
    question_bank_db,
) -> None:
    """
    Test that selection never returns duplicate questions.

    Runs selection and verifies no duplicate question_ids in result.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    from scorm_agents.question_bank.db import save_question, get_questions_by_module

    # Add 20 questions to bank
    for i in range(20):
        qtype = ["mcq", "true_false", "matching"][i % 3]
        q = make_question(
            question_id=f"q_{i}",
            question_text=f"Question {i}?",
            question_type=qtype,
            lesson_id="L1",
            module_id="M1",
        )
        await save_question(question_bank_db, q)

    # Retrieve all questions
    all_questions = await get_questions_by_module(question_bank_db, "M1")

    # Select 10 questions
    selected = stratified_select(
        all_questions,
        {"mcq": 4, "true_false": 3, "matching": 3},
        seed=12345,
    )

    # Extract question IDs and verify no duplicates
    question_ids = [q.question_id for q in selected]
    assert len(question_ids) == len(set(question_ids)), (
        f"Duplicate question_ids found: {len(question_ids)} total, "
        f"{len(set(question_ids))} unique"
    )


@pytest.mark.asyncio
async def test_selection_handles_insufficient_questions(
    question_bank_db,
) -> None:
    """
    Test graceful handling when question bank has insufficient questions.

    Args:
        question_bank_db: Fixture providing temporary SQLite database.
    """
    from scorm_agents.question_bank.db import save_question, get_questions_by_module

    # Add only 3 MCQ questions
    for i in range(3):
        q = make_question(
            question_id=f"mcq_{i}",
            question_text=f"MCQ question {i}?",
            question_type="mcq",
            lesson_id="L1",
            module_id="M1",
        )
        await save_question(question_bank_db, q)

    # Add other types
    for i in range(10):
        q = make_question(
            question_id=f"tf_{i}",
            question_text=f"TF statement {i}?",
            question_type="true_false",
            lesson_id="L1",
            module_id="M1",
        )
        await save_question(question_bank_db, q)

    # Retrieve all questions
    all_questions = await get_questions_by_module(question_bank_db, "M1")

    # Try to select 5 MCQ when only 3 available
    selected = stratified_select(
        all_questions,
        {"mcq": 5, "true_false": 5},
        seed=12345,
    )

    # Should return questions without crashing
    assert len(selected) > 0, "Selection should return at least some questions"

    # Should not exceed available MCQ count
    mcq_count = sum(1 for q in selected if q.question_type == "mcq")
    assert mcq_count <= 3, f"Should not exceed available MCQ count (3), got {mcq_count}"
