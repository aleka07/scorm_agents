"""Core command handlers — /help, /menu + inline button callbacks."""

from aiogram import F, Router, types
from aiogram.filters import Command

from scorm_agents.bot.keyboards import main_menu_keyboard

commands_router = Router(name="commands")

_HELP_TEXT = (
    "ℹ️ <b>SCORM Agent Bot — Помощь</b>\n\n"
    "Этот бот помогает создавать профессиональные обучающие курсы "
    "в формате SCORM из ваших документов.\n\n"
    "<b>Как это работает:</b>\n"
    "1️⃣ Загрузите документ (PDF, DOCX, PPTX)\n"
    "2️⃣ Опишите цели обучения\n"
    "3️⃣ Получите готовый SCORM-курс с тестами\n\n"
    "<b>Бесплатный тариф:</b>\n"
    "🎁 1 бесплатное создание курса\n"
    "📞 Для дополнительных курсов свяжитесь с нами\n\n"
    "<b>Команды:</b>\n"
    "/start — Начать / регистрация\n"
    "/menu — Главное меню\n"
    "/help — Эта справка"
)


@commands_router.message(Command("menu"))
async def cmd_menu(message: types.Message) -> None:
    """Show the main menu inline keyboard."""
    await message.answer("📋 <b>Главное меню</b>", reply_markup=main_menu_keyboard())


@commands_router.message(Command("help"))
async def cmd_help(message: types.Message) -> None:
    """Show help text."""
    await message.answer(_HELP_TEXT)


# ── Inline button callbacks ──────────────────────────────────────────


@commands_router.callback_query(F.data == "create_course")
async def cb_create_course(callback: types.CallbackQuery) -> None:
    """Placeholder for course creation (Phase 3)."""
    await callback.message.answer("🚧 Создание курсов — в разработке (Phase 3)")
    await callback.answer()


@commands_router.callback_query(F.data == "my_courses")
async def cb_my_courses(callback: types.CallbackQuery) -> None:
    """Placeholder for course list (Phase 4)."""
    await callback.message.answer("🚧 Мои курсы — в разработке (Phase 4)")
    await callback.answer()


@commands_router.callback_query(F.data == "help")
async def cb_help(callback: types.CallbackQuery) -> None:
    """Show help text via inline button."""
    await callback.message.answer(_HELP_TEXT)
    await callback.answer()
