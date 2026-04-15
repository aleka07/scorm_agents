"""Language selection handlers for Telegram bot.

Handles the language selection flow: presenting options and storing selection.
"""

from __future__ import annotations

import logging
from typing import Any

from aiogram import F, Router, types
from aiogram.fsm.context import FSMContext

from scorm_agents.bot.db import get_language_config, upsert_language_config
from scorm_agents.bot.keyboards import language_selection_keyboard
from scorm_agents.bot.states import LanguageStates, SyllabusConfigStates
from scorm_agents.translations import get_text

logger = logging.getLogger(__name__)

language_router = Router(name="language")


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

    # Use Russian as default until user makes selection
    text = get_text("bot.language_prompt", "ru")
    kb = language_selection_keyboard()

    if callback.message:
        await callback.message.edit_text(text, reply_markup=kb)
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

    lang = callback.data.replace("lang_", "")  # "ru" or "kk"

    if lang not in ("ru", "kk"):
        logger.warning(f"Invalid language code: {lang}")
        return

    # Store in database
    db = _get_db_from_bot(callback.bot)
    if db:
        await upsert_language_config(db, callback.from_user.id, lang)
        logger.info(f"User {callback.from_user.id} selected language: {lang}")
    else:
        logger.warning("Database not available for language storage")

    # Transition to syllabus config
    await state.set_state(SyllabusConfigStates.asking_hours)

    # Show confirmation in selected language
    lang_name = "Русский" if lang == "ru" else "Қазақша"
    text = get_text("bot.language_selected", lang, language=lang_name)

    # Continue to hours selection — merge confirmation + hours into single message
    if callback.message:
        from scorm_agents.bot.handlers.upload import _hours_keyboard

        lang_name = "Русский" if lang == "ru" else "Қазақша"
        hours_text = get_text("bot.course_hours_prompt", lang)
        combined = f"✅ {get_text('bot.language_selected', lang, language=lang_name)}\n\n{hours_text}"
        await callback.message.edit_text(
            combined,
            reply_markup=_hours_keyboard(),
        )

    await _safe_callback_answer(callback)


async def _safe_callback_answer(callback: types.CallbackQuery) -> None:
    """Safely answer callback to remove loading state."""
    try:
        await callback.answer()
    except Exception:
        pass  # Callback may already be answered
