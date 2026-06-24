"""Question Bank selection algorithms — stratified sampling and deduplication.

This module implements random question selection with:
- Stratified sampling for question type distribution (QBANK-04)
- Exact-match deduplication (QBANK-05)
- Configurable random seed for reproducibility (D-12, D-13)
- Proportional distribution for final test quotas (D-05, D-06, D-07)
"""

from __future__ import annotations

import hashlib
import logging
import random
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    import aiosqlite

    from scorm_agents.architect.schema import CourseStructure
    from scorm_agents.question_bank.schema import Question, QuestionType

logger = logging.getLogger(__name__)

# Target compositions per D-09
MODULE_TEST_COMPOSITION: dict[str, int] = {
    "mcq": 5,
    "true_false": 3,
    "matching": 2,
}  # 10 questions total

FINAL_TEST_COMPOSITION: dict[str, int] = {
    "mcq": 10,
    "true_false": 6,
    "matching": 4,
}  # 20 questions total


def normalize_question_text(text: str) -> str:
    """Normalize question text for comparison.

    Strips whitespace and lowercases input for exact deduplication per D-14.

    Args:
        text: Raw question text.

    Returns:
        Normalized text suitable for comparison.

    Example:
        >>> normalize_question_text("  What is Python?  ")
        'what is python?'
        >>> normalize_question_text("UPPER CASE")
        'upper case'
    """
    return text.strip().lower()


def deduplicate_exact(questions: list["Question"]) -> list["Question"]:
    """Remove exact duplicate questions by normalized text.

    Uses O(1) set lookup for efficiency. Preserves order, keeping first
    occurrence and removing subsequent duplicates per D-14, D-16, D-17.

    Args:
        questions: List of questions, potentially with duplicates.

    Returns:
        List with duplicates removed, order preserved.

    Example:
        >>> q1 = Question(..., question_text="What is Python?")
        >>> q2 = Question(..., question_text="what is python?")  # duplicate
        >>> q3 = Question(..., question_text="What is SCORM?")
        >>> deduplicate_exact([q1, q2, q3])
        [q1, q3]  # q2 removed as duplicate
    """
    seen: set[str] = set()
    unique: list["Question"] = []

    for q in questions:
        normalized = normalize_question_text(q.question_text)
        if normalized not in seen:
            seen.add(normalized)
            unique.append(q)
        else:
            logger.debug(f"Removing duplicate question: {q.question_id}")

    removed_count = len(questions) - len(unique)
    if removed_count > 0:
        logger.info(f"Deduplication removed {removed_count} duplicate questions")

    return unique


