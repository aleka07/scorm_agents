"""Telegram bot entry point — starts long-polling via aiogram 3."""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.types import BotCommand

from scorm_agents.bot.config import get_bot_settings
from scorm_agents.bot.db import init_db
from scorm_agents.bot.handlers.commands import commands_router
from scorm_agents.bot.handlers.conversation import conversation_router
from scorm_agents.bot.handlers.registration import registration_router

logger = logging.getLogger(__name__)

_BOT_COMMANDS = [
    BotCommand(command="start", description="Начать / регистрация"),
    BotCommand(command="menu", description="Главное меню"),
    BotCommand(command="help", description="Помощь"),
]


async def main() -> None:
    """Initialize and start the Telegram bot."""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        stream=sys.stderr,
    )

    settings = get_bot_settings()
    if not settings.bot_token:
        logger.error("SCORM_TELEGRAM_BOT_TOKEN is not set — aborting.")
        sys.exit(1)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()

    # ── Register routers ─────────────────────────────────────────────
    dp.include_router(registration_router)
    dp.include_router(commands_router)
    dp.include_router(conversation_router)  # LAST — catches all free-text

    # ── Startup hook ─────────────────────────────────────────────────
    @dp.startup()
    async def on_startup() -> None:
        # Initialize database
        db = await init_db(settings.db_path)
        dp["db"] = db  # available to handlers via middleware/data
        logger.info("Database initialized: %s", settings.db_path)

        # Register bot commands with Telegram
        await bot.set_my_commands(_BOT_COMMANDS)

        me = await bot.get_me()
        logger.info("Bot started: @%s (id=%d)", me.username, me.id)

    # ── Shutdown hook ────────────────────────────────────────────────
    @dp.shutdown()
    async def on_shutdown() -> None:
        if "db" in dp:
            await dp["db"].close()
            logger.info("Database connection closed.")
        logger.info("Bot shutting down…")

    logger.info("Starting polling…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
