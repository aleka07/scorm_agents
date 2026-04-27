"""Tests for terminology localization (TERM-01 through TERM-11)."""

from __future__ import annotations

import pytest
import yaml
from pathlib import Path

from scorm_agents.translations import get_text
from scorm_agents.scorm.renderer import _prepare_ui_strings, _apply_smart_justification


class TestTerminologyGlossary:
    """TERM-07, TERM-08: Terminology glossary completeness."""

    @pytest.fixture
    def expected(self):
        """Load expected terminology from fixture."""
        fixture_path = Path(__file__).parent / "fixtures" / "expected_terminology.yaml"
        with open(fixture_path) as f:
            return yaml.safe_load(f)

    def test_ru_terminology_complete(self, expected):
        """TERM-07: Russian terminology has all required keys."""
        for key in expected["required_keys"]:
            value = get_text(key, lang="ru")
            assert value and len(value) > 0, f"Missing or empty: {key}"
            # Verify it returns Russian text (Cyrillic characters)
            assert any(ord(c) > 127 for c in value), f"Not Cyrillic: {key} = {value}"

    def test_kk_terminology_complete(self, expected):
        """TERM-08: Kazakh terminology has all required keys."""
        for key in expected["required_keys"]:
            value = get_text(key, lang="kk")
            assert value and len(value) > 0, f"Missing or empty: {key}"
            # Verify it returns Kazakh text (Cyrillic characters)
            assert any(ord(c) > 127 for c in value), f"Not Cyrillic: {key} = {value}"

    def test_terminology_values_match_expected(self, expected):
        """Verify specific terminology values match requirements."""
        for lang in ["ru", "kk"]:
            for key, expected_value in expected["expected_values"][lang].items():
                actual = get_text(key, lang=lang)
                assert actual == expected_value, (
                    f"{lang}.{key}: expected '{expected_value}', got '{actual}'"
                )

    def test_true_false_localization(self):
        """TERM-01: True/False replaced with native terms."""
        ru_tf = get_text("terminology.true_false", lang="ru")
        kk_tf = get_text("terminology.true_false", lang="kk")

        assert "верно" in ru_tf.lower() or "неверно" in ru_tf.lower()
        assert "дұрыс" in kk_tf.lower() or "қате" in kk_tf.lower()
        # Should NOT contain English
        assert "true" not in ru_tf.lower()
        assert "false" not in ru_tf.lower()

    def test_knowledge_check_localization(self):
        """TERM-02: Knowledge check replaced with native terms."""
        ru_kc = get_text("terminology.knowledge_check", lang="ru")
        kk_kc = get_text("terminology.knowledge_check", lang="kk")

        assert "проверка" in ru_kc.lower()
        assert "білім" in kk_kc.lower() or "тексеру" in kk_kc.lower()

    def test_matching_localization(self):
        """TERM-03: Matching replaced with native terms."""
        ru_m = get_text("terminology.matching", lang="ru")
        kk_m = get_text("terminology.matching", lang="kk")

        assert "сопоставление" in ru_m.lower()
        assert "сәйкестендіру" in kk_m.lower()

    def test_navigation_localization(self):
        """TERM-04: Next/Previous lesson replaced."""
        ru_next = get_text("terminology.next_lesson", lang="ru")
        ru_prev = get_text("terminology.previous_lesson", lang="ru")
        kk_next = get_text("terminology.next_lesson", lang="kk")
        kk_prev = get_text("terminology.previous_lesson", lang="kk")

        assert "следующий" in ru_next.lower()
        assert "предыдущий" in ru_prev.lower()
        assert "келесі" in kk_next.lower()
        assert "алдыңғы" in kk_prev.lower()

    def test_learner_localization(self):
        """TERM-05: Learner replaced with native terms."""
        ru_learner = get_text("terminology.learner", lang="ru")
        kk_learner = get_text("terminology.learner", lang="kk")

        assert ru_learner == "Обучающийся"
        assert kk_learner == "Оқушы"

    def test_learning_objectives_localization(self):
        """TERM-06: Learning objectives replaced."""
        ru_obj = get_text("terminology.learning_objectives", lang="ru")
        kk_obj = get_text("terminology.learning_objectives", lang="kk")

        assert "цели обучения" in ru_obj.lower()
        assert "оқу мақсаттары" in kk_obj.lower()


