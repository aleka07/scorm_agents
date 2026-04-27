"""Global command handlers — break out of ANY FSM state.

Registered FIRST in the dispatcher so /start, /menu, /help work even
during UploadStates.collecting or RegistrationStates.waiting_for_contact.
"""

from __future__ import annotations

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import any_state

from scorm_agents.bot.db import get_language_config, get_or_create_user
from scorm_agents.bot.handlers.commands import get_help_text
from scorm_agents.bot.keyboards import language_selection_keyboard, main_menu_keyboard

global_commands_router = Router(name="global_commands")


async def _message_lang(message: types.Message) -> str:
    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    if not db or not message.from_user:
        return "en"
    return await get_language_config(db, message.from_user.id)


@global_commands_router.message(Command("start"), any_state)
async def cmd_start_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /start from any state — clear FSM, show welcome/menu."""
    await state.clear()
    lang = await _message_lang(message)

    db = message.bot.__dict__.get("_dp_db")  # type: ignore[union-attr]
    if db:
        user = await get_or_create_user(
            db, message.from_user.id, message.from_user.full_name  # type: ignore[union-attr]
        )
        if not user.phone:
            # Not registered — delegate to the registration router next time
            from scorm_agents.bot.handlers.registration import cmd_start

            await cmd_start(message, state, db)
            return

    welcome = {
        "en": f"👋 Welcome, <b>{message.from_user.full_name}</b>!\n\nChoose an action:",  # type: ignore[union-attr]
        "ru": f"👋 Добро пожаловать, <b>{message.from_user.full_name}</b>!\n\nВыберите действие:",  # type: ignore[union-attr]
        "kk": f"👋 Қош келдіңіз, <b>{message.from_user.full_name}</b>!\n\nӘрекетті таңдаңыз:",  # type: ignore[union-attr]
    }
    await message.answer(
        welcome.get(lang, welcome["en"]),
        reply_markup=main_menu_keyboard(lang),
    )


@global_commands_router.message(Command("menu"), any_state)
async def cmd_menu_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /menu from any state — clear FSM, show main menu."""
    await state.clear()
    lang = await _message_lang(message)
    menu_titles = {
        "en": "📋 <b>Main menu</b>",
        "ru": "📋 <b>Главное меню</b>",
        "kk": "📋 <b>Негізгі мәзір</b>",
    }
    await message.answer(
        menu_titles.get(lang, menu_titles["en"]), reply_markup=main_menu_keyboard(lang)
    )


@global_commands_router.message(Command("help"), any_state)
async def cmd_help_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /help from any state — clear FSM, show help text."""
    await state.clear()
    lang = await _message_lang(message)
    await message.answer(get_help_text(lang))


@global_commands_router.message(Command("language"), any_state)
async def cmd_language_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /language from any state — change interface language."""
    await state.clear()
    lang = await _message_lang(message)
    prompts = {
        "en": "Choose interface language:",
        "ru": "Выберите язык интерфейса:",
        "kk": "Интерфейс тілін таңдаңыз:",
    }
    await message.answer(
        prompts.get(lang, prompts["en"]),
        reply_markup=language_selection_keyboard(callback_prefix="ui_lang"),
    )
