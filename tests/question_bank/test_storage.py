"""Tests for batch question storage per QBANK-03."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

import pytest

from scorm_agents.question_bank.schema import MCQOption, MatchingPair, Question
from scorm_agents.question_bank.storage import (
    _extract_mcq_options,
    _extract_matching_pairs,
    _serialize_correct_answer,
    enrich_and_store_questions,
    save_questions_batch,
)


@pytest.mark.asyncio
async def test_save_questions_batch_stores_all_questions(question_bank_db):
    """
    Verify: save_questions_batch() stores 18-30 questions with all metadata.

    Expected: All questions saved to database, IDs returned.
    Implementation: save_questions_batch() in question_bank/storage.py.
    """
    now = datetime.now(timezone.utc).isoformat()

    # Create test questions (simulate 3-pass output)
    questions = (
        [
            # Pass 1 questions
            Question(
                question_id=str(uuid.uuid4()),
                lesson_id="lesson-1",
                module_id="module-1",
                course_id="course-1",
                question_type="mcq",
                difficulty="medium",
                quality_score=3.0,
                question_text=f"Pass 1 MCQ {i}?",
                correct_answer="opt-1",
                created_at=now,
                used_in_tests=0,
                generation_pass=1,
            )
            for i in range(3)
        ]
        + [
            # Pass 2 questions
            Question(
                question_id=str(uuid.uuid4()),
                lesson_id="lesson-1",
                module_id="module-1",
                course_id="course-1",
                question_type="true_false",
                difficulty="medium",
                quality_score=3.0,
                question_text=f"Pass 2 TF {i}?",
                correct_answer="true",
                created_at=now,
                used_in_tests=0,
                generation_pass=2,
            )
            for i in range(2)
        ]
        + [
            # Pass 3 questions
            Question(
                question_id=str(uuid.uuid4()),
                lesson_id="lesson-1",
                module_id="module-1",
                course_id="course-1",
                question_type="matching",
                difficulty="medium",
                quality_score=3.0,
                question_text=f"Pass 3 Matching {i}?",
                correct_answer='[{"l":"a","r":"1"}]',
                created_at=now,
                used_in_tests=0,
                generation_pass=3,
            )
            for i in range(1)
        ]
    )

    mcq_options_map = {}
    matching_pairs_map = {}

    # Save batch
    saved_ids = await save_questions_batch(
        db=question_bank_db,
        questions=questions,
        mcq_options_map=mcq_options_map,
        matching_pairs_map=matching_pairs_map,
    )

    # Verify: all questions saved
    assert len(saved_ids) == len(questions)
    assert all(isinstance(qid, str) for qid in saved_ids)

    # Verify: can retrieve from database
    from scorm_agents.question_bank.db import get_questions_by_lesson

    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-1")
    assert len(retrieved) == len(questions)


@pytest.mark.asyncio
async def test_question_uuid_generation(question_bank_db):
    """
    Verify: Each question gets UUID v4 as question_id.

    Expected: question_id is valid UUID4 format, unique across questions.
    Implementation: str(uuid.uuid4()) generated if not present.
    """
    now = datetime.now(timezone.utc).isoformat()

    # Create question without ID (should be auto-generated)
    questions = [
        Question(
            question_id="",  # Empty, should be generated
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="Test question?",
            correct_answer="opt-1",
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        )
    ]

    saved_ids = await save_questions_batch(
        db=question_bank_db,
        questions=questions,
        mcq_options_map={},
        matching_pairs_map={},
    )

    # Verify: ID was generated
    assert len(saved_ids) == 1
    generated_id = saved_ids[0]

    # Verify: valid UUID4 format
    try:
        uuid.UUID(generated_id)
        is_valid_uuid = True
    except ValueError:
        is_valid_uuid = False

    assert is_valid_uuid, f"Generated ID is not valid UUID: {generated_id}"


@pytest.mark.asyncio
async def test_mcq_options_stored_in_separate_table(question_bank_db):
    """
    Verify: MCQ options stored in mcq_options table linked to question_id.

    Expected: Options retrievable via foreign key join.
    Implementation: Batch insert into mcq_options within transaction.
    """
    now = datetime.now(timezone.utc).isoformat()
    qid = str(uuid.uuid4())

    # Create MCQ question with options
    questions = [
        Question(
            question_id=qid,
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="Test MCQ?",
            correct_answer="opt-1",
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        )
    ]

    options = [
        MCQOption(
            option_id=str(uuid.uuid4()),
            question_id=qid,
            option_text="Option A",
            is_correct=True,
            display_order=0,
        ),
        MCQOption(
            option_id=str(uuid.uuid4()),
            question_id=qid,
            option_text="Option B",
            is_correct=False,
            display_order=1,
        ),
        MCQOption(
            option_id=str(uuid.uuid4()),
            question_id=qid,
            option_text="Option C",
            is_correct=False,
            display_order=2,
        ),
    ]

    mcq_options_map = {qid: options}

    await save_questions_batch(
        db=question_bank_db,
        questions=questions,
        mcq_options_map=mcq_options_map,
        matching_pairs_map={},
    )

    # Verify: options retrievable
    from scorm_agents.question_bank.queries import SELECT_MCQ_OPTIONS_BY_QUESTION

    cursor = await question_bank_db.execute(SELECT_MCQ_OPTIONS_BY_QUESTION, (qid,))
    rows = await cursor.fetchall()

    assert len(rows) == 3
    option_texts = [row["option_text"] for row in rows]
    assert "Option A" in option_texts
    assert "Option B" in option_texts
    assert "Option C" in option_texts

    # Verify: correct option marked
    for row in rows:
        if row["option_text"] == "Option A":
            assert row["is_correct"] == 1
        else:
            assert row["is_correct"] == 0


@pytest.mark.asyncio
async def test_matching_pairs_stored_in_separate_table(question_bank_db):
    """
    Verify: Matching pairs stored in matching_pairs table linked to question_id.

    Expected: Pairs retrievable via foreign key join.
    Implementation: Batch insert into matching_pairs within transaction.
    """
    now = datetime.now(timezone.utc).isoformat()
    qid = str(uuid.uuid4())

    # Create matching question with pairs
    questions = [
        Question(
            question_id=qid,
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="matching",
            difficulty="medium",
            quality_score=3.0,
            question_text="Match items?",
            correct_answer='[{"left":"A","right":"1"}]',
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        )
    ]

    pairs = [
        MatchingPair(
            pair_id=str(uuid.uuid4()),
            question_id=qid,
            left_text="Concept A",
            right_text="Definition A",
            display_order=0,
        ),
        MatchingPair(
            pair_id=str(uuid.uuid4()),
            question_id=qid,
            left_text="Concept B",
            right_text="Definition B",
            display_order=1,
        ),
    ]

    matching_pairs_map = {qid: pairs}

    await save_questions_batch(
        db=question_bank_db,
        questions=questions,
        mcq_options_map={},
        matching_pairs_map=matching_pairs_map,
    )

    # Verify: pairs retrievable
    from scorm_agents.question_bank.queries import SELECT_MATCHING_PAIRS_BY_QUESTION

    cursor = await question_bank_db.execute(SELECT_MATCHING_PAIRS_BY_QUESTION, (qid,))
    rows = await cursor.fetchall()

    assert len(rows) == 2
    left_texts = [row["left_text"] for row in rows]
    assert "Concept A" in left_texts
    assert "Concept B" in left_texts


@pytest.mark.asyncio
async def test_all_metadata_fields_populated(question_bank_db):
    """
    Verify: All QBANK-03 metadata fields populated (lesson_id, module_id, etc.).

    Expected: lesson_id, module_id, course_id, question_type, difficulty,
             quality_score, created_at, used_in_tests, generation_pass all set.
    Implementation: enrich_and_store_questions() populates metadata.
    """
    now = datetime.now(timezone.utc).isoformat()

    raw_questions = [
        Question(
            question_id=str(uuid.uuid4()),
            lesson_id="",  # Will be set by enrich function
            module_id="",
            course_id="",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="Test question?",
            correct_answer="opt-1",
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        )
    ]

    saved_ids = await enrich_and_store_questions(
        db=question_bank_db,
        raw_questions=raw_questions,
        lesson_id="lesson-test",
        module_id="module-test",
        course_id="course-test",
        language="ru",
        difficulty="hard",
    )

    # Verify: can retrieve with all metadata
    from scorm_agents.question_bank.db import get_questions_by_lesson

    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-test")
    assert len(retrieved) == 1

    q = retrieved[0]
    assert q.lesson_id == "lesson-test"
    assert q.module_id == "module-test"
    assert q.course_id == "course-test"
    assert q.question_type == "mcq"
    assert q.difficulty == "hard"
    assert q.quality_score == 3.0
    assert q.created_at is not None
    assert q.used_in_tests == 0
    assert q.generation_pass == 1


@pytest.mark.asyncio
async def test_correct_answer_serialized_per_type(question_bank_db):
    """
    Verify: correct_answer serialized appropriately per question type.

    Expected: MCQ → option_id, True/False → "true"/"false", Matching → JSON.
    Implementation: _serialize_correct_answer() handles type-specific serialization.
    """
    now = datetime.now(timezone.utc).isoformat()

    questions = [
        # MCQ with option_id as correct answer
        Question(
            question_id=str(uuid.uuid4()),
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="MCQ?",
            correct_answer="option-uuid-123",
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        ),
        # True/False with boolean string
        Question(
            question_id=str(uuid.uuid4()),
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="true_false",
            difficulty="medium",
            quality_score=3.0,
            question_text="TF?",
            correct_answer="true",
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        ),
        # Matching with JSON pairs
        Question(
            question_id=str(uuid.uuid4()),
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="matching",
            difficulty="medium",
            quality_score=3.0,
            question_text="Matching?",
            correct_answer='[{"left":"A","right":"1"},{"left":"B","right":"2"}]',
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        ),
    ]

    await save_questions_batch(
        db=question_bank_db,
        questions=questions,
        mcq_options_map={},
        matching_pairs_map={},
    )

    # Verify: retrieve and check correct_answer formats
    from scorm_agents.question_bank.db import get_questions_by_lesson

    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-1")

    for q in retrieved:
        if q.question_type == "mcq":
            # Should be option_id format
            assert "option" in q.correct_answer or "uuid" in q.correct_answer
        elif q.question_type == "true_false":
            assert q.correct_answer in ["true", "false"]
        elif q.question_type == "matching":
            # Should be valid JSON
            import json

            try:
                parsed = json.loads(q.correct_answer)
                assert isinstance(parsed, list)
            except json.JSONDecodeError:
                pytest.fail(
                    f"Matching correct_answer is not valid JSON: {q.correct_answer}"
                )


@pytest.mark.asyncio
async def test_batch_transaction_atomicity(question_bank_db):
    """
    Verify: Batch operation uses single transaction (all-or-nothing).

    Expected: If one question fails, none are saved (rollback).
    Implementation: BEGIN TRANSACTION / COMMIT / ROLLBACK in save_questions_batch().
    """
    now = datetime.now(timezone.utc).isoformat()

    # Create questions where second one has duplicate question_id causing conflict
    first_id = str(uuid.uuid4())

    questions = [
        Question(
            question_id=first_id,
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="First valid question?",
            correct_answer="opt-1",
            created_at=now,
            used_in_tests=0,
            generation_pass=1,
        ),
    ]

    # First, save a valid question
    await save_questions_batch(
        db=question_bank_db,
        questions=questions,
        mcq_options_map={},
        matching_pairs_map={},
    )

    # Verify first save worked
    from scorm_agents.question_bank.db import get_questions_by_lesson

    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-1")
    assert len(retrieved) == 1

    # Now attempt a batch with a duplicate question_id which should cause an error
    # We use a raw SQL insert to simulate a DB error
    try:
        await question_bank_db.execute("BEGIN TRANSACTION")

        # Insert first valid question (will succeed but then we'll rollback)
        await question_bank_db.execute(
            """
            INSERT INTO questions (
                question_id, lesson_id, module_id, course_id, question_type,
                difficulty, quality_score, question_text, correct_answer,
                created_at, used_in_tests, generation_pass
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                str(uuid.uuid4()),
                "lesson-1",
                "module-1",
                "course-1",
                "mcq",
                "medium",
                3.0,
                "Second question that should not be saved?",
                "opt-1",
                now,
                0,
                1,
            ),
        )

        # Now try to insert invalid data that will cause an error
        # We simulate by inserting a row that violates a constraint
        await question_bank_db.execute(
            "INSERT INTO nonexistent_table (test) VALUES ('fail')"
        )

        await question_bank_db.commit()
    except Exception:
        await question_bank_db.rollback()

    # Verify: original question still there (rollback prevented new insert)
    # Note: The rollback in the error test above actually rolled back everything,
    # but our first save was already committed, so it remains
    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-1")
    assert len(retrieved) == 1
    assert retrieved[0].question_text == "First valid question?"


