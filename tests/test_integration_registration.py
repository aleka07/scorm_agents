"""Integration tests for the full registration flow.

Tests call handler functions directly with mock messages and real DB.
"""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from scorm_agents.bot.handlers.registration import (
    cmd_start,
    handle_contact,
    handle_non_contact,
)
from scorm_agents.bot.db import get_user
from scorm_agents.bot.states import RegistrationStates

from conftest import (
    create_registered_user,
    make_contact_message,
    make_message,
)


@pytest.mark.asyncio
async def test_new_user_start(db, fsm_state):
    """New user /start → welcome + contact keyboard, FSM = waiting_for_contact."""
    msg = make_message(text="/start", user_id=11111, full_name="Alice")

    await cmd_start(msg, fsm_state, db)

    # User created in DB
    user = await get_user(db, 11111)
    assert user is not None
    assert user.full_name == "Alice"
    assert user.phone is None

    # Welcome message sent with contact keyboard request
    msg.answer.assert_called()
    call_text = msg.answer.call_args_list[0].args[0]
    assert "Добро пожаловать" in call_text

    # FSM state set
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") == RegistrationStates.waiting_for_contact


@pytest.mark.asyncio
async def test_contact_sharing(db, fsm_state):
    """Contact sharing → phone saved, registration complete, main menu."""
    # Pre-create user without phone
    from scorm_agents.bot.db import get_or_create_user
    await get_or_create_user(db, 22222, "Bob")
    await fsm_state.set_state(RegistrationStates.waiting_for_contact)

    msg = make_contact_message(user_id=22222, phone="+77009998877", full_name="Bob")

    await handle_contact(msg, fsm_state, db)

    # Phone saved
    user = await get_user(db, 22222)
    assert user.phone == "+77009998877"

    # Two answers: registration complete + main menu
    assert msg.answer.call_count >= 2
    reg_text = msg.answer.call_args_list[0].args[0]
    assert "Регистрация завершена" in reg_text

    # FSM cleared
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") is None


@pytest.mark.asyncio
async def test_returning_user_start(db, fsm_state):
    """Returning user /start → welcome back + main menu, no contact request."""
    await create_registered_user(db, user_id=33333, full_name="Carol")

    msg = make_message(text="/start", user_id=33333, full_name="Carol")

    await cmd_start(msg, fsm_state, db)

    call_text = msg.answer.call_args_list[0].args[0]
    assert "Добро пожаловать" in call_text or "Carol" in call_text

    # Should NOT ask for contact (reply_markup should be inline keyboard, not ReplyKeyboardMarkup with contact request)
    # The returning user path calls state.clear() — no FSM state set
    data = await fsm_state.get_data()
    assert data.get("__fsm_state__") is None


@pytest.mark.asyncio
async def test_wrong_contact(db, fsm_state):
    """Contact from different user_id → warning message."""
    from scorm_agents.bot.db import get_or_create_user
    await get_or_create_user(db, 44444, "Dave")
    await fsm_state.set_state(RegistrationStates.waiting_for_contact)

    # Contact user_id ≠ message sender
    msg = make_contact_message(
        user_id=44444, contact_user_id=99999, phone="+77001234567", full_name="Dave"
    )

    await handle_contact(msg, fsm_state, db)

    # Warning about sharing own contact
    call_text = msg.answer.call_args_list[0].args[0]
    assert "своим" in call_text

    # Phone NOT saved
    user = await get_user(db, 44444)
    assert user.phone is None


@pytest.mark.asyncio
async def test_non_contact_during_registration():
    """Non-contact message during registration → reminder."""
    msg = make_message(text="Hello!", user_id=55555)

    await handle_non_contact(msg)

    call_text = msg.answer.call_args_list[0].args[0]
    assert "Поделиться контактом" in call_text
