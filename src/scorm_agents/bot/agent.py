"""LangGraph-powered conversational agent for the Telegram bot.

Provides a streaming chat interface backed by Qwen3.5-122B via the same
vLLM endpoint used by the SCORM pipeline.  Conversation history is loaded
from and saved to the SQLite ``conversations`` table — no LangGraph
checkpointer is used (the DB is the source of truth).
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from typing import TYPE_CHECKING

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from scorm_agents.bot.db import get_conversation, save_message

if TYPE_CHECKING:
    import aiosqlite

    from scorm_agents.bot.config import BotSettings

logger = logging.getLogger(__name__)

# ── System prompt ────────────────────────────────────────────────────

SYSTEM_PROMPT = (
    "Ты — SCORM Agent Bot, умный ассистент для создания обучающих курсов.\n\n"
    "Твои возможности:\n"
    "• Помочь пользователю создать профессиональный SCORM-курс из загруженных документов\n"
    "• Определить цели обучения и структуру курса\n"
    "• Ответить на вопросы о процессе создания курсов\n"
    "• Объяснить, что такое SCORM и как он работает\n\n"
    "Правила поведения:\n"
    "1. Отвечай на русском языке. Если пользователь пишет на казахском — отвечай на казахском.\n"
    "2. Будь дружелюбным, профессиональным и лаконичным.\n"
    "3. Telegram ограничивает сообщения до 4096 символов — держи ответы компактными.\n"
    "4. Не выдумывай функции, которых нет. Бот пока умеет только общаться и создавать курсы.\n"
    "5. Когда пользователь хочет создать курс, объясни, что нужно загрузить документ (PDF/DOCX/PPTX).\n"
    "6. Первый курс бесплатный, далее — свяжитесь с нами.\n\n"
    "Начни разговор приветливо, если это первое сообщение пользователя."
)


def _build_messages(
    history: list,
    user_text: str,
) -> list:
    """Convert DB conversation rows + new user text into LangChain messages."""
    messages: list = [SystemMessage(content=SYSTEM_PROMPT)]
    for msg in history:
        if msg.role == "user":
            messages.append(HumanMessage(content=msg.content))
        elif msg.role == "assistant":
            messages.append(AIMessage(content=msg.content))
    messages.append(HumanMessage(content=user_text))
    return messages


def _create_chat_llm(settings: BotSettings) -> ChatOpenAI:
    """Create a streaming ChatOpenAI instance for bot conversations.

    Uses BotSettings for LLM connection — separate from pipeline Settings
    so timeouts and model can differ.
    """
    return ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        api_key="EMPTY",
        temperature=0.7,
        max_tokens=4096,  # Telegram-appropriate length
        request_timeout=settings.llm_timeout,
        streaming=True,
        max_retries=2,
        extra_body={
            "chat_template_kwargs": {
                "enable_thinking": False,  # ADR-010: wasteful for chat
            }
        },
    )


async def stream_response(
    db: "aiosqlite.Connection",
    user_id: int,
    user_text: str,
    settings: "BotSettings",
) -> AsyncIterator[str]:
    """Stream an LLM response token-by-token for the given user message.

    1. Saves the user message to DB
    2. Loads conversation history (last N messages)
    3. Streams tokens from the LLM
    4. After streaming completes, saves the full assistant response to DB

    Yields:
        Individual string tokens as they arrive from the LLM.
    """
    # Persist user message
    await save_message(db, user_id, "user", user_text)

    # Load recent history (excluding the message we just saved — it's in user_text)
    history = await get_conversation(
        db, user_id, limit=settings.conversation_history_limit
    )
    # Remove the last message if it's the one we just saved (it's already in user_text)
    if history and history[-1].role == "user" and history[-1].content == user_text:
        history = history[:-1]

    messages = _build_messages(history, user_text)

    llm = _create_chat_llm(settings)
    full_response = []

    logger.info("Streaming LLM response for user %d (history: %d msgs)", user_id, len(history))

    async for chunk in llm.astream(messages):
        token = chunk.content
        if token:
            full_response.append(token)
            yield token

    # Persist the complete assistant response
    assistant_text = "".join(full_response)
    if assistant_text.strip():
        await save_message(db, user_id, "assistant", assistant_text)
        logger.info(
            "Saved assistant response for user %d (%d chars)",
            user_id,
            len(assistant_text),
        )
