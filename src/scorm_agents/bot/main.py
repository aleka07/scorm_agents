"""Telegram bot entry point — starts long-polling via aiogram 3."""

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from scorm_agents.bot.config import get_bot_settings

logger = logging.getLogger(__name__)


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

    # ── Register routers (added in Plan 1.2) ─────────────────────────
    # from scorm_agents.bot.handlers.registration import registration_router
    # from scorm_agents.bot.handlers.commands import commands_router
    # dp.include_router(registration_router)
    # dp.include_router(commands_router)

    # ── Startup hook ─────────────────────────────────────────────────
    @dp.startup()
    async def on_startup() -> None:
        me = await bot.get_me()
        logger.info("Bot started: @%s (id=%d)", me.username, me.id)

    # ── Shutdown hook ────────────────────────────────────────────────
    @dp.shutdown()
    async def on_shutdown() -> None:
        logger.info("Bot shutting down…")

    logger.info("Starting polling…")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
