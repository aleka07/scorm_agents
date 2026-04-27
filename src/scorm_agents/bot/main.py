"""Telegram bot entry point — starts long-polling via aiogram 3."""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import init_db, _now_iso
from scorm_agents.bot.handlers.admin import admin_router
from scorm_agents.bot.handlers.commands import commands_router
from scorm_agents.bot.handlers.conversation import conversation_router
from scorm_agents.bot.handlers.global_commands import global_commands_router
from scorm_agents.bot.handlers.language import language_router
from scorm_agents.bot.handlers.registration import registration_router
from scorm_agents.bot.handlers.structure import structure_router
from scorm_agents.bot.handlers.upload import upload_router
from scorm_agents.bot.handlers.syllabus import syllabus_router
from scorm_agents.bot.queue import JobQueue

logger = logging.getLogger(__name__)

_BOT_COMMANDS = [
    BotCommand(command="start", description="Start / registration"),
    BotCommand(command="menu", description="Main menu"),
    BotCommand(command="help", description="Help"),
    BotCommand(command="language", description="Interface language"),
    BotCommand(command="admin", description="Admin panel"),
]


async def main() -> None:
    """Initialize and start the Telegram bot."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        stream=sys.stderr,
    )

    # Suppress noisy third-party loggers (mirrors cli.py pattern)
    for noisy_logger in [
        "docling.pipeline",
        "docling.document_converter",
        "rapidocr_onnxruntime",
        "rapidocr",
        "httpx",
        "httpcore",
    ]:
        logging.getLogger(noisy_logger).setLevel(logging.ERROR)

    settings = get_bot_settings()
    if not settings.bot_token:
        logger.error("SCORM_TELEGRAM_BOT_TOKEN is not set — aborting.")
        sys.exit(1)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # ── Job queue ────────────────────────────────────────────────────
    job_queue = JobQueue()

    # ── Register routers ─────────────────────────────────────────────
    # Global commands FIRST — /start, /menu, /help break out of any FSM state
    dp.include_router(global_commands_router)
    dp.include_router(registration_router)
    dp.include_router(
        upload_router
    )  # BEFORE commands — intercepts create_course + config
    dp.include_router(
        structure_router
    )  # AFTER upload — handles structure guidance workflow
    dp.include_router(
        language_router
    )  # Language selection after upload, before syllabus
    dp.include_router(
        syllabus_router
    )  # Syllabus module detail drill-down (no FSM state)
    dp.include_router(admin_router)  # BEFORE commands — admin filter gates access
    dp.include_router(commands_router)
    dp.include_router(conversation_router)  # LAST — catches all free-text

    # ── Startup hook ─────────────────────────────────────────────────
    @dp.startup()
    async def on_startup() -> None:
        # Initialize database
        db = await init_db(settings.db_path)
        dp["db"] = db  # available to handlers via middleware/data
        logger.info("Database initialized: %s", settings.db_path)

        # Store db and queue on bot for handler access
        bot._dp_db = db  # type: ignore[attr-defined]
        bot._dp_queue = job_queue  # type: ignore[attr-defined]
        bot._dp_job_queue = job_queue  # type: ignore[attr-defined]

        # ── Recover stale jobs from previous session ─────────────────
        # If the bot was killed mid-pipeline, jobs stay in 'processing'
        # forever. Reset them to 'failed' so they don't inflate queue count.
        cursor = await db.execute(
            "UPDATE jobs SET status = 'failed', "
            "error_message = 'Bot restarted — job interrupted', "
            "completed_at = ? "
            "WHERE status = 'processing'",
            (_now_iso(),),
        )
        await db.commit()
        if cursor.rowcount:
            logger.warning(
                "Reset %d stale 'processing' jobs to 'failed'",
                cursor.rowcount,
            )

        # Start queue worker
        job_queue.start_worker(db, bot, settings)
        logger.info("Job queue started (workers=%d)", settings.queue_workers)

        # ── Re-enqueue orphaned 'queued' jobs from previous session ──
        # The in-memory asyncio.Queue is lost on restart, so any jobs that
        # were waiting in the queue need to be re-added.
        orphan_cursor = await db.execute(
            "SELECT id FROM jobs WHERE status = 'queued' ORDER BY created_at ASC"
        )
        orphaned = await orphan_cursor.fetchall()
        for (job_id,) in orphaned:
            await job_queue.enqueue(job_id)
            logger.info("Re-enqueued orphaned job %d", job_id)
        if orphaned:
            logger.warning(
                "Re-enqueued %d orphaned 'queued' jobs from previous session",
                len(orphaned),
            )

        # Register bot commands with Telegram
        await bot.set_my_commands(_BOT_COMMANDS)

        me = await bot.get_me()
        logger.info("Bot started: @%s (id=%d)", me.username, me.id)

    # ── Shutdown hook ────────────────────────────────────────────────
    @dp.shutdown()
    async def on_shutdown() -> None:
        # Stop queue worker first
        await job_queue.stop()
        logger.info("Job queue stopped.")

        db = dp.workflow_data.get("db")
        if db:
            await db.close()
            logger.info("Database connection closed.")
        logger.info("Bot shutting down…")

    logger.info("Starting polling…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
