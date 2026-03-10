"""Batch embedding pipeline using LangChain's OpenAIEmbeddings."""

from langchain_openai import OpenAIEmbeddings

from scorm_agents.ingestion.chunker import DocumentChunk


async def embed_chunks(
    embeddings_client: OpenAIEmbeddings,
    chunks: list[DocumentChunk],
    batch_size: int = 100,
) -> list[list[float]]:
    """Embed chunk texts in batches using Qwen3-Embedding-8B.

    Args:
        embeddings_client: Configured OpenAIEmbeddings from create_embeddings().
        chunks: List of DocumentChunk objects.
        batch_size: Number of texts to embed per API call.

    Returns:
        List of embedding vectors, parallel to input chunks.
    """
    texts = [chunk.text for chunk in chunks]
    all_embeddings: list[list[float]] = []

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        batch_embeddings = await embeddings_client.aembed_documents(batch)
        all_embeddings.extend(batch_embeddings)

    return all_embeddings


async def embed_query(
    embeddings_client: OpenAIEmbeddings,
    query: str,
) -> list[float]:
    """Embed a single query for retrieval.

    Args:
        embeddings_client: Configured OpenAIEmbeddings.
        query: Query string to embed.

    Returns:
        Embedding vector for the query.
    """
    return await embeddings_client.aembed_query(query)
