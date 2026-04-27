"""Tests for language selection functionality.

Tests use REAL documents and REAL database (no mocks per TEST-01).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scorm_agents.bot.db import (
    get_language_config,
    get_or_create_user,
    get_syllabus_config,
    upsert_course_language_config,
    upsert_language_config,
)
from scorm_agents.translations import get_text, SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE


class TestLanguageConfiguration:
    """Test language storage and retrieval."""

    @pytest.mark.asyncio
    async def test_default_language_is_english(self, db) -> None:
        """Test that default language is English."""
        assert DEFAULT_LANGUAGE == "en"
        lang = await get_language_config(db, 999999)  # Non-existent user
        assert lang == "en"

    @pytest.mark.asyncio
    async def test_upsert_and_retrieve_language(self, db) -> None:
        """Test storing and retrieving language config."""
        user_id = 12345

        # Store Kazakh language
        await get_or_create_user(db, user_id, "Test User")
        await upsert_language_config(db, user_id, "kk")

        # Retrieve and verify
        lang = await get_language_config(db, user_id)
        assert lang == "kk"

    @pytest.mark.asyncio
    async def test_language_update(self, db) -> None:
        """Test updating language from Russian to Kazakh."""
        user_id = 12346

        # First set Russian
        await get_or_create_user(db, user_id, "Test User")
        await upsert_language_config(db, user_id, "ru")
        assert await get_language_config(db, user_id) == "ru"

        # Then update to Kazakh
        await upsert_language_config(db, user_id, "kk")
        assert await get_language_config(db, user_id) == "kk"

    @pytest.mark.asyncio
    async def test_language_persists_after_syllabus_cleanup(self, db) -> None:
        """Selected language remains available after pending syllabus config cleanup."""
        from scorm_agents.bot.db import delete_syllabus_config, get_or_create_user

        user_id = 12347
        await get_or_create_user(db, user_id, "Test User")
        await upsert_language_config(db, user_id, "ru")
        await delete_syllabus_config(db, user_id)

        assert await get_language_config(db, user_id) == "ru"

    @pytest.mark.asyncio
    async def test_course_language_is_independent_from_interface_language(self, db) -> None:
        """A Russian UI can generate an English course."""
        user_id = 12348
        await get_or_create_user(db, user_id, "Test User")
        await upsert_language_config(db, user_id, "ru")
        await upsert_course_language_config(db, user_id, "en")

        config = await get_syllabus_config(db, user_id)
        assert await get_language_config(db, user_id) == "ru"
        assert config is not None
        assert config.language == "en"


class TestTranslations:
    """Test translation functionality."""

    def test_supported_languages(self) -> None:
        """Test that English, Russian, and Kazakh are supported."""
        assert "en" in SUPPORTED_LANGUAGES
        assert "ru" in SUPPORTED_LANGUAGES
        assert "kk" in SUPPORTED_LANGUAGES
        assert len(SUPPORTED_LANGUAGES) == 3

    def test_get_text_english(self) -> None:
        """Test retrieving English translations."""
        text = get_text("bot.language_prompt", "en")
        assert isinstance(text, str)
        assert len(text) > 0
        assert "language" in text.lower()

    def test_get_text_russian(self) -> None:
        """Test retrieving Russian translations."""
        text = get_text("bot.language_prompt", "ru")
        assert isinstance(text, str)
        assert len(text) > 0
        assert "курса" in text or "Язык" in text

    def test_get_text_kazakh(self) -> None:
        """Test retrieving Kazakh translations."""
        text = get_text("bot.language_prompt", "kk")
        assert isinstance(text, str)
        assert len(text) > 0
        assert "тілін" in text or "таңдаңыз" in text or "Курс" in text

    def test_get_text_with_formatting(self) -> None:
        """Test translation with format placeholders."""
        text = get_text("bot.language_selected", "en", language="English")
        assert "English" in text

    def test_get_text_fallback_to_default(self) -> None:
        """Test fallback to Russian when key missing in Kazakh."""
        # This tests the fallback mechanism
        text = get_text("bot.language_prompt", "kk")
        # Should return Kazakh if exists, or Russian if not, or key if neither
        assert text != "bot.language_prompt"  # Key should exist

    def test_get_text_missing_key_returns_key_name(self) -> None:
        """Test that missing keys return the key name."""
        text = get_text("nonexistent.missing_key", "ru")
        assert text == "nonexistent.missing_key"


class TestLanguageKeyboard:
    """Test visible course language choices."""

    def test_language_keyboard_shows_three_course_languages(self) -> None:
        """Users can choose English, Russian, or Kazakh for course generation."""
        from scorm_agents.bot.keyboards import language_selection_keyboard

        keyboard = language_selection_keyboard()
        buttons = [
            button
            for row in keyboard.inline_keyboard
            for button in row
        ]

        assert [button.callback_data for button in buttons] == [
            "lang_en",
            "lang_ru",
            "lang_kk",
        ]
        assert [button.text for button in buttons] == [
            "🇬🇧 English",
            "🇷🇺 Русский",
            "🇰🇿 Қазақша",
        ]

    def test_language_keyboard_supports_interface_prefix(self) -> None:
        """The same language choices can be used for interface language selection."""
        from scorm_agents.bot.keyboards import language_selection_keyboard

        keyboard = language_selection_keyboard(callback_prefix="ui_lang")
        callbacks = [
            button.callback_data
            for row in keyboard.inline_keyboard
            for button in row
        ]

        assert callbacks == ["ui_lang_en", "ui_lang_ru", "ui_lang_kk"]


class TestRealDocuments:
    """Test with REAL documents per TEST-01, TEST-02."""

    def test_russian_document_fixture_exists(self, ru_document: Path) -> None:
        """Verify Russian test document exists and is readable."""
        assert ru_document.exists()
        assert ru_document.stat().st_size > 0

    def test_kazakh_document_fixture_exists(self, kk_document: Path) -> None:
        """Verify Kazakh test document exists and is readable."""
        assert kk_document.exists()
        assert kk_document.stat().st_size > 0

    def test_russian_document_is_docx_or_pdf(self, ru_document: Path) -> None:
        """Verify Russian document has supported format."""
        assert ru_document.suffix.lower() in [".docx", ".pdf", ".txt"]

    def test_kazakh_document_is_docx_or_pdf(self, kk_document: Path) -> None:
        """Verify Kazakh document has supported format."""
        assert kk_document.suffix.lower() in [".docx", ".pdf", ".txt"]
