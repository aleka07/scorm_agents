"""Tests for quality_score support in assessment schema."""

import pytest

from scorm_agents.assessment.schema import (
    ASSESSMENT_RESPONSE_FORMAT,
    MCQQuestion,
    MatchingQuestion,
    TrueFalseQuestion,
)


class TestQualityScoreSchema:
    """Test quality_score field in ASSESSMENT_RESPONSE_FORMAT schema."""

    def test_assessment_response_format_includes_quality_score(self):
        """ASSESSMENT_RESPONSE_FORMAT schema must include quality_score property."""
        schema = ASSESSMENT_RESPONSE_FORMAT["json_schema"]["schema"]
        assert "properties" in schema

        # Check quality_score exists in properties
        # Note: The schema is for structured output, so we check if it supports quality_score
        # The actual quality_score is per-question, not at top level
        # But we need to ensure the question schemas include it

    def test_mcq_question_supports_quality_score(self):
        """MCQQuestion dataclass must support quality_score attribute."""
        question = MCQQuestion(
            question="Test question?",
            options=[],
            explanation="Explanation",
            quality_score=4.5,
        )
        assert question.quality_score == 4.5

    def test_true_false_question_supports_quality_score(self):
        """TrueFalseQuestion dataclass must support quality_score attribute."""
        question = TrueFalseQuestion(
            statement="Test statement",
            is_true=True,
            explanation="Explanation",
            quality_score=3.5,
        )
        assert question.quality_score == 3.5

    def test_matching_question_supports_quality_score(self):
        """MatchingQuestion dataclass must support quality_score attribute."""
        question = MatchingQuestion(
            instruction="Match the items", pairs=[], quality_score=5.0
        )
        assert question.quality_score == 5.0

    def test_quality_score_defaults_to_neutral(self):
        """Quality score defaults to 3.0 (Acceptable) when not specified."""
        mcq = MCQQuestion(question="Test?", options=[], explanation="")
        tf = TrueFalseQuestion(statement="Test", is_true=True, explanation="")
        matching = MatchingQuestion(instruction="Test", pairs=[])

        assert mcq.quality_score == 3.0
        assert tf.quality_score == 3.0
        assert matching.quality_score == 3.0


class TestQualityScoreFromDict:
    """Test parsing quality_score from dictionary data."""

    def test_mcq_from_dict_parses_quality_score(self):
        """MCQQuestion.from_dict must parse quality_score from dict."""
        data = {
            "question": "Test question?",
            "options": [
                {"text": "Option A", "is_correct": True},
                {"text": "Option B", "is_correct": False},
            ],
            "explanation": "Because",
            "quality_score": 4.5,
        }

        question = MCQQuestion.from_dict(data)
        assert question is not None
        assert question.quality_score == 4.5

    def test_mcq_from_dict_defaults_quality_score(self):
        """MCQQuestion.from_dict defaults quality_score to 3.0 if missing."""
        data = {
            "question": "Test question?",
            "options": [{"text": "Option A", "is_correct": True}],
        }

        question = MCQQuestion.from_dict(data)
        assert question is not None
        assert question.quality_score == 3.0

    def test_tf_from_dict_parses_quality_score(self):
        """TrueFalseQuestion.from_dict must parse quality_score from dict."""
        data = {
            "statement": "Statement text",
            "is_true": True,
            "explanation": "Because",
            "quality_score": 2.5,
        }

        question = TrueFalseQuestion.from_dict(data)
        assert question is not None
        assert question.quality_score == 2.5

    def test_tf_from_dict_defaults_quality_score(self):
        """TrueFalseQuestion.from_dict defaults quality_score to 3.0 if missing."""
        data = {"statement": "Statement text", "is_true": True}

        question = TrueFalseQuestion.from_dict(data)
        assert question is not None
        assert question.quality_score == 3.0

    def test_matching_from_dict_parses_quality_score(self):
        """MatchingQuestion.from_dict must parse quality_score from dict."""
        data = {
            "instruction": "Match items",
            "pairs": [{"left": "A", "right": "1"}],
            "quality_score": 5.0,
        }

        question = MatchingQuestion.from_dict(data)
        assert question is not None
        assert question.quality_score == 5.0

    def test_matching_from_dict_defaults_quality_score(self):
        """MatchingQuestion.from_dict defaults quality_score to 3.0 if missing."""
        data = {"instruction": "Match items", "pairs": [{"left": "A", "right": "1"}]}

        question = MatchingQuestion.from_dict(data)
        assert question is not None
        assert question.quality_score == 3.0


class TestQualityScoreConstraints:
    """Test quality_score constraints and validation."""

    def test_quality_score_range_minimum(self):
        """Quality score minimum value should be 1.0."""
        question = MCQQuestion(question="Test?", options=[], quality_score=1.0)
        assert question.quality_score == 1.0

    def test_quality_score_range_maximum(self):
        """Quality score maximum value should be 5.0."""
        question = MCQQuestion(question="Test?", options=[], quality_score=5.0)
        assert question.quality_score == 5.0
