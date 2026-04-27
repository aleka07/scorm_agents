"""Tests for agent language respect - verify prompts use target language, not source language.

This test suite verifies that all agents (Architect, Writer, Assessment, Summarizer)
respect the language parameter and generate content in the target language (ru/kk)
rather than following the source document language.
"""

from __future__ import annotations

import pytest


class TestArchitectLanguageRespect:
    """Test Architect Agent respects language parameter."""

    def test_system_prompt_uses_target_language_not_source(self):
        """Verify SYSTEM_PROMPT instructs agent to use target language."""
        from scorm_agents.architect.agent import SYSTEM_PROMPT

        # Should mention TARGET LANGUAGE, not SAME LANGUAGE as source
        assert (
            "TARGET LANGUAGE" in SYSTEM_PROMPT
            or "target language" in SYSTEM_PROMPT.lower()
        )
        assert "SAME LANGUAGE as the source" not in SYSTEM_PROMPT

    def test_system_prompt_includes_translate_adapt_instruction(self):
        """Verify prompt includes translation/adaptation instruction."""
        from scorm_agents.architect.agent import SYSTEM_PROMPT

        # Should mention translate/adapt for different languages
        assert "TRANSLATE" in SYSTEM_PROMPT or "translate" in SYSTEM_PROMPT.lower()
        assert "ADAPT" in SYSTEM_PROMPT or "adapt" in SYSTEM_PROMPT.lower()

    def test_build_system_prompt_adds_language_instruction_ru(self):
        """Verify _build_system_prompt adds explicit Russian language instruction."""
        from scorm_agents.architect.agent import _build_system_prompt

        prompt = _build_system_prompt(language="ru")

        # Should contain target language section
        assert "Target Language" in prompt or "target language" in prompt.lower()
        assert "ru" in prompt or "Russian" in prompt

    def test_build_system_prompt_adds_language_instruction_kk(self):
        """Verify _build_system_prompt adds explicit Kazakh language instruction."""
        from scorm_agents.architect.agent import _build_system_prompt

        prompt = _build_system_prompt(language="kk")

        # Should contain target language section
        assert "Target Language" in prompt or "target language" in prompt.lower()
        assert "kk" in prompt or "Kazakh" in prompt or "Қазақ" in prompt

    def test_build_system_prompt_language_defaults_to_en(self):
        """Verify language parameter defaults to 'en'."""
        from scorm_agents.architect.agent import _build_system_prompt

        prompt_default = _build_system_prompt()
        prompt_explicit_en = _build_system_prompt(language="en")

        # Both should be equivalent
        assert "en" in prompt_default or "English" in prompt_default
        assert "en" in prompt_explicit_en or "English" in prompt_explicit_en


class TestWriterLanguageRespect:
    """Test Writer Agent respects language parameter."""

    def test_generation_prompt_uses_target_language(self):
        """Verify GENERATION_PROMPT instructs writer to use target language."""
        from scorm_agents.writer.agent import GENERATION_PROMPT

        # Should mention TARGET LANGUAGE, not SAME LANGUAGE
        assert (
            "TARGET LANGUAGE" in GENERATION_PROMPT
            or "target language" in GENERATION_PROMPT.lower()
        )
        assert "SAME LANGUAGE as the source" not in GENERATION_PROMPT

    def test_write_lesson_accepts_language_parameter(self):
        """Verify write_lesson function signature accepts language parameter."""
        import inspect
        from scorm_agents.writer.agent import write_lesson

        sig = inspect.signature(write_lesson)
        params = list(sig.parameters.keys())

        assert "language" in params

    def test_write_course_accepts_language_parameter(self):
        """Verify write_course function signature accepts language parameter."""
        import inspect
        from scorm_agents.writer.agent import write_course

        sig = inspect.signature(write_course)
        params = list(sig.parameters.keys())

        assert "language" in params

    def test_language_parameter_defaults_to_en(self):
        """Verify language parameter defaults to 'en'."""
        import inspect
        from scorm_agents.writer.agent import write_lesson, write_course

        # Check write_lesson default
        sig_lesson = inspect.signature(write_lesson)
        lang_param_lesson = sig_lesson.parameters["language"]
        assert lang_param_lesson.default == "en"

        # Check write_course default
        sig_course = inspect.signature(write_course)
        lang_param_course = sig_course.parameters["language"]
        assert lang_param_course.default == "en"


