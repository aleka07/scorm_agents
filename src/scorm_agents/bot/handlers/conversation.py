"""Conversation handler — routes free-text messages to the LLM agent with streaming."""

from __future__ import annotations

import asyncio
import logging

from aiogram import Router, types
from aiogram.filters import Command

from scorm_agents.bot.agent import stream_response
from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import get_user

logger = logging.getLogger(__name__)

conversation_router = Router(name="conversation")

# Telegram message character limit
_TG_MAX_LEN = 4096


def _split_message(text: str, max_len: int = _TG_MAX_LEN) -> list[str]:
    """Split a long message into chunks that fit within Telegram's limit."""
    if len(text) <= max_len:
        return [text]
    chunks: list[str] = []
    while text:
        if len(text) <= max_len:
            chunks.append(text)
            break
        # Try to split at the last newline within max_len
        split_idx = text.rfind("\n", 0, max_len)
        if split_idx == -1:
            # No newline found — split at last space
            split_idx = text.rfind(" ", 0, max_len)
        if split_idx == -1:
            # No space either — hard split
            split_idx = max_len
        chunks.append(text[:split_idx])
        text = text[split_idx:].lstrip("\n")
    return chunks


@conversation_router.message(~Command(commands=["start", "menu", "help"]))
async def handle_conversation(message: types.Message, db) -> None:
    """Handle free-text messages by streaming an LLM response."""
    if not message.text:
        return

    user_id = message.from_user.id

    # Check if user is registered (has phone)
    user = await get_user(db, user_id)
    if not user or not user.phone:
        await message.answer(
            "⚠️ Пожалуйста, сначала зарегистрируйтесь с помощью /start"
        )
        return

    settings = get_bot_settings()

    # Send initial "thinking" indicator
    sent = await message.answer("⏳")

    try:
        accumulated = ""
        token_count = 0
        last_edit_time = asyncio.get_event_loop().time()

        async for token in stream_response(db, user_id, message.text, settings):
            accumulated += token
            token_count += 1

            now = asyncio.get_event_loop().time()
            elapsed = now - last_edit_time

            # Edit message every ~15 tokens or every stream_edit_interval seconds
            if token_count % 15 == 0 or elapsed >= settings.stream_edit_interval:
                try:
                    # Truncate display if exceeding Telegram limit
                    display = accumulated[:_TG_MAX_LEN]
                    await sent.edit_text(display)
                    last_edit_time = now
                except Exception:
                    # "message not modified" or rate-limit — safe to ignore
                    pass

        if not accumulated.strip():
            await sent.edit_text(
                "🤔 Не удалось сгенерировать ответ. Попробуйте ещё раз."
            )
            return

        # Final edit with the complete response
        chunks = _split_message(accumulated)
        try:
            await sent.edit_text(chunks[0])
        except Exception:
            pass

        # Send remaining chunks as new messages
        for chunk in chunks[1:]:
            await message.answer(chunk)

    except Exception:
        logger.exception("Error streaming LLM response for user %d", user_id)
        try:
            await sent.edit_text(
                "❌ Произошла ошибка при генерации ответа. Попробуйте позже."
            )
        except Exception:
            pass