def stratified_select(
    questions: list["Question"],
    target_composition: dict[str, int],
    seed: int | None = None,
) -> list["Question"]:
    """Select questions with stratified sampling and rebalancing.

    Implements stratified sampling per D-09, D-10:
    1. Group questions by type
    2. First pass: select up to quota from each type
    3. Track deficits when available < quota
    4. Second pass: redistribute deficits proportionally from types with surplus
    5. Apply deduplicate_exact() before returning

    Args:
        questions: Pool of available questions.
        target_composition: Desired count per type, e.g., {"mcq": 5, ...}.
        seed: Optional random seed for reproducibility.

    Returns:
        Selected questions matching target composition (or as close as possible).

    Raises:
        ValueError: If questions list is empty or target_composition invalid.

    Example:
        >>> selected = stratified_select(
        ...     questions,
        ...     {"mcq": 5, "true_false": 3, "matching": 2},
        ...     seed=12345
        ... )
        >>> len(selected)
        10
    """
    if not questions:
        raise ValueError("Cannot select from empty question pool")

    if not target_composition:
        raise ValueError("Target composition cannot be empty")

    # Initialize RNG with seed if provided
    rng = random.Random(seed)

    # Group questions by type
    by_type: dict[str, list["Question"]] = {}
    for q in questions:
        by_type.setdefault(q.question_type, []).append(q)

    selected: list["Question"] = []
    deficits: dict[str, int] = {}  # Types that need more questions
    surpluses: dict[str, int] = {}  # Types with extra questions available

    # First pass: select up to quota from each type
    for qtype, quota in target_composition.items():
        available = by_type.get(qtype, [])
        # Shuffle available questions for randomness
        shuffled = available.copy()
        rng.shuffle(shuffled)

        # Select up to quota
        to_select = min(quota, len(shuffled))
        selected.extend(shuffled[:to_select])

        # Track deficit or surplus
        if to_select < quota:
            deficits[qtype] = quota - to_select
        elif len(shuffled) > quota:
            surpluses[qtype] = len(shuffled) - quota

    # Second pass: redistribute deficits from surpluses
    if deficits:
        # Calculate total surplus
        total_surplus = sum(surpluses.values())
        total_deficit = sum(deficits.values())

        logger.debug(
            f"Rebalancing: {total_deficit} deficit, {total_surplus} surplus available"
        )

        # Redistribute proportionally from surpluses
        for deficit_type, deficit_amount in deficits.items():
            for surplus_type, surplus_amount in surpluses.items():
                if surplus_amount <= 0 or deficit_amount <= 0:
                    continue

                # Calculate how many to take from this surplus
                # Proportional to surplus share
                if total_surplus > 0:
                    take = min(
                        surplus_amount,
                        max(1, deficit_amount * surplus_amount // total_surplus),
                    )
                else:
                    take = 0

                # Don't take more than available or needed
                take = min(take, surplus_amount, deficit_amount)

                if take > 0:
                    # Get additional questions from surplus type
                    available_surplus = [
                        q for q in by_type.get(surplus_type, []) if q not in selected
                    ]
                    rng.shuffle(available_surplus)
                    additional = available_surplus[:take]

                    selected.extend(additional)
                    surpluses[surplus_type] -= len(additional)
                    deficits[deficit_type] -= len(additional)
                    deficit_amount -= len(additional)

                    logger.debug(
                        f"Rebalanced: took {len(additional)} {surplus_type} "
                        f"for {deficit_type} deficit"
                    )

        # Log any remaining deficits
        remaining_deficit = sum(deficits.values())
        if remaining_deficit > 0:
            logger.warning(
                f"Could not fully rebalance: {remaining_deficit} questions "
                "still missing after redistribution"
            )

    # Apply deduplication
    selected = deduplicate_exact(selected)

    # Log results
    total_target = sum(target_composition.values())
    logger.info(
        f"Stratified selection: {len(selected)}/{total_target} questions (seed={seed})"
    )

    return selected


def get_seed(seed_config: str, course_id: str) -> int | None:
    """Determine random seed from configuration.

    Per D-12, D-13:
    - "auto": Return deterministic integer based on course_id hash
    - "random": Return None (truly random)
    - Integer string: Return parsed integer

    Args:
        seed_config: Configuration value ("auto", "random", or integer string).
        course_id: Course identifier (used when seed_config="auto").

    Returns:
        Integer seed or None for random selection.

    Raises:
        ValueError: If seed_config is an invalid integer string.

    Example:
        >>> get_seed("auto", "course-123")  # Same integer every time for course-123
        123456789...
        >>> get_seed("random", "any")  # Random selection
        None
        >>> get_seed("12345", "any")  # Fixed seed
        12345
    """
    if seed_config == "auto":
        # Hash course_id to get deterministic seed
        hash_bytes = hashlib.sha256(course_id.encode()).digest()[:8]
        seed = int.from_bytes(hash_bytes, "big")
        logger.debug(f"Auto seed for {course_id}: {seed}")
        return seed

    if seed_config == "random":
        return None

    # Try to parse as integer
    try:
        seed = int(seed_config)
        return seed
    except ValueError as e:
        raise ValueError(
            f"Invalid seed config: '{seed_config}'. "
            "Use 'auto', 'random', or an integer."
        ) from e


def calculate_final_test_quotas(
    course_structure: "CourseStructure",
    total_questions: int = 20,
) -> dict[str, int]:
    """Calculate per-module quotas for final test.

    Distributes questions proportionally by lesson count per D-05, D-06, D-07:
    - quota_per_module = (lessons_in_module / total_lessons) × total_questions
    - Round down all quotas
    - Distribute remainder to modules with largest fractional parts

    Args:
        course_structure: Complete course structure with all modules.
        total_questions: Total questions for final test (default 20).

    Returns:
        Dict mapping module_id to quota count.

    Example:
        >>> course = CourseStructure(
        ...     modules=[
        ...         Module(lessons=[...]*2),  # 2 lessons
        ...         Module(lessons=[...]*3),  # 3 lessons
        ...         Module(lessons=[...]*1),  # 1 lesson
        ...     ]
        ... )
        >>> calculate_final_test_quotas(course, 20)
        {'module_0': 7, 'module_1': 10, 'module_2': 3}  # Sums to 20
    """
    # Calculate total lessons
    total_lessons = sum(len(m.lessons) for m in course_structure.modules)

    if total_lessons == 0:
        logger.warning("Course has no lessons, returning empty quotas")
        return {}

    # Calculate raw quotas with fractional parts
    module_data: list[
        tuple[str, int, float]
    ] = []  # (module_id, lesson_count, raw_quota)
    for i, module in enumerate(course_structure.modules):
        module_id = f"module_{i}"  # Must match storage format (underscore, not hyphen)
        lesson_count = len(module.lessons)
        raw_quota = (lesson_count / total_lessons) * total_questions
        module_data.append((module_id, lesson_count, raw_quota))

    # Round down and track remainders
    quotas: dict[str, int] = {}
    remainders: list[tuple[str, float]] = []
    total_allocated = 0

    for module_id, _, raw_quota in module_data:
        base_quota = int(raw_quota)
        quotas[module_id] = base_quota
        total_allocated += base_quota
        remainders.append((module_id, raw_quota - base_quota))

    # Distribute remaining questions to modules with largest fractional parts
    remaining = total_questions - total_allocated
    if remaining > 0:
        # Sort by remainder descending
        remainders.sort(key=lambda x: x[1], reverse=True)

        # Add 1 to top 'remaining' modules
        for i in range(remaining):
            if i < len(remainders):
                module_id = remainders[i][0]
                quotas[module_id] += 1

    logger.info(
        f"Final test quotas: {sum(quotas.values())} questions across "
        f"{len(quotas)} modules"
    )

    return quotas


async def select_module_questions(
    db: aiosqlite.Connection,
    module_id: str,
    seed: int | None = None,
    language: str | None = None,
    course_id: str | None = None,
) -> list["Question"]:
    """Select questions for a module test (10 questions).

    Args:
        db: Database connection.
        module_id: ID of the module to select questions for.
        seed: Optional random seed for reproducibility.
        language: Optional language filter ('ru' or 'kk').
        course_id: Optional course filter. Should be passed in the pipeline: the
            shared bank reuses module_id across courses, so without it the test
            can include questions from a different course.

    Returns:
        List of 10 selected questions (or fewer if insufficient bank).
    """
    from scorm_agents.question_bank.db import get_questions_by_module

    # Get all questions for module, filtered by language and course
    all_questions = await get_questions_by_module(
        db, module_id, language=language, course_id=course_id
    )

    if not all_questions:
        logger.warning(f"No questions found for module {module_id} (language={language})")
        return []

    # Apply stratified selection
    selected = stratified_select(
        all_questions,
        MODULE_TEST_COMPOSITION,
        seed=seed,
    )

    logger.info(f"Selected {len(selected)} questions for module {module_id} test")
    return selected


async def select_final_questions(
    db: aiosqlite.Connection,
    course_structure: "CourseStructure",
    seed: int | None = None,
    language: str | None = None,
    course_id: str | None = None,
) -> list["Question"]:
    """Select questions for final test (20 questions across all modules).

    Args:
        db: Database connection.
        course_structure: Complete course structure.
        seed: Optional random seed for reproducibility.
        language: Optional language filter ('ru' or 'kk').
        course_id: Optional course filter. Should be passed in the pipeline so the
            final test does not pull questions from a different course (module_id
            is reused across courses in the shared bank).

    Returns:
        List of selected questions (target 20, may be fewer if insufficient).
    """
    from scorm_agents.question_bank.db import get_questions_by_module

    # Calculate quotas per module
    quotas = calculate_final_test_quotas(course_structure)

    if not quotas:
        logger.warning("No module quotas calculated, returning empty list")
        return []

    # Select questions from each module
    all_selected: list["Question"] = []

    for module_idx, (module_id, quota) in enumerate(quotas.items()):
        # Get questions for this module, filtered by language and course
        module_questions = await get_questions_by_module(
            db, module_id, language=language, course_id=course_id
        )

        if not module_questions:
            logger.warning(f"No questions found for module {module_id} (language={language})")
            continue

        # Create target composition for this module's quota
        by_type: dict[str, list["Question"]] = {}
        for q in module_questions:
            by_type.setdefault(q.question_type, []).append(q)

        # Calculate type distribution for this module's quota
        total_available = len(module_questions)
        module_target: dict[str, int] = {}

        for qtype, qlist in by_type.items():
            type_share = len(qlist) / total_available
            type_quota = int(quota * type_share)
            module_target[qtype] = type_quota

        # Adjust to ensure we hit quota exactly
        current_total = sum(module_target.values())
        if current_total < quota:
            largest_type = max(by_type.keys(), key=lambda t: len(by_type[t]))
            module_target[largest_type] += quota - current_total

        # Select from this module
        selected = stratified_select(
            module_questions,
            module_target,
            seed=seed + module_idx
            if seed is not None
            else None,
        )

        all_selected.extend(selected)
        logger.debug(f"Module {module_id}: selected {len(selected)}/{quota} questions")

    # Apply deduplication across all modules
    all_selected = deduplicate_exact(all_selected)

    # Check if we have enough
    if len(all_selected) < 20:
        logger.warning(
            f"Final test has only {len(all_selected)} questions "
            f"(target 20) — insufficient question bank"
        )
    else:
        all_selected = all_selected[:20]

    logger.info(f"Selected {len(all_selected)} questions for final test")
    return all_selected
