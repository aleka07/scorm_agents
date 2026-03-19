"""Evaluation harness for retrieval quality measurement.

Loads a golden dataset, runs retrieval queries against ChromaDB,
and computes aggregate IR metrics (Precision@k, Recall@k, MRR, NDCG@k).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path

from scorm_agents.clients.embeddings import create_embeddings
from scorm_agents.config import Settings
from scorm_agents.evaluation.metrics import (
    mrr,
    ndcg_at_k,
    precision_at_k,
    recall_at_k,
)
from scorm_agents.ingestion.embedder import embed_query
from scorm_agents.ingestion.store import VectorStore


@dataclass
class QueryResult:
    """Per-query evaluation result."""

    query_id: str
    query: str
    retrieved_ids: list[str]
    relevant_ids: list[str]
    metrics: dict[str, dict[str, float]]  # {metric_name: {"@k": value}}


@dataclass
class EvaluationResult:
    """Aggregate evaluation result across all queries."""

    per_query: list[QueryResult]
    aggregate: dict[str, dict[str, float]]  # {metric_name: {"@k": mean_value}}
    metadata: dict = field(default_factory=dict)


class EvaluationHarness:
    """Runs retrieval evaluation against ChromaDB using a golden dataset.

    Args:
        settings: Application settings with embedding and ChromaDB config.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.store = VectorStore(settings)
        self.embeddings_client = create_embeddings(settings)

    def load_dataset(self, path: Path) -> list[dict]:
        """Load golden dataset JSON and return the list of query entries.

        Args:
            path: Path to golden_dataset.json.

        Returns:
            List of query dicts with keys: query_id, query, relevant_chunk_ids, etc.
        """
        with open(path) as f:
            data = json.load(f)
        return data["queries"]

    async def retrieve(self, query: str, k: int) -> list[str]:
        """Embed a query and retrieve top-k chunk IDs from ChromaDB.

        Args:
            query: Search query string.
            k: Number of results to retrieve.

        Returns:
            Ordered list of chunk IDs (best match first).
        """
        embedding = await embed_query(self.embeddings_client, query)
        results = self.store.query(
            query_embeddings=[embedding],
            n_results=k,
            include=[],  # IDs only — no documents/metadatas needed
        )
        # ChromaDB returns nested lists: results["ids"][0] is the list for query 0
        return results["ids"][0] if results["ids"] else []

    async def evaluate(
        self,
        dataset_path: Path,
        k_values: list[int] | None = None,
    ) -> EvaluationResult:
        """Run full evaluation: retrieve for each query, compute metrics.

        Args:
            dataset_path: Path to golden_dataset.json.
            k_values: List of k values for @k metrics. Defaults to [5, 10, 15].

        Returns:
            EvaluationResult with per-query and aggregate metrics.
        """
        if k_values is None:
            k_values = [5, 10, 15]

        queries = self.load_dataset(dataset_path)
        max_k = max(k_values)

        per_query: list[QueryResult] = []

        for entry in queries:
            query_text = entry["query"]
            relevant = set(entry["relevant_chunk_ids"])
            query_id = entry.get("query_id", "")

            # Retrieve once with max k, then slice for smaller k values
            retrieved = await self.retrieve(query_text, max_k)

            query_metrics: dict[str, dict[str, float]] = {}
            for k in k_values:
                k_label = f"@{k}"
                query_metrics.setdefault("precision", {})[k_label] = precision_at_k(
                    retrieved, relevant, k
                )
                query_metrics.setdefault("recall", {})[k_label] = recall_at_k(
                    retrieved, relevant, k
                )
                query_metrics.setdefault("ndcg", {})[k_label] = ndcg_at_k(
                    retrieved, relevant, k
                )

            # MRR doesn't depend on k — compute once
            query_metrics["mrr"] = {"@all": mrr(retrieved, relevant)}

            per_query.append(
                QueryResult(
                    query_id=query_id,
                    query=query_text,
                    retrieved_ids=retrieved,
                    relevant_ids=list(relevant),
                    metrics=query_metrics,
                )
            )

        # Compute aggregate (mean across queries)
        aggregate = self._aggregate_metrics(per_query)

        metadata = {
            "run_timestamp": datetime.now(timezone.utc).isoformat(),
            "dataset_path": str(dataset_path),
            "dataset_version": self._get_dataset_version(dataset_path),
            "k_values": k_values,
            "num_queries": len(per_query),
        }

        return EvaluationResult(
            per_query=per_query,
            aggregate=aggregate,
            metadata=metadata,
        )

    @staticmethod
    def _aggregate_metrics(
        per_query: list[QueryResult],
    ) -> dict[str, dict[str, float]]:
        """Compute mean of each metric across all queries."""
        if not per_query:
            return {}

        aggregate: dict[str, dict[str, float]] = {}
        n = len(per_query)

        for qr in per_query:
            for metric_name, k_values in qr.metrics.items():
                if metric_name not in aggregate:
                    aggregate[metric_name] = {}
                for k_label, value in k_values.items():
                    aggregate[metric_name][k_label] = (
                        aggregate[metric_name].get(k_label, 0.0) + value
                    )

        # Divide sums by n to get means
        for metric_name in aggregate:
            for k_label in aggregate[metric_name]:
                aggregate[metric_name][k_label] /= n

        return aggregate

    @staticmethod
    def _get_dataset_version(path: Path) -> str:
        """Extract version field from golden dataset JSON."""
        try:
            with open(path) as f:
                data = json.load(f)
            return data.get("version", "unknown")
        except Exception:
            return "unknown"
