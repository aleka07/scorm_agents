"""Error hierarchy and retry utilities for SCORM Agents."""

from __future__ import annotations

import asyncio
import functools
import logging
from typing import Callable, TypeVar

import httpx

logger = logging.getLogger(__name__)

F = TypeVar("F", bound=Callable)


# ---------------------------------------------------------------------------
# Error hierarchy
# ---------------------------------------------------------------------------


class ScormAgentsError(Exception):
    """Base error for all SCORM Agents errors."""


class IngestionError(ScormAgentsError):
    """Document processing failures (conversion, chunking, embedding)."""


class LLMError(ScormAgentsError):
    """LLM, embedding, or reranker call failures."""


class PackagingError(ScormAgentsError):
    """SCORM packaging failures (template rendering, ZIP creation)."""


class ConfigError(ScormAgentsError):
    """Configuration or connectivity issues."""


# ---------------------------------------------------------------------------
# Retry decorator
# ---------------------------------------------------------------------------

# Transient errors that are safe to retry
_TRANSIENT_EXCEPTIONS = (
    httpx.ConnectError,
    httpx.TimeoutException,
    httpx.RemoteProtocolError,
    ConnectionError,
    TimeoutError,
)


def retry_async(
    max_retries: int = 3,
    backoff: float = 1.0,
    transient_exceptions: tuple = _TRANSIENT_EXCEPTIONS,
) -> Callable:
    """Async retry decorator with exponential backoff for transient errors.

    Usage:
        @retry_async(max_retries=3, backoff=1.0)
        async def call_llm(...): ...
    """

    def decorator(fn: F) -> F:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            last_exception = None
            for attempt in range(max_retries + 1):
                try:
                    return await fn(*args, **kwargs)
                except transient_exceptions as e:
                    last_exception = e
                    if attempt < max_retries:
                        wait = backoff * (2**attempt)
                        logger.warning(
                            "Transient error in %s (attempt %d/%d), retrying in %.1fs: %s",
                            fn.__name__,
                            attempt + 1,
                            max_retries,
                            wait,
                            e,
                        )
                        await asyncio.sleep(wait)
                    else:
                        raise LLMError(
                            f"{fn.__name__} failed after {max_retries + 1} attempts: {e}"
                        ) from e
            # Should not reach here
            raise LLMError(f"{fn.__name__} failed: {last_exception}") from last_exception

        return wrapper  # type: ignore[return-value]

    return decorator
