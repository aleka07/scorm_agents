"""Tests for the bot conversational agent and conversation handler."""

import asyncio
import os
import tempfile

import pytest
import pytest_asyncio
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.bot.agent import SYSTEM_PROMPT, _build_messages, stream_response
from scorm_agents.bot.db import get_conversation, init_db, save_message
from scorm_agents.bot.handlers.conversation import _split_message, conversation_router
from scorm_agents.bot.states import ConversationStates


@pytest_asyncio.fixture
async def db():
    """Provide a temporary database connection."""
    with tempfile.TemporaryDirectory() as d:
        conn = await init_db(os.path.join(d, "test.db"))
        yield conn
        await conn.close()


# ── System prompt tests ──────────────────────────────────────────────


def test_system_prompt_is_non_empty():
    """System prompt must contain content."""
    assert len(SYSTEM_PROMPT) > 100


def test_system_prompt_contains_key_phrases():
    """System prompt should mention SCORM and course creation."""
    assert "SCORM" in SYSTEM_PROMPT
    assert "курс" in SYSTEM_PROMPT


# ── Message building tests ───────────────────────────────────────────


@pytest.mark.asyncio
async def test_conversation_history_loading(db):
    """Messages saved to DB should be loaded in correct LangChain format."""
    from scorm_agents.bot.db import get_or_create_user

    await get_or_create_user(db, 1, "TestUser")
    await save_message(db, 1, "user", "Привет")
    await save_message(db, 1, "assistant", "Здравствуйте!")

    history = await get_conversation(db, 1)
    messages = _build_messages(history, "Новый вопрос")

    # System + 2 history + 1 new user message = 4
    assert len(messages) == 4
    assert messages[0].content == SYSTEM_PROMPT  # SystemMessage
    assert messages[1].content == "Привет"  # HumanMessage
    assert messages[2].content == "Здравствуйте!"  # AIMessage
    assert messages[3].content == "Новый вопрос"  # HumanMessage


def test_current_user_context_is_after_history():
    """Fresh user state should override stale course names in chat history."""
    class Msg:
        def __init__(self, role: str, content: str):
            self.role = role
            self.content = content

    history = [
        Msg("user", "что сейчас?"),
        Msg("assistant", "Курс «lets-go» генерируется."),
    ]

    messages = _build_messages(
        history,
        "так что сейчас?",
        user_context='• СЕЙЧАС ИДЁТ ГЕНЕРАЦИЯ КУРСА "Unity"!',
    )

    assert messages[-2].type == "human"
    assert "Unity" in messages[-2].content
    assert "важнее старой истории" in messages[-2].content
    assert messages[-1].content == "так что сейчас?"


@pytest.mark.asyncio
async def test_conversation_history_limit(db):
    """History limit should be respected."""
    from scorm_agents.bot.db import get_or_create_user

    await get_or_create_user(db, 1, "TestUser")

    # Save 10 messages
    for i in range(10):
        role = "user" if i % 2 == 0 else "assistant"
        await save_message(db, 1, role, f"Message {i}")

    # Get with limit of 3
    history = await get_conversation(db, 1, limit=3)
    assert len(history) == 3


# ── Message splitting tests ──────────────────────────────────────────


def test_split_message_short():
    """Short messages should not be split."""
    chunks = _split_message("Hello world")
    assert len(chunks) == 1
    assert chunks[0] == "Hello world"


def test_split_message_long():
    """Messages exceeding 4096 chars should be split into valid chunks."""
    long_message = "x" * 5000
    chunks = _split_message(long_message, max_len=4096)
    assert len(chunks) >= 2
    for chunk in chunks:
        assert len(chunk) <= 4096


def test_split_message_at_newline():
    """Splitting should prefer newline boundaries."""
    # Create a message with a newline near the limit
    part1 = "a" * 4000
    part2 = "b" * 200
    msg = part1 + "\n" + part2
    chunks = _split_message(msg, max_len=4096)
    assert len(chunks) == 2
    assert chunks[0] == part1


# ── ConversationStates tests ─────────────────────────────────────────


def test_conversation_states_exist():
    """ConversationStates.chatting should be defined."""
    assert hasattr(ConversationStates, "chatting")
    assert ConversationStates.chatting is not None


# ── Router structure tests ───────────────────────────────────────────


def test_conversation_router_name():
    """Conversation router should have the correct name."""
    assert conversation_router.name == "conversation"