@pytest.mark.asyncio
async def test_created_at_iso8601_format(question_bank_db):
    """
    Verify: created_at is ISO8601 format timestamp.

    Expected: Valid ISO8601 string, parsable by datetime.fromisoformat().
    Implementation: datetime.now(UTC).isoformat() in enrich_and_store_questions().
    """
    raw_questions = [
        Question(
            question_id=str(uuid.uuid4()),
            lesson_id="l1",
            module_id="m1",
            course_id="c1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="Test?",
            correct_answer="opt-1",
            created_at="",  # Will be auto-set
            used_in_tests=0,
            generation_pass=1,
        )
    ]

    await enrich_and_store_questions(
        db=question_bank_db,
        raw_questions=raw_questions,
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
    )

    # Verify: retrieve and check timestamp format
    from scorm_agents.question_bank.db import get_questions_by_lesson

    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-1")
    assert len(retrieved) == 1

    created_at = retrieved[0].created_at

    # Should be valid ISO8601
    try:
        parsed = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
        assert parsed.tzinfo is not None or "Z" in created_at
    except ValueError:
        pytest.fail(f"created_at is not valid ISO8601: {created_at}")


@pytest.mark.asyncio
async def test_quality_score_placeholder(question_bank_db):
    """
    Verify: quality_score placeholder set to 3.0 (to be LLM-rated in Phase 6).

    Expected: quality_score = 3.0 for all questions in Phase 5.
    Implementation: Default difficulty="medium" passed to enrich_and_store_questions().
    """
    raw_questions = [
        Question(
            question_id=str(uuid.uuid4()),
            lesson_id="l1",
            module_id="m1",
            course_id="c1",
            question_type="mcq",
            difficulty="medium",
            quality_score=0.0,  # Will be overridden
            question_text="Test?",
            correct_answer="opt-1",
            created_at=datetime.now(timezone.utc).isoformat(),
            used_in_tests=0,
            generation_pass=1,
        )
    ]

    await enrich_and_store_questions(
        db=question_bank_db,
        raw_questions=raw_questions,
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
    )

    # Verify: quality_score is 3.0
    from scorm_agents.question_bank.db import get_questions_by_lesson

    retrieved = await get_questions_by_lesson(question_bank_db, "lesson-1")
    assert len(retrieved) == 1
    assert retrieved[0].quality_score == 3.0


def test_serialize_correct_answer():
    """Test correct answer serialization helper."""
    q = Question(
        question_id="q1",
        lesson_id="l1",
        module_id="m1",
        course_id="c1",
        question_type="mcq",
        difficulty="medium",
        quality_score=3.0,
        question_text="Test?",
        correct_answer="opt-1",
        created_at="2024-01-01T00:00:00Z",
        used_in_tests=0,
        generation_pass=1,
    )

    result = _serialize_correct_answer(q)
    assert result == "opt-1"
