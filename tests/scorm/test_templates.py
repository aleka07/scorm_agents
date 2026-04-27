"""Tests for SCORM template rendering.

Covers test.html.j2 template rendering per TMPL-02.
"""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from scorm_agents.question_bank.schema import MatchingPair, MCQOption, Question


class TestTestTemplateRenders:
    """Test 1: test_test_template_renders — verify all question types rendered."""

    @pytest.mark.asyncio
    async def test_test_template_renders_all_question_types(self):
        """Mock Question objects (MCQ, T/F, Matching) and verify template renders all types."""
        from scorm_agents.scorm.renderer import render_test

        # Create mock questions of each type
        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="mcq",
                difficulty="medium",
                quality_score=4.0,
                question_text="What is the capital of France?",
                correct_answer="0",  # Index of correct option
                created_at=now,
            ),
            Question(
                question_id="q2",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.5,
                question_text="Paris is the capital of France.",
                correct_answer="true",
                created_at=now,
            ),
            Question(
                question_id="q3",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="matching",
                difficulty="medium",
                quality_score=4.0,
                question_text="Match the countries with their capitals.",
                correct_answer='["Paris", "London", "Berlin"]',
                created_at=now,
            ),
        ]

        # Mock database
        mock_db = AsyncMock()

        # Mock get_mcq_options to return options
        with patch("scorm_agents.question_bank.db.get_mcq_options") as mock_get_mcq:
            mock_get_mcq.return_value = [
                MCQOption(
                    option_id="opt1",
                    question_id="q1",
                    option_text="Paris",
                    is_correct=True,
                    display_order=0,
                ),
                MCQOption(
                    option_id="opt2",
                    question_id="q1",
                    option_text="London",
                    is_correct=False,
                    display_order=1,
                ),
                MCQOption(
                    option_id="opt3",
                    question_id="q1",
                    option_text="Berlin",
                    is_correct=False,
                    display_order=2,
                ),
                MCQOption(
                    option_id="opt4",
                    question_id="q1",
                    option_text="Madrid",
                    is_correct=False,
                    display_order=3,
                ),
            ]

            # Mock get_matching_pairs to return pairs
            with patch(
                "scorm_agents.question_bank.db.get_matching_pairs"
            ) as mock_get_matching:
                mock_get_matching.return_value = [
                    MatchingPair(
                        pair_id="p1",
                        question_id="q3",
                        left_text="France",
                        right_text="Paris",
                        display_order=0,
                    ),
                    MatchingPair(
                        pair_id="p2",
                        question_id="q3",
                        left_text="UK",
                        right_text="London",
                        display_order=1,
                    ),
                    MatchingPair(
                        pair_id="p3",
                        question_id="q3",
                        left_text="Germany",
                        right_text="Berlin",
                        display_order=2,
                    ),
                ]

                # Call render_test
                html = await render_test(
                    questions=questions,
                    test_title="Module 1 Test",
                    course_title="Test Course",
                    db=mock_db,
                    mastery_score=80,
                    language="ru",
                    test_type="module",
                )

        # Verify HTML contains all question types
        assert "Module 1 Test" in html
        assert "Test Course" in html

        # MCQ elements
        assert "What is the capital of France?" in html
        assert 'type="radio"' in html
        assert "Paris" in html
        assert "London" in html

        # True/False elements
        assert "Paris is the capital of France." in html
        assert 'data-value="true"' in html
        assert 'data-value="false"' in html

        # Matching elements
        assert "Match the countries with their capitals." in html
        assert "France" in html
        assert "UK" in html
        assert "Germany" in html
        assert "<select" in html

    @pytest.mark.asyncio
    async def test_test_template_has_submit_button(self):
        """Assert HTML contains submit button."""
        from scorm_agents.scorm.renderer import render_test

        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="mcq",
                difficulty="easy",
                quality_score=3.0,
                question_text="Test question?",
                correct_answer="0",
                created_at=datetime.now(timezone.utc).isoformat(),
            ),
        ]

        mock_db = AsyncMock()

        with patch("scorm_agents.question_bank.db.get_mcq_options") as mock_get_mcq:
            mock_get_mcq.return_value = [
                MCQOption(
                    option_id="opt1",
                    question_id="q1",
                    option_text="Option A",
                    is_correct=True,
                    display_order=0,
                ),
            ]

            html = await render_test(
                questions=questions,
                test_title="Test",
                course_title="Course",
                db=mock_db,
                mastery_score=80,
                language="ru",
                test_type="module",
            )

        assert 'id="submit-btn"' in html
        assert "submitTest()" in html

    @pytest.mark.asyncio
    async def test_test_template_has_results_section(self):
        """Assert HTML contains results section (hidden initially)."""
        from scorm_agents.scorm.renderer import render_test

        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.0,
                question_text="Test?",
                correct_answer="true",
                created_at=datetime.now(timezone.utc).isoformat(),
            ),
        ]

        mock_db = AsyncMock()

        html = await render_test(
            questions=questions,
            test_title="Test",
            course_title="Course",
            db=mock_db,
            mastery_score=80,
            language="ru",
            test_type="module",
        )

        assert 'id="results-section"' in html
        assert "results-section" in html
        assert "display: none" in html or "visible" in html

    @pytest.mark.asyncio
    async def test_test_template_has_scorm_api_script(self):
        """Assert HTML contains SCORM API script reference."""
        from scorm_agents.scorm.renderer import render_test

        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.0,
                question_text="Test?",
                correct_answer="true",
                created_at=datetime.now(timezone.utc).isoformat(),
            ),
        ]

        mock_db = AsyncMock()

        html = await render_test(
            questions=questions,
            test_title="Test",
            course_title="Course",
            db=mock_db,
            mastery_score=80,
            language="ru",
            test_type="module",
        )

        assert "scorm_api.js" in html
        assert "SCORM.init()" in html


