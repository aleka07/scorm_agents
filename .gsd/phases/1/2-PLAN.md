---
phase: 1
plan: 2
wave: 2
---

# Plan 1.2: Registration Flow & Command Handlers

## Objective
Implement the Telegram bot's registration flow using aiogram 3 FSM (Finite State Machine) with contact sharing, plus the core command handlers (/start, /help, /menu) with inline keyboard navigation scaffold.

## Context
- .gsd/SPEC.md
- .gsd/ROADMAP.md (Phase 1 description)
- src/scorm_agents/bot/config.py (from Plan 1.1)
- src/scorm_agents/bot/db.py (from Plan 1.1)
- src/scorm_agents/bot/models.py (from Plan 1.1)
- src/scorm_agents/bot/main.py (from Plan 1.1)

## Tasks

<task type="auto">
  <name>Registration FSM with contact sharing</name>
  <files>
    src/scorm_agents/bot/handlers/__init__.py [NEW]
    src/scorm_agents/bot/handlers/registration.py [NEW]
    src/scorm_agents/bot/states.py [NEW]
  </files>
  <action>
    1. Create `bot/states.py` — FSM state groups:
       - `RegistrationStates`: waiting_for_contact
       - Future states will be added in later phases (onboarding, goal_elicitation, etc.)
    2. Create `bot/handlers/registration.py` — registration router:
       - `/start` handler:
         - Check if user already registered (has phone) → skip to main menu
         - If not registered → send welcome message in Russian with `ReplyKeyboardMarkup` containing `KeyboardButton(text="📱 Поделиться контактом", request_contact=True)`
         - Set FSM state to `RegistrationStates.waiting_for_contact`
       - Contact message handler (in waiting_for_contact state):
         - Extract phone number from `message.contact`
         - Validate it's the user's own contact (message.contact.user_id == message.from_user.id)
         - Save phone via `update_user_phone(db, user_id, phone)`
         - Send success message and transition to main menu (clear state)
       - All messages are in Russian
    3. Wire the registration router into `bot/main.py`'s Dispatcher
  </action>
  <verify>
    uv run python -c "
from scorm_agents.bot.handlers.registration import registration_router
from scorm_agents.bot.states import RegistrationStates
print('Router:', registration_router.name)
print('States:', list(RegistrationStates.__all_states__))
print('Registration OK')
"
  </verify>
  <done>
    - Registration router handles /start → contact sharing → save phone flow
    - FSM transitions correctly between states
    - Only the user's own contact is accepted
  </done>
</task>

<task type="auto">
  <name>Core command handlers + inline keyboard menu</name>
  <files>
    src/scorm_agents/bot/handlers/commands.py [NEW]
    src/scorm_agents/bot/keyboards.py [NEW]
  </files>
  <action>
    1. Create `bot/keyboards.py` — inline keyboard factory:
       - `main_menu_keyboard()` → InlineKeyboardMarkup with buttons:
         - 📚 Создать курс (callback_data: "create_course")
         - 📊 Мои курсы (callback_data: "my_courses")
         - ❓ Помощь (callback_data: "help")
       - Keep keyboard definitions centralized here
    2. Create `bot/handlers/commands.py` — core command router:
       - `/menu` handler: sends main menu inline keyboard
       - `/help` handler: sends help text describing bot capabilities (in Russian):
         - What the bot does
         - How to create a course
         - Free tier explanation
         - Contact info for more courses
       - Callback query handlers for inline buttons:
         - "create_course" → placeholder message "🚧 В разработке (Phase 3)"
         - "my_courses" → placeholder message "🚧 В разработке (Phase 4)"
         - "help" → same as /help
       - After registration completes, the bot shows the main menu automatically
    3. Wire the commands router into `bot/main.py`
    4. Update `bot/main.py` to:
       - Initialize DB on startup via dispatcher startup event
       - Pass `db` connection to handlers via middleware or dispatcher data
       - Set bot commands list via `bot.set_my_commands()` (start, help, menu)
  </action>
  <verify>
    uv run python -c "
from scorm_agents.bot.handlers.commands import commands_router
from scorm_agents.bot.keyboards import main_menu_keyboard
kb = main_menu_keyboard()
print('Buttons:', [btn.text for row in kb.inline_keyboard for btn in row])
print('Commands OK')
"
  </verify>
  <done>
    - /menu shows inline keyboard with 3 buttons
    - /help shows bot description in Russian
    - Callback handlers respond to inline button presses
    - DB is initialized on bot startup
    - Bot commands are registered with Telegram
  </done>
</task>

<task type="auto">
  <name>Unit tests for registration and commands</name>
  <files>
    tests/test_bot_db.py [NEW]
    tests/test_bot_handlers.py [NEW]
  </files>
  <action>
    1. Create `tests/test_bot_db.py`:
       - Test `init_db` creates all 3 tables
       - Test `get_or_create_user` creates new user and returns existing
       - Test `update_user_phone` updates phone number
       - Test `create_course` + `get_user_courses`
       - Test `get_free_runs_used` counts completed courses
       - Test `save_message` + `get_conversation`
       - Use temp directory for test DB
    2. Create `tests/test_bot_handlers.py`:
       - Test keyboards: verify `main_menu_keyboard()` returns correct buttons
       - Test states: verify `RegistrationStates` has expected states
       - Import tests only (no live Telegram API calls)
  </action>
  <verify>
    uv run pytest tests/test_bot_db.py tests/test_bot_handlers.py -v
  </verify>
  <done>
    - All DB tests pass
    - All handler structure tests pass
    - Tests don't require live Telegram API
  </done>
</task>

## Success Criteria
- [ ] `/start` sends welcome + contact sharing keyboard to unregistered users
- [ ] Contact sharing saves phone and transitions to main menu
- [ ] `/menu` shows inline keyboard with Create Course, My Courses, Help
- [ ] `/help` shows Russian-language bot description
- [ ] Bot commands registered with Telegram BotFather
- [ ] All unit tests pass
