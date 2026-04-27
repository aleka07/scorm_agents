"""Question Bank data models — Question, MCQOption, MatchingPair."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic.dataclasses import dataclass as pydantic_dataclass

logger = logging.getLogger(__name__)

QuestionType = Literal["mcq", "true_false", "matching"]
Difficulty = Literal["easy", "medium", "hard"]


@pydantic_dataclass
class Question:
    """A question in the Question Bank with full QBANK-03 metadata."""

    question_id: str
    lesson_id: str
    module_id: str
    course_id: str
    question_type: QuestionType
    difficulty: Difficulty
    quality_score: Annotated[float, Field(ge=0, le=5)]
    question_text: str
    correct_answer: str
    created_at: str
    used_in_tests: int = 0
    generation_pass: Annotated[int, Field(ge=1, le=3)] = 1
    language: str = "en"

    @field_validator("generation_pass")
    @classmethod
    def validate_generation_pass(cls, v: int) -> int:
        """Ensure generation_pass is 1, 2, or 3."""
        if v not in (1, 2, 3):
            raise ValueError("generation_pass must be 1, 2, or 3")
        return v

    def to_dict(self) -> dict:
        """Convert Question to dictionary."""
        return {
            "question_id": self.question_id,
            "lesson_id": self.lesson_id,
            "module_id": self.module_id,
            "course_id": self.course_id,
            "question_type": self.question_type,
            "difficulty": self.difficulty,
            "quality_score": self.quality_score,
            "question_text": self.question_text,
            "correct_answer": self.correct_answer,
            "created_at": self.created_at,
            "used_in_tests": self.used_in_tests,
            "generation_pass": self.generation_pass,
            "language": self.language,
        }

    def to_json(self) -> str:
        """Serialize Question to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, data: dict) -> Question | None:
        """Create Question from dict, returning None if data is malformed."""
        if not isinstance(data, dict):
            logger.warning(
                "Question.from_dict received non-dict data: %r (type: %s)",
                data,
                type(data).__name__,
            )
            return None
        try:
            return cls(
                question_id=data["question_id"],
                lesson_id=data["lesson_id"],
                module_id=data["module_id"],
                course_id=data["course_id"],
                question_type=data["question_type"],
                difficulty=data["difficulty"],
                quality_score=float(data["quality_score"]),
                question_text=data["question_text"],
                correct_answer=data["correct_answer"],
                created_at=data["created_at"],
                used_in_tests=data.get("used_in_tests", 0),
                generation_pass=data.get("generation_pass", 1),
                language=data.get("language", "ru"),
            )
        except (KeyError, TypeError, ValueError) as e:
            logger.warning(
                "Question.from_dict failed to parse data: %r, error: %s",
                data,
                e,
            )
            return None


@pydantic_dataclass
class MCQOption:
    """A single option for a multiple-choice question."""

    option_id: str
    question_id: str
    option_text: str
    is_correct: bool
    display_order: int = 0

    def to_dict(self) -> dict:
        """Convert MCQOption to dictionary."""
        return {
            "option_id": self.option_id,
            "question_id": self.question_id,
            "option_text": self.option_text,
            "is_correct": self.is_correct,
            "display_order": self.display_order,
        }

    @classmethod
    def from_dict(cls, data: dict) -> MCQOption | None:
        """Create MCQOption from dict, returning None if data is malformed."""
        if not isinstance(data, dict):
            logger.warning(
                "MCQOption.from_dict received non-dict data: %r (type: %s)",
                data,
                type(data).__name__,
            )
            return None
        try:
            return cls(
                option_id=data["option_id"],
                question_id=data["question_id"],
                option_text=data["option_text"],
                is_correct=bool(data["is_correct"]),
                display_order=data.get("display_order", 0),
            )
        except (KeyError, TypeError, ValueError) as e:
            logger.warning(
                "MCQOption.from_dict failed to parse data: %r, error: %s",
                data,
                e,
            )
            return None


@pydantic_dataclass
class MatchingPair:
    """A single pair in a matching question."""

    pair_id: str
    question_id: str
    left_text: str
    right_text: str
    display_order: int = 0

    def to_dict(self) -> dict:
        """Convert MatchingPair to dictionary."""
        return {
            "pair_id": self.pair_id,
            "question_id": self.question_id,
            "left_text": self.left_text,
            "right_text": self.right_text,
            "display_order": self.display_order,
        }

    @classmethod
    def from_dict(cls, data: dict) -> MatchingPair | None:
        """Create MatchingPair from dict, returning None if data is malformed."""
        if not isinstance(data, dict):
            logger.warning(
                "MatchingPair.from_dict received non-dict data: %r (type: %s)",
                data,
                type(data).__name__,
            )
            return None
        try:
            return cls(
                pair_id=data["pair_id"],
                question_id=data["question_id"],
                left_text=data["left_text"],
                right_text=data["right_text"],
                display_order=data.get("display_order", 0),
            )
        except (KeyError, TypeError, ValueError) as e:
            logger.warning(
                "MatchingPair.from_dict failed to parse data: %r, error: %s",
                data,
                e,
            )
            return None
