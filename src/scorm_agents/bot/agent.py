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

from scorm_agents.bot.db import (
    get_conversation,
    get_free_runs_used,

    get_user,
    get_user_jobs,
    save_message,
)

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
    "Доступные команды бота:\n"
    "• /menu — Главное меню (предлагай, когда пользователь не знает что делать)\n"
    "• /help — Помощь\n"
    "• 📚 Создать курс — начать загрузку документов (предлагай, когда пользователь хочет создать курс)\n"
    "• 📊 Мои курсы — посмотреть историю курсов\n\n"
    "Предлагай подходящие команды, когда это уместно. Например:\n"
    "- Если пользователь хочет создать курс → предложи нажать «📚 Создать курс» в меню\n"
    "- Если спрашивает о прошлых курсах → предложи «📊 Мои курсы»\n"
    "- Если у пользователя исчерпан лимит → объясни и дай контакты\n\n"
    "Начни разговор приветливо, если это первое сообщение пользователя."
)


async def build_user_context(
    db: "aiosqlite.Connection",
    user_id: int,
    settings: "BotSettings",
) -> str:
    """Build a dynamic user context block for the system prompt.

    Includes user name, course history, free-tier status, and active jobs.
    """
    user = await get_user(db, user_id)
    if not user:
        return ""

    jobs = await get_user_jobs(db, user_id)
    free_runs_used = await get_free_runs_used(db, user_id)
    # Determine tier status
    if free_runs_used >= settings.max_free_runs:
        tier_status = "Лимит исчерпан — предложи написать админу @alikhan_amirkhan"
    else:
        remaining = settings.max_free_runs - free_runs_used
        tier_status = f"Бесплатный тариф доступен ({remaining} генерация(й) осталось)"

    # Check if THIS user has an active (processing/queued) job
    user_active_jobs = [j for j in jobs if j.status in ("processing", "queued")]
    if user_active_jobs:
        active_job = user_active_jobs[0]
        active_title = active_job.title or "Без названия"
        if active_job.status == "processing":
            active_line = (
                f"⚠️ СЕЙЧАС ИДЁТ ГЕНЕРАЦИЯ КУРСА \"{active_title}\"! "
                f"Сообщи пользователю, что его курс генерируется и нужно подождать."
            )
        else:
            active_line = (
                f"🕐 Курс \"{active_title}\" в очереди на генерацию. "
                f"Сообщи пользователю, что задание ожидает своей очереди."
            )
    else:
        active_line = "Активных заданий нет."

    # Recent job history
    history_lines = []
    for job in jobs[:5]:
        status_map = {
            "completed": "✅ Готов",
            "processing": "⏳ В процессе",
            "queued": "🕐 В очереди",
            "failed": "❌ Ошибка",
        }
        title = job.title or "Без названия"
        status = status_map.get(job.status, job.status)
        date_str = job.created_at.strftime("%d.%m.%Y")
        history_lines.append(f"  - {title}: {status} ({date_str})")

    history_text = "\n".join(history_lines) if history_lines else "  Нет курсов"

    completed_count = sum(1 for j in jobs if j.status == "completed")

    return (
        f"\nСостояние пользователя:\n"
        f"• Имя: {user.full_name}\n"
        f"• Курсов создано: {completed_count}\n"
        f"• Бесплатные запуски: {free_runs_used}/{settings.max_free_runs} использовано\n"
        f"• {tier_status}\n"
        f"• {active_line}\n\n"
        f"История курсов:\n{history_text}"
    )


def _build_messages(
    history: list,
    user_text: str,
    user_context: str = "",
) -> list:
    """Convert DB conversation rows + new user text into LangChain messages."""
    messages: list = [SystemMessage(content=SYSTEM_PROMPT)]
    for msg in history:
        if msg.role == "user":
            messages.append(HumanMessage(content=msg.content))
        elif msg.role == "assistant":
            messages.append(AIMessage(content=msg.content))
    if user_context:
        messages.append(HumanMessage(content=(
            "Служебный контекст перед ответом. Не отвечай на этот блок напрямую. "
            "Актуальное состояние ниже важнее старой истории диалога. "
            "Если названия курсов или статусы в истории конфликтуют с этим блоком, "
            "используй только этот блок.\n\n"
            f"{user_context}"
        )))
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
    3. Builds dynamic user context from DB
    4. Streams tokens from the LLM
    5. After streaming completes, saves the full assistant response to DB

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

    # Build dynamic user context
    user_context = await build_user_context(db, user_id, settings)

    messages = _build_messages(history, user_text, user_context=user_context)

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
