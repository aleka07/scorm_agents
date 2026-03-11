"""Langfuse tracing integration for pipeline observability."""

from __future__ import annotations

import logging
import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from langfuse.langchain import CallbackHandler

    from scorm_agents.config import Settings

logger = logging.getLogger(__name__)


def get_langfuse_handler(settings: Settings) -> CallbackHandler | None:
    """Create a Langfuse CallbackHandler when tracing is enabled.

    Returns None when disabled or if initialisation fails, so call sites
    can safely do ``callbacks = [h for h in [handler] if h]``.
    """
    if not settings.langfuse_enabled:
        return None

    if not settings.langfuse_public_key or not settings.langfuse_secret_key:
        logger.warning(
            "Langfuse enabled but public/secret key missing — skipping tracing"
        )
        return None

    try:
        # Set env vars so get_client() inside CallbackHandler picks them up
        os.environ["LANGFUSE_PUBLIC_KEY"] = settings.langfuse_public_key
        os.environ["LANGFUSE_SECRET_KEY"] = settings.langfuse_secret_key
        if settings.langfuse_host:
            os.environ["LANGFUSE_HOST"] = settings.langfuse_host

        from langfuse.langchain import CallbackHandler  # noqa: WPS442

        handler = CallbackHandler()
        logger.info("Langfuse tracing enabled → %s", settings.langfuse_host)
        return handler
    except Exception:
        logger.warning("Failed to initialise Langfuse handler", exc_info=True)
        return None


def get_trace_url(handler: CallbackHandler | None, settings: Settings | None = None) -> str | None:
    """Build the Langfuse trace URL after a pipeline run.

    Returns None if handler is None or no trace was recorded.
    """
    if handler is None:
        return None

    try:
        trace_id = getattr(handler, "last_trace_id", None)
        if not trace_id:
            return None

        # Build URL from settings host + trace_id
        host = "http://localhost:3000"
        if settings and settings.langfuse_host:
            host = settings.langfuse_host.rstrip("/")

        return f"{host}/trace/{trace_id}"
    except Exception:
        logger.debug("Could not retrieve Langfuse trace URL", exc_info=True)
        return None