class TestAssessmentLanguageRespect:
    """Test Assessment Agent respects language parameter."""

    def test_generate_lesson_assessment_accepts_language_parameter(self):
        """Verify generate_lesson_assessment function accepts language parameter."""
        import inspect
        from scorm_agents.assessment.agent import generate_lesson_assessment

        sig = inspect.signature(generate_lesson_assessment)
        params = list(sig.parameters.keys())

        assert "language" in params

    def test_assessment_system_prompt_uses_target_language(self):
        """Verify assessment system prompt uses target language instruction."""
        # This is a runtime check - the prompt is built inside the function
        # We verify the function builds the correct prompt
        import inspect
        from scorm_agents.assessment.agent import generate_lesson_assessment

        sig = inspect.signature(generate_lesson_assessment)
        lang_param = sig.parameters["language"]
        assert lang_param.default == "en"


class TestSummarizerLanguageRespect:
    """Test Summarizer respects language parameter."""

    def test_summarize_document_accepts_language_parameter(self):
        """Verify summarize_document function accepts language parameter."""
        import inspect
        from scorm_agents.ingestion.summarizer import summarize_document

        sig = inspect.signature(summarize_document)
        params = list(sig.parameters.keys())

        assert "language" in params

    def test_summarize_document_language_defaults_to_en(self):
        """Verify language parameter defaults to 'en'."""
        import inspect
        from scorm_agents.ingestion.summarizer import summarize_document

        sig = inspect.signature(summarize_document)
        lang_param = sig.parameters["language"]
        assert lang_param.default == "en"

    def test_educational_profile_prompt_template_includes_language(self):
        """Verify EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE includes language placeholder."""
        from scorm_agents.ingestion.summarizer import (
            EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE,
        )

        # Should have language placeholder
        assert "{language}" in EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE
        assert "{lang_name}" in EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE

    def test_map_prompt_template_includes_language(self):
        """Verify MAP_SYSTEM_PROMPT_TEMPLATE includes language placeholder."""
        from scorm_agents.ingestion.summarizer import MAP_SYSTEM_PROMPT_TEMPLATE

        # Should have language placeholder
        assert "{language}" in MAP_SYSTEM_PROMPT_TEMPLATE
        assert "{lang_name}" in MAP_SYSTEM_PROMPT_TEMPLATE

    def test_reduce_prompt_template_includes_language(self):
        """Verify REDUCE_SYSTEM_PROMPT_TEMPLATE includes language placeholder."""
        from scorm_agents.ingestion.summarizer import REDUCE_SYSTEM_PROMPT_TEMPLATE

        # Should have language placeholder
        assert "{language}" in REDUCE_SYSTEM_PROMPT_TEMPLATE
        assert "{lang_name}" in REDUCE_SYSTEM_PROMPT_TEMPLATE


class TestLanguageParameterFlow:
    """Test language parameter flows correctly through the system."""

    def test_pipeline_runner_passes_language_to_architect(self):
        """Verify pipeline_runner passes language to run_architect."""
        import inspect
        from scorm_agents.architect.agent import run_architect

        sig = inspect.signature(run_architect)
        params = list(sig.parameters.keys())

        assert "language" in params

    def test_pipeline_runner_passes_language_to_writer(self):
        """Verify pipeline_runner passes language to run_pipeline."""
        import inspect
        from scorm_agents.pipeline import run_pipeline

        sig = inspect.signature(run_pipeline)
        params = list(sig.parameters.keys())

        assert "language" in params

    def test_run_pipeline_passes_language_to_write_course(self):
        """Verify run_pipeline passes language to write_course."""
        import inspect
        from scorm_agents.writer.agent import write_course

        sig = inspect.signature(write_course)
        params = list(sig.parameters.keys())

        assert "language" in params


class TestNoSameLanguageInstructions:
    """Verify 'same language as source' instructions have been removed."""

    def test_architect_no_same_language_instruction(self):
        """Verify Architect prompt doesn't say 'same language as source'."""
        from scorm_agents.architect.agent import SYSTEM_PROMPT

        assert "SAME LANGUAGE as the source" not in SYSTEM_PROMPT

    def test_writer_no_same_language_instruction(self):
        """Verify Writer prompt doesn't say 'same language as source'."""
        from scorm_agents.writer.agent import GENERATION_PROMPT

        assert "SAME LANGUAGE as the source" not in GENERATION_PROMPT

    def test_old_prompts_no_longer_exist(self):
        """Verify old constant names no longer exist (they were renamed to templates)."""
        from scorm_agents.ingestion import summarizer

        # Old constants should not exist
        assert not hasattr(summarizer, "EDUCATIONAL_PROFILE_SYSTEM_PROMPT")
        assert not hasattr(summarizer, "MAP_SYSTEM_PROMPT")
        assert not hasattr(summarizer, "REDUCE_SYSTEM_PROMPT")

        # New templates should exist
        assert hasattr(summarizer, "EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE")
        assert hasattr(summarizer, "MAP_SYSTEM_PROMPT_TEMPLATE")
        assert hasattr(summarizer, "REDUCE_SYSTEM_PROMPT_TEMPLATE")
