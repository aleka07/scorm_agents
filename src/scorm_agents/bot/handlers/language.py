"""Language selection handlers for Telegram bot.

Handles the language selection flow: presenting options and storing selection.
"""

from __future__ import annotations

import logging
from typing import Any

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext

from scorm_agents.bot.db import (
    get_language_config,
    upsert_course_language_config,
    upsert_language_config,
)
from scorm_agents.bot.keyboards import language_selection_keyboard
from scorm_agents.bot.states import LanguageStates, SyllabusConfigStates
from scorm_agents.translations import SUPPORTED_LANGUAGES, get_text

logger = logging.getLogger(__name__)

language_router = Router(name="language")

LANGUAGE_DISPLAY_NAMES = {
    "en": "English",
    "ru": "Русский",
    "kk": "Қазақша",
}

INTERFACE_LANGUAGE_PROMPTS = {
    "en": "Choose interface language:",
    "ru": "Выберите язык интерфейса:",
    "kk": "Интерфейс тілін таңдаңыз:",
}

INTERFACE_LANGUAGE_SELECTED = {
    "en": "✅ Interface language: {language}",
    "ru": "✅ Язык интерфейса: {language}",
    "kk": "✅ Интерфейс тілі: {language}",
}


def _get_db_from_bot(bot: types.Bot) -> Any:
    """Get database connection from bot's dispatcher storage."""
    return bot.__dict__.get("_dp_db")


@language_router.callback_query(
    F.data == "language_select",
)
async def cb_show_language_selection(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Show language selection keyboard.

    Called after upload is complete, before syllabus configuration.
    """
    await state.set_state(LanguageStates.selecting)

    text = get_text("bot.language_prompt", "en")
    kb = language_selection_keyboard()

    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)
    await _safe_callback_answer(callback)


@language_router.callback_query(F.data == "interface_language_select")
async def cb_show_interface_language_selection(
    callback: types.CallbackQuery,
) -> None:
    """Show interface language selection keyboard."""
    db = _get_db_from_bot(callback.bot)
    ui_lang = await get_language_config(db, callback.from_user.id) if db else "en"
    text = INTERFACE_LANGUAGE_PROMPTS.get(ui_lang, INTERFACE_LANGUAGE_PROMPTS["en"])
    kb = language_selection_keyboard(callback_prefix="ui_lang")

    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)
    await _safe_callback_answer(callback)


@language_router.callback_query(F.data.startswith("ui_lang_"))
async def cb_interface_language_selected(
    callback: types.CallbackQuery,
) -> None:
    """Handle interface language selection without changing pending course language."""
    if not callback.data:
        return

    ui_lang = callback.data.replace("ui_lang_", "")
    if ui_lang not in SUPPORTED_LANGUAGES:
        logger.warning("Invalid interface language code: %s", ui_lang)
        return

    db = _get_db_from_bot(callback.bot)
    if db:
        await upsert_language_config(db, callback.from_user.id, ui_lang)
    lang_name = LANGUAGE_DISPLAY_NAMES.get(ui_lang, "English")
    text = INTERFACE_LANGUAGE_SELECTED.get(ui_lang, INTERFACE_LANGUAGE_SELECTED["en"]).format(
        language=lang_name
    )
    if callback.message:
        await callback.message.edit_text(text)
    await _safe_callback_answer(callback)


@language_router.callback_query(
    LanguageStates.selecting,
    F.data.startswith("lang_"),
)
async def cb_language_selected(
    callback: types.CallbackQuery,
    state: FSMContext,
) -> None:
    """Handle language selection and store in database.

    Transitions to syllabus configuration after storing selection.
    """
    if not callback.data:
        logger.warning("Callback data is None in language selection")
        return

    course_lang = callback.data.replace("lang_", "")

    if course_lang not in SUPPORTED_LANGUAGES:
        logger.warning(f"Invalid language code: {course_lang}")
        return

    # Store pending course language in database without changing interface language.
    db = _get_db_from_bot(callback.bot)
    if db:
        await upsert_course_language_config(db, callback.from_user.id, course_lang)
        ui_lang = await get_language_config(db, callback.from_user.id)
        logger.info(
            "User %s selected course language: %s",
            callback.from_user.id,
            course_lang,
        )
    else:
        logger.warning("Database not available for language storage")
        ui_lang = "en"

    # Transition to syllabus config
    await state.set_state(SyllabusConfigStates.asking_hours)

    lang_name = LANGUAGE_DISPLAY_NAMES.get(course_lang, "English")
    text = get_text("bot.language_selected", ui_lang, language=lang_name)

    # Continue to hours selection — merge confirmation + hours into single message
    if callback.message:
        from scorm_agents.bot.handlers.upload import _hours_keyboard

        hours_text = get_text("bot.course_hours_prompt", ui_lang)
        combined = f"✅ {text}\n\n{hours_text}"
        await callback.message.edit_text(
            combined,
            reply_markup=_hours_keyboard(ui_lang),
        )

    await _safe_callback_answer(callback)


async def _safe_callback_answer(callback: types.CallbackQuery) -> None:
    """Safely answer callback to remove loading state."""
    try:
        await callback.answer()
    except Exception:
        pass  # Callback may already be answered
