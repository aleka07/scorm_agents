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


# ── Structure Review & Modification Keyboards ────────────────────────


def structure_review_keyboard(lang: str, iteration: int = 0) -> InlineKeyboardMarkup:
    """Build keyboard for structure review with approve/modify/cancel buttons.

    Args:
        lang: Language code ('ru' or 'kk') for button labels.
        iteration: Current modification round (0-3), displayed if > 0.

    Returns:
        InlineKeyboardMarkup with approve, modify, and cancel buttons.
    """
    # Bilingual labels
    labels = {
        "ru": {
            "approve": "✅ Утвердить",
            "modify": "📝 Изменить",
            "cancel": "❌ Отменить",
            "iteration": "(раунд {current}/{max})",
        },
        "kk": {
            "approve": "✅ Бекіту",
            "modify": "📝 Өзгерту",
            "cancel": "❌ Бас тарту",
            "iteration": "({current}/{max} кезең)",
        },
    }

    lang_labels = labels.get(lang, labels["ru"])

    # Build button text with iteration counter if applicable
    approve_text = lang_labels["approve"]
    if iteration > 0:
        approve_text += (
            f" {lang_labels['iteration'].format(current=iteration + 1, max=3)}"
        )

    builder = InlineKeyboardBuilder()
    builder.button(text=approve_text, callback_data="struct_approve")
    builder.button(text=lang_labels["modify"], callback_data="struct_modify")
    builder.button(text=lang_labels["cancel"], callback_data="struct_cancel")
    builder.adjust(1)  # One button per row for clarity
    return builder.as_markup()


def structure_modification_keyboard(lang: str) -> InlineKeyboardMarkup:
    """Build keyboard for structure modification with action buttons.

    Provides quick action buttons for common modifications and free text option.

    Args:
        lang: Language code ('ru' or 'kk') for button labels.

    Returns:
        InlineKeyboardMarkup with add/remove/rename/add_lesson buttons,
        free text option, and back button.
    """
    # Bilingual labels
    labels = {
        "ru": {
            "add_module": "➕ Добавить модуль",
            "remove_module": "➖ Удалить модуль",
            "rename": "✏️ Переименовать",
            "add_lesson": "📄 Добавить урок",
            "describe_change": "💬 Описать изменение...",
            "back": "◀️ Назад",
        },
        "kk": {
            "add_module": "➕ Модуль қосу",
            "remove_module": "➖ Модульді жою",
            "rename": "✏️ Атын өзгерту",
            "add_lesson": "📄 Сабақ қосу",
            "describe_change": "💬 Өзгертіп сипаттау...",
            "back": "◀️ Артқа",
        },
    }

    lang_labels = labels.get(lang, labels["ru"])

    builder = InlineKeyboardBuilder()
    builder.button(
        text=lang_labels["add_module"], callback_data="struct_action_add_module"
    )
    builder.button(
        text=lang_labels["remove_module"], callback_data="struct_action_remove_module"
    )
    builder.button(text=lang_labels["rename"], callback_data="struct_action_rename")
    builder.button(
        text=lang_labels["add_lesson"], callback_data="struct_action_add_lesson"
    )
    builder.button(
        text=lang_labels["describe_change"], callback_data="struct_action_free_text"
    )
    builder.button(text=lang_labels["back"], callback_data="struct_back")
    builder.adjust(2, 2, 1, 1)  # 2 rows of 2, then 1, then 1
    return builder.as_markup()
