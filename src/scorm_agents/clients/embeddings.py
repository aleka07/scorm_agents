"""Embedding client wrapper using LangChain's OpenAIEmbeddings (ADR-008)."""

from __future__ import annotations

from langchain_openai import OpenAIEmbeddings

from scorm_agents.config import Settings


def create_embeddings(
    settings: Settings,
    callbacks: list | None = None,
) -> OpenAIEmbeddings:
    """Create an embedding client from settings.

    Args:
        settings: Application settings with embedding endpoint config.
        callbacks: Optional LangChain callbacks (kept for API compat, unused).

    Returns:
        Configured OpenAIEmbeddings instance.
    """
    # Note: callbacks NOT passed to constructor — OpenAIEmbeddings doesn't
    # support it and it leaks into model_kwargs → API call.
    # Langfuse v4 traces embeddings via OTEL auto-instrumentation.
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
    )
