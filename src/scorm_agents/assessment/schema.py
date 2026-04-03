"""Assessment data models — MCQ, True/False, Matching questions."""

from __future__ import annotations

import json
import logging
from dataclasses import asdict, dataclass, field

logger = logging.getLogger(__name__)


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
    quality_score: float = 3.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> MCQQuestion | None:
        """Create MCQQuestion from dict, returning None if data is malformed."""
        if not isinstance(data, dict):
            logger.warning(
                "MCQQuestion.from_dict received non-dict data: %r (type: %s)",
                data,
                type(data).__name__,
            )
            return None
        try:
            return cls(
                question=data["question"],
                options=[MCQOption(**o) for o in data.get("options", [])],
                explanation=data.get("explanation", ""),
                quality_score=data.get("quality_score", 3.0),
            )
        except (KeyError, TypeError) as e:
            logger.warning(
                "MCQQuestion.from_dict failed to parse data: %r, error: %s",
                data,
                e,
            )
            return None


@dataclass
class TrueFalseQuestion:
    """True/False statement with explanation."""

    statement: str
    is_true: bool
    explanation: str = ""
    quality_score: float = 3.0

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> TrueFalseQuestion | None:
        """Create TrueFalseQuestion from dict, returning None if data is malformed."""
        if not isinstance(data, dict):
            logger.warning(
                "TrueFalseQuestion.from_dict received non-dict data: %r (type: %s)",
                data,
                type(data).__name__,
            )
            return None
        try:
            return cls(
                statement=data["statement"],
                is_true=data["is_true"],
                explanation=data.get("explanation", ""),
                quality_score=data.get("quality_score", 3.0),
            )
        except (KeyError, TypeError) as e:
            logger.warning(
                "TrueFalseQuestion.from_dict failed to parse data: %r, error: %s",
                data,
                e,
            )
            return None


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
    quality_score: float = 3.0

    def to_dict(self) -> dict:
        return {
            "instruction": self.instruction,
            "pairs": [asdict(p) for p in self.pairs],
            "quality_score": self.quality_score,
        }

    @classmethod
    def from_dict(cls, data: dict) -> MatchingQuestion | None:
        """Create MatchingQuestion from dict, returning None if data is malformed."""
        if not isinstance(data, dict):
            logger.warning(
                "MatchingQuestion.from_dict received non-dict data: %r (type: %s)",
                data,
                type(data).__name__,
            )
            return None
        try:
            return cls(
                instruction=data["instruction"],
                pairs=[MatchingPair(**p) for p in data.get("pairs", [])],
                quality_score=data.get("quality_score", 3.0),
            )
        except (KeyError, TypeError) as e:
            logger.warning(
                "MatchingQuestion.from_dict failed to parse data: %r, error: %s",
                data,
                e,
            )
            return None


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
        """Create LessonAssessment from dict, filtering out malformed questions."""
        # Parse questions, filtering out any that return None (malformed)
        mcq_results = [MCQQuestion.from_dict(q) for q in data.get("mcq", [])]
        mcq = [q for q in mcq_results if q is not None]

        tf_results = [
            TrueFalseQuestion.from_dict(q) for q in data.get("true_false", [])
        ]
        true_false = [q for q in tf_results if q is not None]

        matching_results = [
            MatchingQuestion.from_dict(q) for q in data.get("matching", [])
        ]
        matching = [q for q in matching_results if q is not None]

        # Log if any questions were filtered out
        total_mcq = len(data.get("mcq", []))
        total_tf = len(data.get("true_false", []))
        total_matching = len(data.get("matching", []))

        if len(mcq) < total_mcq:
            logger.warning(
                "Filtered out %d malformed MCQ questions from %d total",
                total_mcq - len(mcq),
                total_mcq,
            )
        if len(true_false) < total_tf:
            logger.warning(
                "Filtered out %d malformed True/False questions from %d total",
                total_tf - len(true_false),
                total_tf,
            )
        if len(matching) < total_matching:
            logger.warning(
                "Filtered out %d malformed Matching questions from %d total",
                total_matching - len(matching),
                total_matching,
            )

        return cls(
            lesson_title=data["lesson_title"],
            mcq=mcq,
            true_false=true_false,
            matching=matching,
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
                LessonAssessment.from_dict(a) for a in data.get("assessments", [])
            ],
        )

    @classmethod
    def from_json(cls, data: str) -> CourseAssessment:
        """Deserialize from a JSON string."""
        return cls.from_dict(json.loads(data))


