"""Centralized keyboard definitions for the Telegram bot."""

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder


_MAIN_MENU_LABELS = {
    "en": {
        "create": "📚 Create course",
        "courses": "📊 My courses",
        "help": "❓ Help",
        "close": "❌ Close",
    },
    "ru": {
        "create": "📚 Создать курс",
        "courses": "📊 Мои курсы",
        "help": "❓ Помощь",
        "close": "❌ Закрыть",
    },
    "kk": {
        "create": "📚 Курс жасау",
        "courses": "📊 Менің курстарым",
        "help": "❓ Көмек",
        "close": "❌ Жабу",
    },
}


def main_menu_keyboard(lang: str = "en") -> InlineKeyboardMarkup:
    """Build the main menu inline keyboard (2-column grid)."""
    labels = _MAIN_MENU_LABELS.get(lang, _MAIN_MENU_LABELS["en"])
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=labels["create"], callback_data="create_course"
                ),
                InlineKeyboardButton(text=labels["courses"], callback_data="my_courses"),
            ],
            [
                InlineKeyboardButton(text=labels["help"], callback_data="help"),
                InlineKeyboardButton(text=labels["close"], callback_data="close_menu"),
            ],
        ]
    )


def language_selection_keyboard(callback_prefix: str = "lang") -> InlineKeyboardMarkup:
    """Build language selection keyboard.

    Returns:
        InlineKeyboardMarkup with English, Russian, and Kazakh options.
    """
    builder = InlineKeyboardBuilder()
    builder.button(text="🇬🇧 English", callback_data=f"{callback_prefix}_en")
    builder.button(text="🇷🇺 Русский", callback_data=f"{callback_prefix}_ru")
    builder.button(text="🇰🇿 Қазақша", callback_data=f"{callback_prefix}_kk")
    builder.adjust(1, 2)
    return builder.as_markup()


# ── Structure Review & Modification Keyboards ────────────────────────


def structure_review_keyboard(lang: str, iteration: int = 0) -> InlineKeyboardMarkup:
    """Build keyboard for structure review with approve/modify/cancel buttons.

    Args:
        lang: Language code ('ru' or 'kk') for button labels.
        iteration: Current modification round (0-3), displayed if > 0.

    Returns:
        InlineKeyboardMarkup with approve, modify, cancel, and view details buttons.
    """
    # Bilingual labels
    labels = {
        "en": {
            "approve": "✅ Approve",
            "modify": "📝 Modify",
            "cancel": "❌ Cancel",
            "view_details": "👁️ View details",
            "iteration": "(round {current}/{max})",
        },
        "ru": {
            "approve": "✅ Утвердить",
            "modify": "📝 Изменить",
            "cancel": "❌ Отменить",
            "view_details": "👁️ Смотреть детали",
            "iteration": "(раунд {current}/{max})",
        },
        "kk": {
            "approve": "✅ Бекіту",
            "modify": "📝 Өзгерту",
            "cancel": "❌ Бас тарту",
            "view_details": "👁️ Толық көрсету",
            "iteration": "({current}/{max} кезең)",
        },
    }

    lang_labels = labels.get(lang, labels["en"])

    # Build button text with iteration counter if applicable
    approve_text = lang_labels["approve"]
    if iteration > 0:
        approve_text += (
            f" {lang_labels['iteration'].format(current=iteration + 1, max=3)}"
        )

    builder = InlineKeyboardBuilder()
    builder.button(text=approve_text, callback_data="struct_approve")
    builder.button(
        text=lang_labels["view_details"], callback_data="struct_view_modules"
    )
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
        "en": {
            "add_module": "➕ Add module",
            "remove_module": "➖ Remove module",
            "rename": "✏️ Rename",
            "add_lesson": "📄 Add lesson",
            "describe_change": "💬 Describe change...",
            "back": "◀️ Back",
        },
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

    lang_labels = labels.get(lang, labels["en"])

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
    builder.button(text=lang_labels["back"], callback_data="struct_action_back")
    builder.adjust(2, 2, 1, 1)  # 2 rows of 2, then 1, then 1
    return builder.as_markup()


def structure_modules_overview_keyboard(
    lang: str, modules: list, job_id: int
) -> InlineKeyboardMarkup:
    """Build keyboard showing all modules as clickable buttons.

    Args:
        lang: Language code ('ru' or 'kk') for button labels.
        modules: List of Module objects with title attribute.
        job_id: Job ID for callback data reference.

    Returns:
        InlineKeyboardMarkup with module buttons and back button.
    """
    labels = {
        "en": {"back": "◀️ Back to structure", "modules_title": "📚 Modules:"},
        "ru": {"back": "◀️ Назад к структуре", "modules_title": "📚 Модули:"},
        "kk": {"back": "◀️ Құрылымға оралу", "modules_title": "📚 Модульдер:"},
    }

    lang_labels = labels.get(lang, labels["en"])
    builder = InlineKeyboardBuilder()

    # Add button for each module (truncated if title too long)
    for idx, module in enumerate(modules, 1):
        title = module.title[:40] + "..." if len(module.title) > 40 else module.title
        button_text = f"{idx}. {title}"
        builder.button(text=button_text, callback_data=f"struct_module_{job_id}_{idx}")

    builder.button(text=lang_labels["back"], callback_data="struct_back_to_summary")
    builder.adjust(1)  # One button per row
    return builder.as_markup()


def module_detail_keyboard(
    lang: str, job_id: int, module_idx: int
) -> InlineKeyboardMarkup:
    """Build keyboard for module detail view with navigation.

    Args:
        lang: Language code ('ru' or 'kk') for button labels.
        job_id: Job ID for callback data reference.
        module_idx: Current module index (1-based).

    Returns:
        InlineKeyboardMarkup with prev/next module buttons and back button.
    """
    labels = {
        "en": {
            "prev": "⬅️ Previous module",
            "next": "➡️ Next module",
            "back": "◀️ Module list",
        },
        "ru": {
            "prev": "⬅️ Предыдущий модуль",
            "next": "➡️ Следующий модуль",
            "back": "◀️ К списку модулей",
        },
        "kk": {
            "prev": "⬅️ Алдыңғы модуль",
            "next": "➡️ Келесі модуль",
            "back": "◀️ Модульдер тізімі",
        },
    }

    lang_labels = labels.get(lang, labels["en"])
    builder = InlineKeyboardBuilder()

    # Navigation buttons
    nav_buttons = []
    if module_idx > 1:
        nav_buttons.append(
            InlineKeyboardButton(
                text=lang_labels["prev"],
                callback_data=f"struct_module_{job_id}_{module_idx - 1}",
            )
        )
    nav_buttons.append(
        InlineKeyboardButton(
            text=lang_labels["back"], callback_data="struct_view_modules"
        )
    )
    nav_buttons.append(
        InlineKeyboardButton(
            text=lang_labels["next"],
            callback_data=f"struct_module_{job_id}_{module_idx + 1}",
        )
    )

    builder.row(*nav_buttons)
    return builder.as_markup()
