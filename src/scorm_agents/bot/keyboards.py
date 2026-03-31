"""Centralized keyboard definitions for the Telegram bot."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Build the main menu inline keyboard (2-column grid)."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📚 Создать курс", callback_data="create_course"
                ),
                InlineKeyboardButton(text="📊 Мои курсы", callback_data="my_courses"),
            ],
            [
                InlineKeyboardButton(text="❓ Помощь", callback_data="help"),
                InlineKeyboardButton(text="❌ Закрыть", callback_data="close_menu"),
            ],
        ]
    )


def language_selection_keyboard() -> InlineKeyboardMarkup:
    """Build language selection keyboard with Russian and Kazakh options.

    Returns:
        InlineKeyboardMarkup with two buttons: 🇷🇺 Russian and 🇰🇿 Kazakh
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="🇷🇺 Русский", callback_data="lang_ru")
    builder.button(text="🇰🇿 Қазақша", callback_data="lang_kk")
    builder.adjust(2)  # Two buttons side by side
    return builder.as_markup()
