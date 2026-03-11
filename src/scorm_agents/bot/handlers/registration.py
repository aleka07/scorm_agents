"""Registration flow — /start + contact sharing."""

from aiogram import F, Router, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from scorm_agents.bot.db import get_or_create_user, get_user, update_user_phone
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.states import RegistrationStates

registration_router = Router(name="registration")


@registration_router.message(CommandStart())
async def cmd_start(message: types.Message, state: FSMContext, db) -> None:
    """Handle /start — welcome new users or show menu to registered ones."""
    user = await get_or_create_user(
        db, message.from_user.id, message.from_user.full_name
    )

    if user.phone:
        # Already registered → show main menu
        await message.answer(
            f"👋 Добро пожаловать, <b>{user.full_name}</b>!\n\n"
            "Выберите действие:",
            reply_markup=main_menu_keyboard(),
        )
        await state.clear()
        return

    # New user → ask for contact
    contact_kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Поделиться контактом", request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.answer(
        "👋 Добро пожаловать в <b>SCORM Agent Bot</b>!\n\n"
        "Я помогу вам создать профессиональные обучающие курсы "
        "из ваших документов.\n\n"
        "Для начала, пожалуйста, поделитесь вашим контактом "
        "для регистрации:",
        reply_markup=contact_kb,
    )
    await state.set_state(RegistrationStates.waiting_for_contact)


@registration_router.message(
    RegistrationStates.waiting_for_contact, F.contact
)
async def handle_contact(message: types.Message, state: FSMContext, db) -> None:
    """Process shared contact — save phone and transition to main menu."""
    contact = message.contact

    # Validate it's the user's own contact
    if contact.user_id != message.from_user.id:
        await message.answer(
            "⚠️ Пожалуйста, поделитесь <b>своим</b> контактом, "
            "а не чужим.",
        )
        return

    phone = contact.phone_number
    await update_user_phone(db, message.from_user.id, phone)

    await message.answer(
        f"✅ Регистрация завершена!\n\n"
        f"📞 Телефон: <code>{phone}</code>\n\n"
        "Теперь вы можете создать свой первый курс бесплатно! 🎉",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer(
        "Выберите действие:",
        reply_markup=main_menu_keyboard(),
    )
    await state.clear()


@registration_router.message(RegistrationStates.waiting_for_contact)
async def handle_non_contact(message: types.Message) -> None:
    """Remind user to share contact if they send something else."""
    await message.answer(
        "📱 Пожалуйста, нажмите кнопку <b>«Поделиться контактом»</b> ниже, "
        "чтобы завершить регистрацию.",
    )
