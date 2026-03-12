"""Global command handlers — break out of ANY FSM state.

Registered FIRST in the dispatcher so /start, /menu, /help work even
during UploadStates.collecting or RegistrationStates.waiting_for_contact.
"""

from __future__ import annotations

from aiogram import Router, types
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import any_state

from scorm_agents.bot.db import get_or_create_user
from scorm_agents.bot.handlers.commands import _HELP_TEXT
from scorm_agents.bot.keyboards import main_menu_keyboard

global_commands_router = Router(name="global_commands")


@global_commands_router.message(Command("start"), any_state)
async def cmd_start_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /start from any state — clear FSM, show welcome/menu."""
    await state.clear()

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

    await message.answer(
        f"👋 Добро пожаловать, <b>{message.from_user.full_name}</b>!\n\n"  # type: ignore[union-attr]
        "Выберите действие:",
        reply_markup=main_menu_keyboard(),
    )


@global_commands_router.message(Command("menu"), any_state)
async def cmd_menu_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /menu from any state — clear FSM, show main menu."""
    await state.clear()
    await message.answer(
        "📋 <b>Главное меню</b>", reply_markup=main_menu_keyboard()
    )


@global_commands_router.message(Command("help"), any_state)
async def cmd_help_global(
    message: types.Message, state: FSMContext
) -> None:
    """Handle /help from any state — clear FSM, show help text."""
    await state.clear()
    await message.answer(_HELP_TEXT)
