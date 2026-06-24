"""Embedding client wrapper using LangChain's OpenAIEmbeddings (ADR-008)."""

from __future__ import annotations

from langchain_openai import OpenAIEmbeddings

from scorm_agents.config import Settings


QUERY_INSTRUCT_PREFIX = (
    "Instruct: Given a user question, retrieve relevant document passages that answer it\n"
    "Query: "
)
"""Prefix required by Qwen3-Embedding for asymmetric retrieval (ADR-054)."""


async def embed_queries(
    embeddings: OpenAIEmbeddings, queries: list[str]
) -> list[list[float]]:
    """Embed search queries with the Instruct-prefix for Qwen3-Embedding.

    Uses ``aembed_documents()`` (not ``aembed_query()``) so the prefix
    is included verbatim — LangChain's ``embed_query`` does not support
    prefix injection.

    Args:
        embeddings: Configured OpenAIEmbeddings instance.
        queries: Raw query strings.

    Returns:
        List of embedding vectors, one per query.
    """
    formatted = [f"{QUERY_INSTRUCT_PREFIX}{q}" for q in queries]
    return await embeddings.aembed_documents(formatted)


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
        timeout=settings.embedding_timeout,
        max_retries=settings.embedding_max_retries,
    )
