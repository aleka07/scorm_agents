"""Tests for bot handler structure and keyboards (no live Telegram API)."""

import asyncio
from unittest.mock import MagicMock

import pytest

from scorm_agents.bot.handlers.admin import AdminFilter, admin_router
from scorm_agents.bot.handlers.commands import commands_router
from scorm_agents.bot.handlers.registration import registration_router
from scorm_agents.bot.keyboards import main_menu_keyboard
from scorm_agents.bot.states import RegistrationStates


def test_main_menu_keyboard_buttons():
    """Main menu keyboard has the expected 4 buttons."""
    kb = main_menu_keyboard("ru")
    buttons = [btn.text for row in kb.inline_keyboard for btn in row]
    assert buttons == ["📚 Создать курс", "📊 Мои курсы", "❓ Помощь", "❌ Закрыть"]


def test_main_menu_keyboard_buttons_all_languages():
    """Main menu keyboard supports English, Russian, and Kazakh."""
    expected = {
        "en": ["📚 Create course", "📊 My courses", "❓ Help", "❌ Close"],
        "ru": ["📚 Создать курс", "📊 Мои курсы", "❓ Помощь", "❌ Закрыть"],
        "kk": ["📚 Курс жасау", "📊 Менің курстарым", "❓ Көмек", "❌ Жабу"],
    }
    for lang, labels in expected.items():
        kb = main_menu_keyboard(lang)
        buttons = [btn.text for row in kb.inline_keyboard for btn in row]
        assert buttons == labels


def test_main_menu_callback_data():
    """Callback data values match expected strings."""
    kb = main_menu_keyboard()
    data = [btn.callback_data for row in kb.inline_keyboard for btn in row]
    assert data == ["create_course", "my_courses", "help", "close_menu"]


def test_registration_states():
    """RegistrationStates has the expected states."""
    states = list(RegistrationStates.__all_states__)
    assert len(states) == 1
    assert "waiting_for_contact" in states[0].state


def test_registration_router_exists():
    """Registration router is properly named."""
    assert registration_router.name == "registration"


def test_commands_router_exists():
    """Commands router is properly named."""
    assert commands_router.name == "commands"


def test_admin_router_exists():
    """Admin router is properly named."""
    assert admin_router.name == "admin"


@pytest.mark.asyncio
async def test_admin_filter_rejects_non_admin(monkeypatch):
    """AdminFilter rejects a non-admin user ID."""
    import scorm_agents.bot.handlers.admin as admin_mod
    # Reset cached admin_ids
    monkeypatch.setattr(admin_mod, "_admin_ids", [99999])

    filt = AdminFilter()

    msg = MagicMock()
    msg.from_user = MagicMock()
    msg.from_user.id = 12345  # not in admin list

    result = await filt(msg)
    assert result is False

    # Admin ID should pass
    msg.from_user.id = 99999
    result = await filt(msg)
    assert result is True
