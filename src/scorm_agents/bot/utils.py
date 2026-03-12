"""Bot utility functions."""

import logging

from aiogram import types
from aiogram.exceptions import TelegramBadRequest

logger = logging.getLogger(__name__)


async def safe_callback_answer(
    callback: types.CallbackQuery,
    text: str = "",
    show_alert: bool = False,
) -> None:
    """Answer a callback query, suppressing 'query is too old' errors."""
    try:
        await callback.answer(text=text, show_alert=show_alert)
    except TelegramBadRequest as e:
        if "query is too old" in str(e):
            logger.debug("Stale callback query (suppressed): %s", e)
        else:
            raise
