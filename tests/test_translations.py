"""Tests for translation files.

Verifies that Russian and Kazakh translation files have matching keys.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from scorm_agents.translations import SUPPORTED_LANGUAGES, get_text


class TestTranslationFiles:
    """Test translation file structure and content."""

    def test_translation_files_exist(self) -> None:
        """Verify translation YAML files exist."""
        translations_dir = Path("src/scorm_agents/translations")

        for lang in SUPPORTED_LANGUAGES:
            file_path = translations_dir / f"{lang}.yaml"
            assert file_path.exists(), f"Translation file missing: {file_path}"

    def test_yaml_files_are_valid(self) -> None:
        """Verify all YAML files can be parsed."""
        translations_dir = Path("src/scorm_agents/translations")

        for lang in SUPPORTED_LANGUAGES:
            file_path = translations_dir / f"{lang}.yaml"
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)
            assert isinstance(data, dict)
            assert len(data) > 0

    def test_russian_and_kazakh_have_same_structure(self) -> None:
        """Verify Russian and Kazakh files have matching keys."""
        translations_dir = Path("src/scorm_agents/translations")

        ru_path = translations_dir / "ru.yaml"
        kk_path = translations_dir / "kk.yaml"

        with open(ru_path, "r", encoding="utf-8") as f:
            ru_data = yaml.safe_load(f)

        with open(kk_path, "r", encoding="utf-8") as f:
            kk_data = yaml.safe_load(f)

        # Check top-level domains match
        assert set(ru_data.keys()) == set(kk_data.keys()), (
            f"Domain mismatch: {set(ru_data.keys())} vs {set(kk_data.keys())}"
        )

        # Check keys within each domain match
        for domain in ru_data.keys():
            ru_keys = set(ru_data[domain].keys())
            kk_keys = set(kk_data[domain].keys())
            assert ru_keys == kk_keys, (
                f"Key mismatch in {domain}: {ru_keys.symmetric_difference(kk_keys)}"
            )

    def test_no_empty_translations(self) -> None:
        """Verify no translations are empty strings."""
        translations_dir = Path("src/scorm_agents/translations")

        for lang in SUPPORTED_LANGUAGES:
            file_path = translations_dir / f"{lang}.yaml"
            with open(file_path, "r", encoding="utf-8") as f:
                data = yaml.safe_load(f)

            for domain, translations in data.items():
                for key, value in translations.items():
                    assert value and len(str(value).strip()) > 0, (
                        f"Empty translation: {lang}.{domain}.{key}"
                    )

    def test_required_keys_exist(self) -> None:
        """Verify essential keys exist in both languages."""
        required_keys = [
            "bot.language_prompt",
            "bot.language_selected",
            "bot.upload_prompt",
            "ui.next_lesson",
            "ui.previous_lesson",
            "assessment.true",
            "assessment.false",
            "errors.generic",
        ]

        for lang in SUPPORTED_LANGUAGES:
            for key in required_keys:
                text = get_text(key, lang)
                assert text != key, f"Missing translation for {lang}.{key}"


class TestTranslationLoader:
    """Test translation loader functionality."""

    def test_get_text_returns_string(self) -> None:
        """Verify get_text always returns a string."""
        result = get_text("bot.language_prompt", "ru")
        assert isinstance(result, str)

    def test_get_text_unknown_language_falls_back(self) -> None:
        """Verify unknown language falls back to default."""
        result = get_text("bot.language_prompt", "unknown_lang")
        # Should return Russian (default) text
        assert result != "bot.language_prompt"  # Key exists

    def test_get_text_unknown_key_returns_key(self) -> None:
        """Verify unknown key returns the key name."""
        result = get_text("totally.fake.key", "ru")
        assert result == "totally.fake.key"

    def test_format_placeholders_work(self) -> None:
        """Verify format placeholders are replaced."""
        result = get_text("bot.language_selected", "ru", language="Test")
        assert "Test" in result
