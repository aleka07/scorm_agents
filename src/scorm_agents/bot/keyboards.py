"""Centralized keyboard definitions for the Telegram bot."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Build the main menu inline keyboard (2-column grid)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="📚 Создать курс", callback_data="create_course"),
                InlineKeyboardButton(text="📊 Мои курсы", callback_data="my_courses"),
            ],
            [
                InlineKeyboardButton(text="❓ Помощь", callback_data="help"),
                InlineKeyboardButton(text="❌ Закрыть", callback_data="close_menu"),
            ],
        ]
    )
