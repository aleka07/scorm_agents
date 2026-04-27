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
    "You are SCORM Agent Bot, a smart assistant for creating training courses.\n\n"
    "You can:\n"
    "• Help the user create a professional SCORM course from uploaded documents\n"
    "• Define learning goals and course structure\n"
    "• Answer questions about the course creation process\n"
    "• Explain what SCORM is and how it works\n\n"
    "Behavior rules:\n"
    "1. Reply in English.\n"
    "2. Be friendly, professional, and concise.\n"
    "3. Telegram limits messages to 4096 characters, so keep answers compact.\n"
    "4. Do not invent unavailable features. The bot can chat and create courses.\n"
    "5. When the user wants to create a course, explain that they need to upload a PDF/DOCX/PPTX document.\n"
    "6. The first course is free; after that, contact us.\n\n"
    "Available bot commands:\n"
    "• /menu - Main menu\n"
    "• /help - Help\n"
    "• 📚 Create course - upload documents and start course generation\n"
    "• 📊 My courses - view course history\n\n"
    "Suggest the right command when useful."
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
        tier_status = "Limit reached - suggest contacting @alikhan_amirkhan"
    else:
        remaining = settings.max_free_runs - free_runs_used
        tier_status = f"Free plan available ({remaining} generation(s) left)"

    # Check if THIS user has an active (processing/queued) job
    user_active_jobs = [j for j in jobs if j.status in ("processing", "queued")]
    if user_active_jobs:
        active_job = user_active_jobs[0]
        active_title = active_job.title or "Untitled"
        if active_job.status == "processing":
            active_line = (
                f"⚠️ Course \"{active_title}\" is currently being generated. "
                f"Tell the user to wait for it to finish."
            )
        else:
            active_line = (
                f"🕐 Course \"{active_title}\" is queued for generation. "
                f"Tell the user the job is waiting its turn."
            )
    else:
        active_line = "No active jobs."

    # Recent job history
    history_lines = []
    for job in jobs[:5]:
        status_map = {
            "completed": "✅ Ready",
            "processing": "⏳ In progress",
            "queued": "🕐 Queued",
            "failed": "❌ Failed",
        }
        title = job.title or "Untitled"
        status = status_map.get(job.status, job.status)
        date_str = job.created_at.strftime("%d.%m.%Y")
        history_lines.append(f"  - {title}: {status} ({date_str})")

    history_text = "\n".join(history_lines) if history_lines else "  No courses"

    completed_count = sum(1 for j in jobs if j.status == "completed")

    return (
        f"\nUser state:\n"
        f"• Name: {user.full_name}\n"
        f"• Courses created: {completed_count}\n"
        f"• Free runs: {free_runs_used}/{settings.max_free_runs} used\n"
        f"• {tier_status}\n"
        f"• {active_line}\n\n"
        f"Course history:\n{history_text}"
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
            "Service context before replying. Do not answer this block directly. "
            "The current state below is more important than older chat history. "
            "If course titles or statuses conflict, use only this block.\n\n"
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
