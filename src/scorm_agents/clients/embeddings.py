"""Embedding client wrapper using LangChain's OpenAIEmbeddings (ADR-008)."""

from langchain_openai import OpenAIEmbeddings

from scorm_agents.config import Settings


def create_embeddings(settings: Settings) -> OpenAIEmbeddings:
    """Create an embedding client from settings.

    Args:
        settings: Application settings with embedding endpoint config.

    Returns:
        Configured OpenAIEmbeddings instance.
    """
    return OpenAIEmbeddings(
        model=settings.embedding_model,
        base_url=settings.embedding_base_url,
        api_key=settings.embedding_api_key,
    )