# JSON Schema for vLLM guided_json structured output
ASSESSMENT_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "mcq": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "question": {"type": "string"},
                    "options": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "text": {"type": "string"},
                                "is_correct": {"type": "boolean"},
                            },
                            "required": ["text", "is_correct"],
                        },
                        "minItems": 2,
                        "maxItems": 4,
                    },
                    "explanation": {"type": "string"},
                },
                "required": ["question", "options"],
            },
            "minItems": 3,
            "maxItems": 5,
        },
        "true_false": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "statement": {"type": "string"},
                    "is_true": {"type": "boolean"},
                    "explanation": {"type": "string"},
                },
                "required": ["statement", "is_true"],
            },
            "minItems": 2,
            "maxItems": 3,
        },
        "matching": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "instruction": {"type": "string"},
                    "pairs": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "left": {"type": "string"},
                                "right": {"type": "string"},
                            },
                            "required": ["left", "right"],
                        },
                        "minItems": 4,
                        "maxItems": 6,
                    },
                },
                "required": ["instruction", "pairs"],
            },
            "minItems": 1,
            "maxItems": 1,
        },
    },
    "required": ["mcq", "true_false", "matching"],
    "additionalProperties": False,
}

# OpenAI-standard response_format for structured output
# Wraps the schema in the required envelope with strict mode
ASSESSMENT_RESPONSE_FORMAT = {
    "type": "json_schema",
    "json_schema": {
        "name": "assessment",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "mcq": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "question": {"type": "string"},
                            "options": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "text": {"type": "string"},
                                        "is_correct": {"type": "boolean"},
                                    },
                                    "required": ["text", "is_correct"],
                                    "additionalProperties": False,
                                },
                            },
                            "explanation": {"type": "string"},
                            "quality_score": {
                                "type": "number",
                                "minimum": 1.0,
                                "maximum": 5.0,
                                "description": "Quality rating 1-5: 5=Excellent, 4=Good, 3=Acceptable, 2=Poor, 1=Invalid",
                            },
                        },
                        "required": [
                            "question",
                            "options",
                            "explanation",
                            "quality_score",
                        ],
                        "additionalProperties": False,
                    },
                },
                "true_false": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "statement": {"type": "string"},
                            "is_true": {"type": "boolean"},
                            "explanation": {"type": "string"},
                            "quality_score": {
                                "type": "number",
                                "minimum": 1.0,
                                "maximum": 5.0,
                                "description": "Quality rating 1-5: 5=Excellent, 4=Good, 3=Acceptable, 2=Poor, 1=Invalid",
                            },
                        },
                        "required": [
                            "statement",
                            "is_true",
                            "explanation",
                            "quality_score",
                        ],
                        "additionalProperties": False,
                    },
                },
                "matching": {
                    "type": "array",
                    "items": {
                        "type": "object",
                        "properties": {
                            "instruction": {"type": "string"},
                            "pairs": {
                                "type": "array",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "left": {"type": "string"},
                                        "right": {"type": "string"},
                                    },
                                    "required": ["left", "right"],
                                    "additionalProperties": False,
                                },
                            },
                            "quality_score": {
                                "type": "number",
                                "minimum": 1.0,
                                "maximum": 5.0,
                                "description": "Quality rating 1-5: 5=Excellent, 4=Good, 3=Acceptable, 2=Poor, 1=Invalid",
                            },
                        },
                        "required": ["instruction", "pairs", "quality_score"],
                        "additionalProperties": False,
                    },
                },
            },
            "required": ["mcq", "true_false", "matching"],
            "additionalProperties": False,
        },
    },
}