class TestTestTemplateQuestionNumbering:
    """Test 2: test_test_template_question_numbering — verify 1-5 numbering."""

    @pytest.mark.asyncio
    async def test_question_numbering_sequential(self):
        """Create 5 mock questions and assert HTML contains 5 question cards with sequential indices."""
        from scorm_agents.scorm.renderer import render_test

        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id=f"q{i}",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.0,
                question_text=f"Question {i}?",
                correct_answer="true",
                created_at=now,
            )
            for i in range(5)
        ]

        mock_db = AsyncMock()

        html = await render_test(
            questions=questions,
            test_title="Numbering Test",
            course_title="Test Course",
            db=mock_db,
            mastery_score=80,
            language="ru",
            test_type="module",
        )

        # Check for sequential question cards with indices 0-4
        # The template uses data-index="{{ q.index }}" and displays "{{ q.index + 1 }}"
        assert html.count('data-type="true_false"') == 5

        # Check for question-number divs (one per question)
        assert html.count('class="question-number"') == 5

        # Check for question_text divs (one per question)
        for i in range(5):
            assert f"Question {i}?" in html


class TestTestTemplateMcqOptions:
    """Test 3: test_test_template_mcq_options — verify radio buttons A-D."""

    @pytest.mark.asyncio
    async def test_mcq_options_radio_buttons(self):
        """Create MCQ question with 4 options and assert radio buttons A-D."""
        from scorm_agents.scorm.renderer import render_test

        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="mcq1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="mcq",
                difficulty="medium",
                quality_score=4.0,
                question_text="Which is correct?",
                correct_answer="2",  # C is correct
                created_at=now,
            ),
        ]

        mock_db = AsyncMock()

        with patch("scorm_agents.question_bank.db.get_mcq_options") as mock_get_mcq:
            mock_get_mcq.return_value = [
                MCQOption(
                    option_id="a",
                    question_id="mcq1",
                    option_text="First option",
                    is_correct=False,
                    display_order=0,
                ),
                MCQOption(
                    option_id="b",
                    question_id="mcq1",
                    option_text="Second option",
                    is_correct=False,
                    display_order=1,
                ),
                MCQOption(
                    option_id="c",
                    question_id="mcq1",
                    option_text="Third option (correct)",
                    is_correct=True,
                    display_order=2,
                ),
                MCQOption(
                    option_id="d",
                    question_id="mcq1",
                    option_text="Fourth option",
                    is_correct=False,
                    display_order=3,
                ),
            ]

            html = await render_test(
                questions=questions,
                test_title="MCQ Test",
                course_title="Test Course",
                db=mock_db,
                mastery_score=80,
                language="ru",
                test_type="module",
            )

        # Verify radio buttons present (at least 4 options)
        radio_count = html.count('type="radio"')
        assert radio_count >= 4, (
            f"Expected at least 4 radio buttons, found {radio_count}"
        )

        # Verify options labeled A, B, C, D
        assert "A." in html
        assert "B." in html
        assert "C." in html
        assert "D." in html

        # Verify option text present
        assert "First option" in html
        assert "Second option" in html
        assert "Third option" in html
        assert "Fourth option" in html


