"""Tests for assessment schema defensive parsing."""

from __future__ import annotations

import pytest

from scorm_agents.assessment.schema import (
    LessonAssessment,
    MatchingQuestion,
    MCQQuestion,
    TrueFalseQuestion,
)


class TestDefensiveParsing:
    """Test that from_dict methods handle malformed data gracefully."""

    def test_matching_question_from_dict_with_string(self):
        """MatchingQuestion.from_dict should return None for string input."""
        result = MatchingQuestion.from_dict("not a dict")
        assert result is None

    def test_matching_question_from_dict_with_valid_dict(self):
        """MatchingQuestion.from_dict should work with valid dict."""
        data = {
            "instruction": "Match terms with definitions",
            "pairs": [
                {"left": "Term 1", "right": "Definition 1"},
                {"left": "Term 2", "right": "Definition 2"},
            ],
        }
        result = MatchingQuestion.from_dict(data)
        assert result is not None
        assert result.instruction == "Match terms with definitions"
        assert len(result.pairs) == 2

    def test_matching_question_from_dict_with_missing_key(self):
        """MatchingQuestion.from_dict should return None for missing required key."""
        data = {
            "pairs": [{"left": "A", "right": "B"}],
            # missing "instruction"
        }
        result = MatchingQuestion.from_dict(data)
        assert result is None

    def test_mcq_question_from_dict_with_string(self):
        """MCQQuestion.from_dict should return None for string input."""
        result = MCQQuestion.from_dict("not a dict")
        assert result is None

    def test_mcq_question_from_dict_with_valid_dict(self):
        """MCQQuestion.from_dict should work with valid dict."""
        data = {
            "question": "What is 2+2?",
            "options": [
                {"text": "3", "is_correct": False},
                {"text": "4", "is_correct": True},
            ],
            "explanation": "Basic math",
        }
        result = MCQQuestion.from_dict(data)
        assert result is not None
        assert result.question == "What is 2+2?"
        assert len(result.options) == 2

    def test_true_false_question_from_dict_with_string(self):
        """TrueFalseQuestion.from_dict should return None for string input."""
        result = TrueFalseQuestion.from_dict("not a dict")
        assert result is None

    def test_true_false_question_from_dict_with_valid_dict(self):
        """TrueFalseQuestion.from_dict should work with valid dict."""
        data = {
            "statement": "The sky is blue",
            "is_true": True,
            "explanation": "On clear days",
        }
        result = TrueFalseQuestion.from_dict(data)
        assert result is not None
        assert result.statement == "The sky is blue"
        assert result.is_true is True

    def test_lesson_assessment_filters_malformed_matching(self):
        """LessonAssessment should filter out malformed matching questions."""
        data = {
            "lesson_title": "Test Lesson",
            "mcq": [],
            "true_false": [],
            "matching": [
                "This is a string instead of an object",  # malformed
                {
                    "instruction": "Valid matching",
                    "pairs": [
                        {"left": "A", "right": "B"},
                        {"left": "C", "right": "D"},
                    ],
                },  # valid
            ],
        }
        result = LessonAssessment.from_dict(data)
        assert result is not None
        assert result.lesson_title == "Test Lesson"
        assert len(result.matching) == 1  # Only the valid one
        assert result.matching[0].instruction == "Valid matching"

    def test_lesson_assessment_handles_all_malformed(self):
        """LessonAssessment should handle all question types being malformed."""
        data = {
            "lesson_title": "Test Lesson",
            "mcq": ["string", "another string"],
            "true_false": [123, 456],  # integers, not dicts
            "matching": ["string"],
        }
        result = LessonAssessment.from_dict(data)
        assert result is not None
        assert result.lesson_title == "Test Lesson"
        assert len(result.mcq) == 0
        assert len(result.true_false) == 0
        assert len(result.matching) == 0

    def test_lesson_assessment_with_mixed_valid_and_invalid(self):
        """LessonAssessment should keep valid items and filter invalid ones."""
        data = {
            "lesson_title": "Test Lesson",
            "mcq": [
                "invalid",
                {
                    "question": "Valid question?",
                    "options": [{"text": "Yes", "is_correct": True}],
                },
            ],
            "true_false": [
                {"statement": "Valid", "is_true": True},
                None,  # invalid
            ],
            "matching": [
                {"instruction": "Valid", "pairs": [{"left": "A", "right": "B"}]},
            ],
        }
        result = LessonAssessment.from_dict(data)
        assert result is not None
        assert len(result.mcq) == 1
        assert len(result.true_false) == 1
        assert len(result.matching) == 1
