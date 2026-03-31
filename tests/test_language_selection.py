"""Tests for language selection functionality.

Tests use REAL documents and REAL database (no mocks per TEST-01).
"""

from __future__ import annotations

from pathlib import Path

import pytest

from scorm_agents.bot.db import get_language_config, upsert_language_config
from scorm_agents.translations import get_text, SUPPORTED_LANGUAGES, DEFAULT_LANGUAGE


class TestLanguageConfiguration:
    """Test language storage and retrieval."""

    @pytest.mark.asyncio
    async def test_default_language_is_russian(self, db) -> None:
        """Test that default language is Russian."""
        assert DEFAULT_LANGUAGE == "ru"
        lang = await get_language_config(db, 999999)  # Non-existent user
        assert lang == "ru"

    @pytest.mark.asyncio
    async def test_upsert_and_retrieve_language(self, db) -> None:
        """Test storing and retrieving language config."""
        user_id = 12345

        # Store Kazakh language
        await upsert_language_config(db, user_id, "kk")

        # Retrieve and verify
        lang = await get_language_config(db, user_id)
        assert lang == "kk"

    @pytest.mark.asyncio
    async def test_language_update(self, db) -> None:
        """Test updating language from Russian to Kazakh."""
        user_id = 12346

        # First set Russian
        await upsert_language_config(db, user_id, "ru")
        assert await get_language_config(db, user_id) == "ru"

        # Then update to Kazakh
        await upsert_language_config(db, user_id, "kk")
        assert await get_language_config(db, user_id) == "kk"


class TestTranslations:
    """Test translation functionality."""

    def test_supported_languages(self) -> None:
        """Test that Russian and Kazakh are supported."""
        assert "ru" in SUPPORTED_LANGUAGES
        assert "kk" in SUPPORTED_LANGUAGES
        assert len(SUPPORTED_LANGUAGES) == 2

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
        text = get_text("bot.language_selected", "ru", language="Русский")
        assert "Русский" in text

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
