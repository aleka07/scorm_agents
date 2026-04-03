"""Tests for Question Bank schema validation per QBANK-01."""

from __future__ import annotations

import pytest
from datetime import datetime

from scorm_agents.question_bank.schema import (
    MCQOption,
    MatchingPair,
    Question,
    Difficulty,
    QuestionType,
)


def test_question_dataclass_creation():
    """
    Verify: Question dataclass validates with all QBANK-03 metadata fields.

    Expected: Question can be instantiated with question_id, lesson_id, module_id,
             course_id, question_type, difficulty, quality_score, question_text,
             correct_answer, created_at, used_in_tests, generation_pass.
    Implementation: src/scorm_agents/question_bank/schema.py created in 05-01.
    """
    question = Question(
        question_id="q-123",
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="medium",
        quality_score=4.5,
        question_text="What is 2+2?",
        correct_answer="4",
        created_at=datetime.now().isoformat(),
        used_in_tests=0,
        generation_pass=1,
    )

    assert question.question_id == "q-123"
    assert question.lesson_id == "lesson-1"
    assert question.module_id == "module-1"
    assert question.course_id == "course-1"
    assert question.question_type == "mcq"
    assert question.difficulty == "medium"
    assert question.quality_score == 4.5
    assert question.question_text == "What is 2+2?"
    assert question.correct_answer == "4"
    assert question.used_in_tests == 0
    assert question.generation_pass == 1


def test_mcq_option_dataclass_creation():
    """
    Verify: MCQOption dataclass validates with required fields.

    Expected: MCQOption can be instantiated with option_id, question_id,
             option_text, is_correct, display_order.
    Implementation: src/scorm_agents/question_bank/schema.py created in 05-01.
    """
    option = MCQOption(
        option_id="opt-1",
        question_id="q-123",
        option_text="Option A",
        is_correct=True,
        display_order=1,
    )

    assert option.option_id == "opt-1"
    assert option.question_id == "q-123"
    assert option.option_text == "Option A"
    assert option.is_correct is True
    assert option.display_order == 1


def test_matching_pair_dataclass_creation():
    """
    Verify: MatchingPair dataclass validates with required fields.

    Expected: MatchingPair can be instantiated with pair_id, question_id,
             left_text, right_text, display_order.
    Implementation: src/scorm_agents/question_bank/schema.py created in 05-01.
    """
    pair = MatchingPair(
        pair_id="pair-1",
        question_id="q-123",
        left_text="Left side",
        right_text="Right side",
        display_order=2,
    )

    assert pair.pair_id == "pair-1"
    assert pair.question_id == "q-123"
    assert pair.left_text == "Left side"
    assert pair.right_text == "Right side"
    assert pair.display_order == 2


def test_question_type_enum_validation():
    """
    Verify: question_type field only accepts valid enum values.

    Expected: Valid values 'mcq', 'true_false', 'matching' accepted.
             Invalid values raise validation error.
    Implementation: Literal["mcq", "true_false", "matching"] in schema.py.
    """
    # Valid types should work
    for qtype in ["mcq", "true_false", "matching"]:
        q = Question(
            question_id=f"q-{qtype}",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type=qtype,  # type: ignore
            difficulty="easy",
            quality_score=3.0,
            question_text="Test question",
            correct_answer="Answer",
            created_at=datetime.now().isoformat(),
        )
        assert q.question_type == qtype

    # Invalid type should raise validation error
    with pytest.raises((ValueError, TypeError)):
        Question(
            question_id="q-invalid",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="invalid_type",  # type: ignore
            difficulty="easy",
            quality_score=3.0,
            question_text="Test question",
            correct_answer="Answer",
            created_at=datetime.now().isoformat(),
        )


def test_difficulty_enum_validation():
    """
    Verify: difficulty field only accepts valid enum values.

    Expected: Valid values 'easy', 'medium', 'hard' accepted.
             Invalid values raise validation error.
    Implementation: Literal["easy", "medium", "hard"] in schema.py.
    """
    # Valid difficulties should work
    for diff in ["easy", "medium", "hard"]:
        q = Question(
            question_id=f"q-{diff}",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty=diff,  # type: ignore
            quality_score=3.0,
            question_text="Test question",
            correct_answer="Answer",
            created_at=datetime.now().isoformat(),
        )
        assert q.difficulty == diff

    # Invalid difficulty should raise validation error
    with pytest.raises((ValueError, TypeError)):
        Question(
            question_id="q-invalid",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="very_hard",  # type: ignore
            quality_score=3.0,
            question_text="Test question",
            correct_answer="Answer",
            created_at=datetime.now().isoformat(),
        )


def test_quality_score_range_validation():
    """
    Verify: quality_score is float between 0 and 5.

    Expected: Values 0.0-5.0 accepted, outside range raises validation error.
    Implementation: Annotated[float, Field(ge=0, le=5)] in schema.py.
    """
    # Valid scores should work
    for score in [0.0, 2.5, 5.0]:
        q = Question(
            question_id=f"q-{score}",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
            question_type="mcq",
            difficulty="easy",
            quality_score=score,
            question_text="Test question",
            correct_answer="Answer",
            created_at=datetime.now().isoformat(),
        )
        assert q.quality_score == score

    # Invalid scores should raise validation error
    for score in [-0.1, 5.1, 10.0]:
        with pytest.raises(ValueError):
            Question(
                question_id=f"q-bad",
                lesson_id="lesson-1",
                module_id="module-1",
                course_id="course-1",
                question_type="mcq",
                difficulty="easy",
                quality_score=score,
                question_text="Test question",
                correct_answer="Answer",
                created_at=datetime.now().isoformat(),
            )


def test_question_serialization_roundtrip():
    """
    Verify: Question can serialize to dict/JSON and deserialize back.

    Expected: to_dict() → from_dict() produces equivalent Question.
             to_json() preserves all field values.
    Implementation: Methods on dataclass per existing assessment/schema.py pattern.
    """
    original = Question(
        question_id="q-123",
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        question_type="mcq",
        difficulty="medium",
        quality_score=4.5,
        question_text="What is 2+2?",
        correct_answer="4",
        created_at=datetime.now().isoformat(),
        used_in_tests=2,
        generation_pass=2,
    )

    # Test dict roundtrip
    data = original.to_dict()
    restored = Question.from_dict(data)

    assert restored is not None
    assert restored.question_id == original.question_id
    assert restored.lesson_id == original.lesson_id
    assert restored.module_id == original.module_id
    assert restored.course_id == original.course_id
    assert restored.question_type == original.question_type
    assert restored.difficulty == original.difficulty
    assert restored.quality_score == original.quality_score
    assert restored.question_text == original.question_text
    assert restored.correct_answer == original.correct_answer
    assert restored.created_at == original.created_at
    assert restored.used_in_tests == original.used_in_tests
    assert restored.generation_pass == original.generation_pass

    # Test JSON serialization
    json_str = original.to_json()
    assert isinstance(json_str, str)
    assert "q-123" in json_str
    assert "What is 2+2?" in json_str
