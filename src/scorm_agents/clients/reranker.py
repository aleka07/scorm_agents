"""Async reranker client for Qwen3-Reranker-8B via vLLM /v1/score endpoint (ADR-008)."""

from dataclasses import dataclass

import httpx

from scorm_agents.config import Settings


@dataclass
class RerankResult:
    """A single reranking result with original index and relevance score."""

    index: int
    score: float


class RerankerClient:
    """Async client for Qwen3-Reranker-8B via vLLM /v1/score endpoint.

    vLLM serves the reranker at /v1/score with request format::

        {
            "model": "Qwen/Qwen3-Reranker-8B",
            "text_1": "query text",
            "text_2": ["candidate 1", "candidate 2", ...]
        }

    Response format::

        {
            "data": [{"score": 0.95}, {"score": 0.72}, ...]
        }
    """

    def __init__(self, settings: Settings) -> None:
        self.base_url = settings.reranker_base_url
        self.model = settings.reranker_model
        self.top_n = settings.reranker_top_n
        self._client = httpx.AsyncClient(timeout=3000.0)

    async def rerank(
        self,
        query: str,
        documents: list[str],
        top_n: int | None = None,
    ) -> list[RerankResult]:
        """Rerank documents by relevance to query.

        Args:
            query: The search query to rank against.
            documents: List of document texts to rerank.
            top_n: Number of top results to return. Defaults to settings value.

        Returns:
            Top-N results sorted by score descending.
        """
        top_n = top_n or self.top_n

        # vLLM serves Score API at /score (not /v1/score)
        score_url = self.base_url.replace("/v1", "") + "/score"
        response = await self._client.post(
            score_url,
            json={
                "model": self.model,
                "text_1": query,
                "text_2": documents,
            },
        )
        response.raise_for_status()

        data = response.json()["data"]
        results = [
            RerankResult(index=i, score=item["score"])
            for i, item in enumerate(data)
        ]
        results.sort(key=lambda r: r.score, reverse=True)
        return results[:top_n]

    async def close(self) -> None:
        """Close the underlying HTTP client."""
        await self._client.aclose()

    async def __aenter__(self) -> "RerankerClient":
        return self

    async def __aexit__(self, *args) -> None:
        await self.close()
