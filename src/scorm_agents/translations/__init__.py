"""Translation module for bot and SCORM UI language support.

Provides dot-notation key access to YAML translation files with caching.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml

SUPPORTED_LANGUAGES: list[str] = ["en", "ru", "kk"]
DEFAULT_LANGUAGE: str = "en"
LANGUAGE_NAMES: dict[str, str] = {
    "en": "English",
    "ru": "Russian",
    "kk": "Kazakh",
}


def get_language_name(lang: str) -> str:
    """Return the English display name for a language code."""
    return LANGUAGE_NAMES.get(lang, "English")


@lru_cache(maxsize=1)
def _load_translations() -> dict[str, dict[str, Any]]:
    """Load all translation files at startup.

    Returns:
        Dictionary mapping language codes to translation dictionaries.
    """
    translations_dir = Path(__file__).parent
    result: dict[str, dict[str, Any]] = {}

    for lang in SUPPORTED_LANGUAGES:
        file_path = translations_dir / f"{lang}.yaml"
        if file_path.exists():
            with open(file_path, "r", encoding="utf-8") as f:
                result[lang] = yaml.safe_load(f) or {}

    return result


def _get_nested_key(data: dict[str, Any], key: str) -> str | None:
    """Navigate nested dict by dot-notation key.

    Args:
        data: Nested dictionary
        key: Dot-notation path (e.g., "bot.upload_prompt")

    Returns:
        String value or None if key not found
    """
    parts = key.split(".")
    current: Any = data

    for part in parts:
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None

    return current if isinstance(current, str) else None


def get_text(key: str, lang: str = DEFAULT_LANGUAGE, **kwargs: Any) -> str:
    """Get translated text by dot-notation key.

    Args:
        key: Dot-notation path (e.g., "bot.upload_prompt")
        lang: Language code (ru/kk)
        **kwargs: Format string placeholders

    Returns:
        Translated string with fallbacks:
        1. Requested language
        2. Default language (Russian)
        3. Key name itself
    """
    translations = _load_translations()

    # Try requested language
    result = _get_nested_key(translations.get(lang, {}), key)

    # Fallback to default language
    if result is None and lang != DEFAULT_LANGUAGE:
        result = _get_nested_key(translations.get(DEFAULT_LANGUAGE, {}), key)

    # Final fallback: key name
    if result is None:
        return key

    # Apply format placeholders
    if kwargs:
        try:
            return result.format(**kwargs)
        except (KeyError, ValueError):
            pass

    return result