class TestRendererLocalization:
    """TERM-11: UI template strings are localized via renderer."""

    def test_prepare_ui_strings_returns_all_keys(self):
        """_prepare_ui_strings returns all required UI strings."""
        ui = _prepare_ui_strings("ru")

        required_keys = [
            "learning_objectives_heading",
            "knowledge_check_heading",
            "nav_previous",
            "nav_next",
            "true_false_badge",
            "matching_badge",
            "check_answers_btn",
        ]

        for key in required_keys:
            assert key in ui, f"Missing UI string: {key}"
            assert ui[key] and len(ui[key]) > 0, f"Empty UI string: {key}"

    def test_ui_strings_are_localized_russian(self):
        """Russian UI strings are in Cyrillic."""
        ui = _prepare_ui_strings("ru")

        assert "цели" in ui["learning_objectives_heading"].lower()
        assert "проверка" in ui["knowledge_check_heading"].lower()
        assert (
            "верно" in ui["true_false_badge"].lower()
            or "неверно" in ui["true_false_badge"].lower()
        )

    def test_ui_strings_are_localized_kazakh(self):
        """Kazakh UI strings are in Cyrillic."""
        ui = _prepare_ui_strings("kk")

        assert "мақсаттары" in ui["learning_objectives_heading"].lower()
        assert (
            "білім" in ui["knowledge_check_heading"].lower()
            or "тексеру" in ui["knowledge_check_heading"].lower()
        )
        assert (
            "дұрыс" in ui["true_false_badge"].lower()
            or "қате" in ui["true_false_badge"].lower()
        )


class TestSmartJustification:
    """D-18 through D-20: Smart text justification."""

    def test_long_paragraph_gets_class(self):
        """Paragraphs >= 100 chars get long-paragraph class."""
        long_text = "This is a very long paragraph with more than one hundred characters in it to test the smart justification logic properly."
        html = f"<p>{long_text}</p>"
        result = _apply_smart_justification(html)

        assert 'class="long-paragraph"' in result

    def test_short_paragraph_no_class(self):
        """Short paragraphs don't get long-paragraph class."""
        html = "<p>Short text.</p>"
        result = _apply_smart_justification(html)

        assert 'class="long-paragraph"' not in result
        assert "<p>Short text.</p>" in result

    def test_html_tags_stripped_for_counting(self):
        """HTML tags not counted in character length."""
        text_with_tags = (
            "A" * 50 + "<strong>B</strong>" + "C" * 50
        )  # 100+ chars text, plus tags
        html = f"<p>{text_with_tags}</p>"
        result = _apply_smart_justification(html)

        assert 'class="long-paragraph"' in result


class TestAgentPromptLocalization:
    """TERM-09, TERM-10: Agent prompts use glossary terms."""

    def test_assessment_agent_accepts_language_param(self):
        """Assessment agent function signature includes language."""
        from scorm_agents.assessment.agent import generate_lesson_assessment
        import inspect

        sig = inspect.signature(generate_lesson_assessment)
        assert "language" in sig.parameters
        assert sig.parameters["language"].default == "en"

    def test_architect_agent_accepts_language_param(self):
        """Architect agent function signature includes language."""
        from scorm_agents.architect.agent import run_architect
        import inspect

        sig = inspect.signature(run_architect)
        assert "language" in sig.parameters
        assert sig.parameters["language"].default == "en"


class TestBotLanguageIntegration:
    """Bot-to-pipeline language flow."""

    def test_syllabus_config_has_language_field(self):
        """SyllabusConfig model includes language field."""
        from scorm_agents.bot.models import SyllabusConfig

        # Check that language is a model field with default "en"
        assert "language" in SyllabusConfig.model_fields
        assert SyllabusConfig.model_fields["language"].default == "en"

    @pytest.mark.asyncio
    async def test_get_syllabus_config_returns_language(self, db):
        """get_syllabus_config returns object with language attribute."""
        from scorm_agents.bot.db import get_syllabus_config, upsert_course_language_config

        # Setup: create a config with language
        await upsert_course_language_config(db, 12345, "kk")

        # Test: get_syllabus_config should return config with language
        config = await get_syllabus_config(db, 12345)
        assert config is not None
        assert hasattr(config, "language")
        assert config.language == "kk"
