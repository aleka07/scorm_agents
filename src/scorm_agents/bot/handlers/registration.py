"""Registration flow — /start + contact sharing."""

from aiogram import F, Router, types
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import KeyboardButton, ReplyKeyboardMarkup, ReplyKeyboardRemove

from scorm_agents.bot.db import get_language_config, get_or_create_user, get_user, update_user_phone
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
        lang = await get_language_config(db, user.id)
        welcome = {
            "en": f"👋 Welcome, <b>{user.full_name}</b>!\n\nChoose an action:",
            "ru": f"👋 Добро пожаловать, <b>{user.full_name}</b>!\n\nВыберите действие:",
            "kk": f"👋 Қош келдіңіз, <b>{user.full_name}</b>!\n\nӘрекетті таңдаңыз:",
        }
        await message.answer(
            welcome.get(lang, welcome["en"]),
            reply_markup=main_menu_keyboard(lang),
        )
        await state.clear()
        return

    # New user → ask for contact
    contact_kb = ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="📱 Share contact", request_contact=True)]
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )
    await message.answer(
        "👋 Welcome to <b>SCORM Agent Bot</b>!\n\n"
        "I will help you create professional training courses "
        "from your documents.\n\n"
        "To get started, please share your contact "
        "for registration:",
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
            "⚠️ Please share <b>your own</b> contact, not someone else's.",
        )
        return

    phone = contact.phone_number
    await update_user_phone(db, message.from_user.id, phone)

    await message.answer(
        f"✅ Registration complete!\n\n"
        f"📞 Phone: <code>{phone}</code>\n\n"
        "Now you can create your first course for free.",
        reply_markup=ReplyKeyboardRemove(),
    )
    await message.answer(
        "Choose an action:",
        reply_markup=main_menu_keyboard(),
    )
    await state.clear()


@registration_router.message(RegistrationStates.waiting_for_contact)
async def handle_non_contact(message: types.Message) -> None:
    """Remind user to share contact if they send something else."""
    await message.answer(
        "📱 Please tap <b>Share contact</b> below to finish registration.",
    )
