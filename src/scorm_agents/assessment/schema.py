"""Assessment data models — MCQ, True/False, Matching questions."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field


@dataclass
class MCQOption:
    """A single option for a multiple-choice question."""

    text: str
    is_correct: bool


@dataclass
class MCQQuestion:
    """Multiple-choice question with 4 options."""

    question: str
    options: list[MCQOption] = field(default_factory=list)
    explanation: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> MCQQuestion:
        return cls(
            question=data["question"],
            options=[MCQOption(**o) for o in data.get("options", [])],
            explanation=data.get("explanation", ""),
        )


@dataclass
class TrueFalseQuestion:
    """True/False statement with explanation."""

    statement: str
    is_true: bool
    explanation: str = ""

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> TrueFalseQuestion:
        return cls(
            statement=data["statement"],
            is_true=data["is_true"],
            explanation=data.get("explanation", ""),
        )


@dataclass
class MatchingPair:
    """A single pair in a matching question."""

    left: str
    right: str


@dataclass
class MatchingQuestion:
    """Matching question with pairs of related items."""

    instruction: str
    pairs: list[MatchingPair] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "instruction": self.instruction,
            "pairs": [asdict(p) for p in self.pairs],
        }

    @classmethod
    def from_dict(cls, data: dict) -> MatchingQuestion:
        return cls(
            instruction=data["instruction"],
            pairs=[MatchingPair(**p) for p in data.get("pairs", [])],
        )


@dataclass
class LessonAssessment:
    """Assessment for a single lesson — all question types."""

    lesson_title: str
    mcq: list[MCQQuestion] = field(default_factory=list)
    true_false: list[TrueFalseQuestion] = field(default_factory=list)
    matching: list[MatchingQuestion] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "lesson_title": self.lesson_title,
            "mcq": [q.to_dict() for q in self.mcq],
            "true_false": [q.to_dict() for q in self.true_false],
            "matching": [q.to_dict() for q in self.matching],
        }

    @classmethod
    def from_dict(cls, data: dict) -> LessonAssessment:
        return cls(
            lesson_title=data["lesson_title"],
            mcq=[MCQQuestion.from_dict(q) for q in data.get("mcq", [])],
            true_false=[TrueFalseQuestion.from_dict(q) for q in data.get("true_false", [])],
            matching=[MatchingQuestion.from_dict(q) for q in data.get("matching", [])],
        )


@dataclass
class CourseAssessment:
    """All assessments for a course — one per lesson."""

    assessments: list[LessonAssessment] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "assessments": [a.to_dict() for a in self.assessments],
        }

    def to_json(self) -> str:
        """Serialize to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

    @classmethod
    def from_dict(cls, data: dict) -> CourseAssessment:
        return cls(
            assessments=[
                LessonAssessment.from_dict(a)
                for a in data.get("assessments", [])
            ],
        )

    @classmethod
    def from_json(cls, data: str) -> CourseAssessment:
        """Deserialize from a JSON string."""
        return cls.from_dict(json.loads(data))
