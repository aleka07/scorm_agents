"""Conversation handler — routes free-text messages to the LLM agent with streaming."""

from __future__ import annotations

import asyncio
import html
import logging
import re

from aiogram import Router, types
from aiogram.enums import ParseMode
from aiogram.filters import Command

from scorm_agents.bot.agent import stream_response
from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import get_user

logger = logging.getLogger(__name__)

conversation_router = Router(name="conversation")

# Telegram message character limit
_TG_MAX_LEN = 4096


def _md_to_html(text: str) -> str:
    """Convert common Markdown formatting to Telegram-safe HTML.

    Handles: **bold**, *italic*, `inline code`, ```code blocks```,
    and escapes HTML special characters.
    """
    # First, escape HTML entities in the raw text
    text = html.escape(text)

    # Code blocks (```...```) → <pre>...</pre>  (must come before inline code)
    text = re.sub(
        r"```(?:\w+)?\n?(.*?)```",
        r"<pre>\1</pre>",
        text,
        flags=re.DOTALL,
    )

    # Inline code (`...`) → <code>...</code>
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)

    # Bold (**...**) → <b>...</b>
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)

    # Italic (*...*) → <i>...</i>  (only single asterisks, not inside bold)
    text = re.sub(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)", r"<i>\1</i>", text)

    # Markdown headers (### Title) → <b>Title</b>
    text = re.sub(r"^#{1,6}\s+(.+)$", r"<b>\1</b>", text, flags=re.MULTILINE)

    return text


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

    # Send initial "thinking" indicator — no parse_mode for plain emoji
    sent = await message.answer("⏳", parse_mode=None)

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
                    # During streaming, send as plain text (partial MD is unparseable)
                    display = accumulated[:_TG_MAX_LEN]
                    await sent.edit_text(display, parse_mode=None)
                    last_edit_time = now
                except Exception:
                    # "message not modified" or rate-limit — safe to ignore
                    pass

        if not accumulated.strip():
            await sent.edit_text(
                "🤔 Не удалось сгенерировать ответ. Попробуйте ещё раз."
            )
            return

        # Convert final Markdown to HTML and send
        formatted = _md_to_html(accumulated)
        chunks = _split_message(formatted)
        try:
            await sent.edit_text(chunks[0], parse_mode=ParseMode.HTML)
        except Exception:
            # Fallback: send as plain text if HTML parsing fails
            try:
                await sent.edit_text(accumulated[:_TG_MAX_LEN], parse_mode=None)
            except Exception:
                pass

        # Send remaining chunks as new messages
        for chunk in chunks[1:]:
            try:
                await message.answer(chunk, parse_mode=ParseMode.HTML)
            except Exception:
                await message.answer(chunk, parse_mode=None)

    except Exception:
        logger.exception("Error streaming LLM response for user %d", user_id)
        try:
            await sent.edit_text(
                "❌ Произошла ошибка при генерации ответа. Попробуйте позже."
            )
        except Exception:
            pass
