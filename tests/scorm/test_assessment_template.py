"""Tests for assessment template (test.html.j2).

Covers SCO-02 and SCO-06 requirements for ModuleTestSCO.
"""

from __future__ import annotations

import json
import re

import pytest
import yaml
from jinja2 import Environment, FileSystemLoader


@pytest.fixture
def jinja_env():
    """Create Jinja2 environment with templates."""
    return Environment(
        loader=FileSystemLoader("src/scorm_agents/scorm/templates"),
        autoescape=False,
    )


@pytest.fixture
def ru_strings():
    """Load Russian UI strings."""
    with open("src/scorm_agents/translations/ru.yaml", "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


@pytest.fixture
def sample_questions():
    """Sample 10 questions (5 MCQ, 3 TF, 2 Matching) for testing."""
    return [
        # 5 MCQ questions
        {
            "question_id": "q1",
            "question_type": "mcq",
            "question_text": "What is the primary safety procedure?",
            "lesson_id": "lesson_1",
            "module_id": "module_1",
        },
        {
            "question_id": "q2",
            "question_type": "mcq",
            "question_text": "Which equipment requires regular inspection?",
            "lesson_id": "lesson_1",
            "module_id": "module_1",
        },
        {
            "question_id": "q3",
            "question_type": "mcq",
            "question_text": "When should protective gear be worn?",
            "lesson_id": "lesson_2",
            "module_id": "module_1",
        },
        {
            "question_id": "q4",
            "question_type": "mcq",
            "question_text": "What is the correct evacuation route?",
            "lesson_id": "lesson_2",
            "module_id": "module_1",
        },
        {
            "question_id": "q5",
            "question_type": "mcq",
            "question_text": "Who is responsible for incident reporting?",
            "lesson_id": "lesson_3",
            "module_id": "module_1",
        },
        # 3 True/False questions
        {
            "question_id": "q6",
            "question_type": "true_false",
            "question_text": "Safety goggles are optional in designated areas.",
            "lesson_id": "lesson_1",
            "module_id": "module_1",
        },
        {
            "question_id": "q7",
            "question_type": "true_false",
            "question_text": "Fire extinguishers should be checked monthly.",
            "lesson_id": "lesson_2",
            "module_id": "module_1",
        },
        {
            "question_id": "q8",
            "question_type": "true_false",
            "question_text": "Emergency exits may be blocked during maintenance.",
            "lesson_id": "lesson_3",
            "module_id": "module_1",
        },
        # 2 Matching questions
        {
            "question_id": "q9",
            "question_type": "matching",
            "question_text": "Match the hazard with the appropriate PPE:",
            "lesson_id": "lesson_1",
            "module_id": "module_1",
        },
        {
            "question_id": "q10",
            "question_type": "matching",
            "question_text": "Match the emergency situation with the correct response:",
            "lesson_id": "lesson_2",
            "module_id": "module_1",
        },
    ]


@pytest.fixture
def mcq_options_map():
    """Sample MCQ options for testing."""
    return {
        "q1": [
            {"option_id": "opt1a", "option_text": "Wear PPE at all times"},
            {"option_id": "opt1b", "option_text": "Report incidents immediately"},
            {"option_id": "opt1c", "option_text": "Follow lockout/tagout procedures"},
            {"option_id": "opt1d", "option_text": "All of the above"},
        ],
        "q2": [
            {"option_id": "opt2a", "option_text": "Fire extinguishers"},
            {"option_id": "opt2b", "option_text": "First aid kits"},
            {"option_id": "opt2c", "option_text": "Safety harnesses"},
            {"option_id": "opt2d", "option_text": "All of the above"},
        ],
        "q3": [
            {"option_id": "opt3a", "option_text": "Only in hazardous zones"},
            {"option_id": "opt3b", "option_text": "During specific operations"},
            {"option_id": "opt3c", "option_text": "At all times in the facility"},
            {"option_id": "opt3d", "option_text": "When supervisor requests"},
        ],
        "q4": [
            {"option_id": "opt4a", "option_text": "Main entrance"},
            {"option_id": "opt4b", "option_text": "Emergency exit A"},
            {"option_id": "opt4c", "option_text": "Emergency exit B"},
            {"option_id": "opt4d", "option_text": "Loading dock"},
        ],
        "q5": [
            {"option_id": "opt5a", "option_text": "Only supervisors"},
            {"option_id": "opt5b", "option_text": "All employees"},
            {"option_id": "opt5c", "option_text": "Safety officers only"},
            {"option_id": "opt5d", "option_text": "Management only"},
        ],
    }


@pytest.fixture
def matching_pairs_map():
    """Sample matching pairs for testing."""
    return {
        "q9": [
            {"left_text": "Chemical exposure", "right_text": "Safety goggles"},
            {"left_text": "Falling objects", "right_text": "Hard hat"},
            {"left_text": "Loud noise", "right_text": "Ear protection"},
        ],
        "q10": [
            {"left_text": "Fire", "right_text": "Evacuate immediately"},
            {"left_text": "Medical emergency", "right_text": "Call first aid team"},
            {"left_text": "Chemical spill", "right_text": "Use spill kit"},
        ],
    }


@pytest.fixture
def shuffled_rights_map():
    """Sample shuffled right-side options for matching questions."""
    return {
        "q9": ["Hard hat", "Safety goggles", "Ear protection"],
        "q10": ["Use spill kit", "Evacuate immediately", "Call first aid team"],
    }


@pytest.fixture
def answers_json():
    """Sample answer key JSON for testing."""
    return json.dumps(
        [
            {"type": "mcq", "question_id": "q1", "correct_option_id": "opt1d"},
            {"type": "mcq", "question_id": "q2", "correct_option_id": "opt2d"},
            {"type": "mcq", "question_id": "q3", "correct_option_id": "opt3c"},
            {"type": "mcq", "question_id": "q4", "correct_option_id": "opt4b"},
            {"type": "mcq", "question_id": "q5", "correct_option_id": "opt5b"},
            {"type": "true_false", "question_id": "q6", "correct_answer": "false"},
            {"type": "true_false", "question_id": "q7", "correct_answer": "true"},
            {"type": "true_false", "question_id": "q8", "correct_answer": "false"},
            {
                "type": "matching",
                "question_id": "q9",
                "correct_pairs": ["Safety goggles", "Hard hat", "Ear protection"],
            },
            {
                "type": "matching",
                "question_id": "q10",
                "correct_pairs": [
                    "Evacuate immediately",
                    "Call first aid team",
                    "Use spill kit",
                ],
            },
        ]
    )


class TestAssessmentTemplate:
    """Test suite for test.html.j2 template."""

    def test_template_renders_with_all_questions(
        self,
        jinja_env,
        sample_questions,
        mcq_options_map,
        matching_pairs_map,
        shuffled_rights_map,
        answers_json,
        ru_strings,
    ):
        """Test 1: Template renders with all 10 questions visible on one page."""
        template = jinja_env.get_template("test.html.j2")

        ui_strings = ru_strings.get("assessment_test", {})

        html = template.render(
            questions=sample_questions,
            mcq_options_map=mcq_options_map,
            matching_pairs_map=matching_pairs_map,
            shuffled_rights_map=shuffled_rights_map,
            answers_json=answers_json,
            test_title="Проверочный тест модуля",
            module_title="Модуль 1: Безопасность",
            course_title="Курс по охране труда",
            language="ru",
            ui_strings=ui_strings,
        )

        # Verify all 10 question cards are present
        question_cards = re.findall(r'data-question-index="(\d+)"', html)
        assert len(question_cards) == 10, (
            f"Expected 10 questions, found {len(question_cards)}"
        )
        assert set(question_cards) == {"0", "1", "2", "3", "4", "5", "6", "7", "8", "9"}

    def test_mastery_score_hardcoded(self, jinja_env):
        """Test 2: MASTERY_PCT = 80 is hardcoded in JavaScript."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=[],
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={},
        )

        # Verify MASTERY_PCT = 80 is hardcoded
        assert "MASTERY_PCT = 80" in html, (
            "MASTERY_PCT = 80 must be hardcoded in JavaScript"
        )

    def test_scorm_interaction_types_mapped_correctly(
        self,
        jinja_env,
        sample_questions,
        mcq_options_map,
        matching_pairs_map,
        shuffled_rights_map,
        answers_json,
    ):
        """Test 3: SCORM interaction types mapped correctly: mcq→'choice', tf→'true-false', matching→'matching'."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=sample_questions,
            mcq_options_map=mcq_options_map,
            matching_pairs_map=matching_pairs_map,
            shuffled_rights_map=shuffled_rights_map,
            answers_json=answers_json,
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={},
        )

        # Verify type mapping is present in JavaScript
        assert '"choice"' in html or "'choice'" in html, (
            "MCQ must map to 'choice' SCORM type"
        )
        assert '"true-false"' in html or "'true-false'" in html, (
            "True/False must map to 'true-false' SCORM type"
        )
        assert '"matching"' in html or "'matching'" in html, (
            "Matching must map to 'matching' SCORM type"
        )

    def test_results_section_hidden_initially(self, jinja_env):
        """Test 4: Results section hidden initially, shown after submit."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=[],
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={
                "result": "Результат",
                "test_passed": "Тест пройден",
                "test_failed": "Тест не пройден",
                "correct_count": "Правильных ответов: {correct} из {total}",
            },
        )

        # Verify results section exists with display: none
        assert 'id="results"' in html, "Results section must exist with id='results'"
        assert 'style="display: none;"' in html, (
            "Results section must be hidden initially"
        )

    def test_scorm_interaction_tracking_implemented(self, jinja_env, sample_questions):
        """Test 5: SCORM interactions tracking implemented with setInteraction calls."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=sample_questions,
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={},
        )

        # Verify SCORM.setInteraction is called
        assert "SCORM.setInteraction(" in html, (
            "Must call SCORM.setInteraction for each question"
        )
        # Verify interaction parameters are set
        assert "cmi.interactions" in html or "interactionIndex" in html, (
            "Must track interactions with proper indexing"
        )

    def test_all_question_types_render_correctly(
        self,
        jinja_env,
        sample_questions,
        mcq_options_map,
        matching_pairs_map,
        shuffled_rights_map,
        answers_json,
    ):
        """Test 6: All question types render correctly (MCQ radio, TF buttons, Matching selects)."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=sample_questions,
            mcq_options_map=mcq_options_map,
            matching_pairs_map=matching_pairs_map,
            shuffled_rights_map=shuffled_rights_map,
            answers_json=answers_json,
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={
                "true_label": "Верно",
                "false_label": "Неверно",
                "select_option": "Выберите вариант",
            },
        )

        # MCQ: Radio buttons
        mcq_radios = re.findall(r'type="radio"[^>]*name="q-[^"]*"', html)
        assert len(mcq_radios) >= 5, (
            f"Expected at least 5 MCQ radios, found {len(mcq_radios)}"
        )

        # True/False: Buttons
        assert 'class="tf-btn"' in html, "True/False buttons must have tf-btn class"
        assert 'onclick="selectTF(' in html or "selectTF" in html, (
            "Must have selectTF handler for TF buttons"
        )

        # Matching: Select dropdowns
        matching_selects = re.findall(r'<select[^>]*name="match-', html)
        assert len(matching_selects) >= 2, (
            f"Expected at least 2 matching selects, found {len(matching_selects)}"
        )

    def test_test_form_exists(self, jinja_env):
        """Test: Test form with id='test-form' must exist."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=[],
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={},
        )

        assert 'id="test-form"' in html, "Form must have id='test-form'"

    def test_submit_button_exists(self, jinja_env, ru_strings):
        """Test: Submit button with translated text must exist."""
        template = jinja_env.get_template("test.html.j2")

        ui_strings = ru_strings.get("assessment_test", {})

        html = template.render(
            questions=[],
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings=ui_strings,
        )

        assert 'type="submit"' in html, "Must have submit button"
        submit_text = ui_strings.get("submit_test", "Отправить тест")
        assert submit_text in html, (
            f"Submit button must show translated text: {submit_text}"
        )

    def test_scorm_init_and_finish_called(self, jinja_env):
        """Test: SCORM.init() and SCORM.finish() must be called."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=[],
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={},
        )

        assert "SCORM.init()" in html, "Must call SCORM.init()"
        assert "SCORM.finish()" in html or "SCORM.finish" in html, (
            "Must call SCORM.finish()"
        )

    def test_scorm_set_score_and_status_called(self, jinja_env):
        """Test: SCORM.setScore() and SCORM.setStatus() must be called."""
        template = jinja_env.get_template("test.html.j2")

        html = template.render(
            questions=[],
            mcq_options_map={},
            matching_pairs_map={},
            shuffled_rights_map={},
            answers_json="[]",
            test_title="Test",
            module_title="Module",
            course_title="Course",
            language="ru",
            ui_strings={},
        )

        assert "SCORM.setScore(" in html, "Must call SCORM.setScore()"
        assert "SCORM.setStatus(" in html, "Must call SCORM.setStatus()"