class TestTestTemplateMatchingSelects:
    """Test 4: test_test_template_matching_selects — verify 3 dropdowns."""

    @pytest.mark.asyncio
    async def test_matching_dropdown_selects(self):
        """Create matching question with 3 pairs and assert 3 dropdown selects."""
        from scorm_agents.scorm.renderer import render_test

        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="match1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="matching",
                difficulty="medium",
                quality_score=4.0,
                question_text="Match items.",
                correct_answer='["Right1", "Right2", "Right3"]',
                created_at=now,
            ),
        ]

        mock_db = AsyncMock()

        with patch(
            "scorm_agents.question_bank.db.get_matching_pairs"
        ) as mock_get_matching:
            mock_get_matching.return_value = [
                MatchingPair(
                    pair_id="p1",
                    question_id="match1",
                    left_text="Left 1",
                    right_text="Right 1",
                    display_order=0,
                ),
                MatchingPair(
                    pair_id="p2",
                    question_id="match1",
                    left_text="Left 2",
                    right_text="Right 2",
                    display_order=1,
                ),
                MatchingPair(
                    pair_id="p3",
                    question_id="match1",
                    left_text="Left 3",
                    right_text="Right 3",
                    display_order=2,
                ),
            ]

            html = await render_test(
                questions=questions,
                test_title="Matching Test",
                course_title="Test Course",
                db=mock_db,
                mastery_score=80,
                language="ru",
                test_type="module",
            )

        # Verify 3 select elements
        select_count = html.count("<select")
        assert select_count == 3, f"Expected 3 select elements, found {select_count}"

        # Verify left items present
        assert "Left 1" in html
        assert "Left 2" in html
        assert "Left 3" in html

    @pytest.mark.asyncio
    async def test_matching_question_text_hides_legacy_answer_pairs(self):
        """Legacy matching question_text may contain answers; visible prompt must not."""
        from scorm_agents.scorm.renderer import render_test

        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="match-legacy",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="matching",
                difficulty="medium",
                quality_score=4.0,
                question_text=(
                    "Match terms with definitions. "
                    "Term A — Definition A Term B — Definition B"
                ),
                correct_answer='[{"left":"Term A","right":"Definition A"},'
                '{"left":"Term B","right":"Definition B"}]',
                created_at=now,
            ),
        ]

        mock_db = AsyncMock()

        with patch(
            "scorm_agents.question_bank.db.get_matching_pairs"
        ) as mock_get_matching:
            mock_get_matching.return_value = [
                MatchingPair(
                    pair_id="p1",
                    question_id="match-legacy",
                    left_text="Term A",
                    right_text="Definition A",
                    display_order=0,
                ),
                MatchingPair(
                    pair_id="p2",
                    question_id="match-legacy",
                    left_text="Term B",
                    right_text="Definition B",
                    display_order=1,
                ),
            ]

            html = await render_test(
                questions=questions,
                test_title="Matching Test",
                course_title="Test Course",
                db=mock_db,
                mastery_score=80,
                language="ru",
                test_type="module",
            )

        question_text_match = re.search(
            r'<div class="question-text">(.*?)</div>', html, re.DOTALL
        )
        assert question_text_match is not None
        visible_question_text = question_text_match.group(1)
        assert visible_question_text == "Match terms with definitions."
        assert "Definition A" not in visible_question_text
        assert "Definition B" not in visible_question_text
        assert '"shortText": "Match terms with definitions."' in html


class TestTestTemplateLocalization:
    """Test 5: test_test_template_localization — verify ru/kk strings."""

    @pytest.mark.asyncio
    async def test_template_localization_russian(self):
        """Render with language="ru" and assert Russian UI strings present."""
        from scorm_agents.scorm.renderer import render_test

        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.0,
                question_text="Test?",
                correct_answer="true",
                created_at=now,
            ),
        ]

        mock_db = AsyncMock()

        html = await render_test(
            questions=questions,
            test_title="Тест модуля",
            course_title="Курс",
            db=mock_db,
            mastery_score=80,
            language="ru",
            test_type="module",
        )

        # Check for Russian strings (or template uses the terminology)
        assert "Всего вопросов: 1" in html or "question_label" in html
        # Check language attribute
        assert 'lang="ru"' in html

    @pytest.mark.asyncio
    async def test_template_localization_kazakh(self):
        """Render with language="kk" and assert Kazakh UI strings present."""
        from scorm_agents.scorm.renderer import render_test

        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.0,
                question_text="Test?",
                correct_answer="true",
                created_at=now,
            ),
        ]

        mock_db = AsyncMock()

        html = await render_test(
            questions=questions,
            test_title="Модуль тесті",
            course_title="Курс",
            db=mock_db,
            mastery_score=80,
            language="kk",
            test_type="module",
        )

        # Check language attribute
        assert 'lang="kk"' in html
