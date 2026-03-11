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
        callbacks: Optional LangChain callbacks (e.g. Langfuse handler).

    Returns:
        Configured OpenAIEmbeddings instance.
    """
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
        callbacks=callbacks,
    )
