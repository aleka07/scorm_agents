"""Baseline measurement and report generation for retrieval quality.

Runs the EvaluationHarness against the current pipeline, generates
JSON and Markdown reports with per-query breakdowns.

CLI usage:
    uv run python -m scorm_agents.evaluation.baseline
    uv run python -m scorm_agents.evaluation.baseline --no-scope
    uv run python -m scorm_agents.evaluation.baseline --k 5,10,15,20
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from scorm_agents.config import Settings, get_settings
from scorm_agents.evaluation.harness import (
    DEFAULT_DATASET,
    EvaluationHarness,
    EvaluationResult,
)


# ─── Report Generation ──────────────────────────────────────────────


def build_config_snapshot(settings: Settings) -> dict:
    """Capture pipeline configuration for reproducibility."""
    return {
        "embedding_base_url": settings.embedding_base_url,
        "embedding_model": settings.embedding_model,
        "chroma_persist_dir": settings.chroma_persist_dir,
        "retrieval_n_results": settings.retrieval_n_results,
        "retrieval_similarity_threshold": settings.retrieval_similarity_threshold,
        "reranker_enabled": settings.reranker_enabled,
        "reranker_model": (
            settings.reranker_model if settings.reranker_enabled else "N/A"
        ),
        "chunk_max_tokens": settings.chunk_max_tokens,
    }


def generate_json_report(
    result: EvaluationResult,
    config: dict,
) -> dict:
    """Generate a structured JSON report from evaluation results."""
    return {
        "metadata": {
            "run_timestamp": result.metadata.get("run_timestamp", ""),
            "pipeline_config": config,
            "dataset_version": result.metadata.get("dataset_version", "unknown"),
            "num_queries": result.metadata.get("num_queries", 0),
            "k_values": result.metadata.get("k_values", []),
            "use_doc_scope": result.metadata.get("use_doc_scope", False),
            "corpus_size": result.metadata.get("corpus_size", 0),
        },
        "aggregate": result.aggregate,
        "per_query": [
            {
                "query_id": qr.query_id,
                "query": qr.query,
                "retrieved_ids": qr.retrieved_ids,
                "relevant_ids": qr.relevant_ids,
                "metrics": qr.metrics,
            }
            for qr in result.per_query
        ],
    }


def generate_markdown_report(
    result: EvaluationResult,
    config: dict,
) -> str:
    """Generate a Markdown report from evaluation results."""
    lines: list[str] = []
    ts = result.metadata.get("run_timestamp", "N/A")
    version = result.metadata.get("dataset_version", "unknown")
    n_queries = result.metadata.get("num_queries", 0)
    use_scope = result.metadata.get("use_doc_scope", False)
    corpus_size = result.metadata.get("corpus_size", 0)

    lines.append("# Baseline Retrieval Metrics\n")
    lines.append(f"**Timestamp**: {ts}")
    lines.append(f"**Dataset version**: v{version}")
    lines.append(f"**Queries evaluated**: {n_queries}")
    lines.append(f"**Corpus size**: {corpus_size} chunks")
    lines.append(f"**doc_scope filtering**: {'enabled' if use_scope else 'disabled (corpus-wide)'}")
    lines.append("")

    # Pipeline config table
    lines.append("## Pipeline Configuration\n")
    lines.append("| Parameter | Value |")
    lines.append("|-----------|-------|")
    for key, val in config.items():
        lines.append(f"| `{key}` | `{val}` |")
    lines.append("")

    # Aggregate results table
    lines.append("## Aggregate Results\n")

    k_labels = sorted(
        [k for k in result.aggregate.get("precision", {}).keys()],
        key=lambda x: int(x.replace("@", "")) if x.startswith("@") else 0,
    )

    header = f"| {'Metric':<12} |" + "".join(f" {k:>8} |" for k in k_labels)
    separator = f"|{'-' * 14}|" + "".join(f"{'-' * 10}|" for _ in k_labels)
    lines.append(header)
    lines.append(separator)

    for metric_name in ["precision", "recall", "ndcg", "mrr"]:
        values = result.aggregate.get(metric_name, {})
        if metric_name == "mrr":
            mrr_val = values.get("@all", 0.0)
            row = f"| {metric_name:<12} |" + f" {mrr_val:>8.4f} |"
            row += "".join(f" {'—':>8} |" for _ in k_labels[1:])
        else:
            row = f"| {metric_name:<12} |" + "".join(
                f" {values.get(k, 0.0):>8.4f} |" for k in k_labels
            )
        lines.append(row)

    lines.append("")

    # Note section
    lines.append("## Note\n")
    threshold = config.get("retrieval_similarity_threshold", "N/A")
    lines.append(
        f"Chunks above similarity threshold `{threshold}` are filtered out "
        f"before metrics computation."
    )

    return "\n".join(lines)


# ─── Baseline Runner ─────────────────────────────────────────────────


async def run_baseline(
    settings: Settings,
    dataset_path: Path | None = None,
    k_values: list[int] | None = None,
    *,
    use_doc_scope: bool = False,
    output_dir: Path = Path("reports"),
) -> EvaluationResult:
    """Run full baseline evaluation and save reports.

    Args:
        settings: Application settings.
        dataset_path: Path to golden dataset. Uses default if None.
        k_values: List of k values. Defaults to [5, 10, 15].
        use_doc_scope: If True, filter by document. Default False.
        output_dir: Directory for report output.

    Returns:
        EvaluationResult with all metrics.
    """
    harness = EvaluationHarness(settings)

    # Preflight checks
    count = harness.store.count()
    if count == 0:
        raise RuntimeError("ChromaDB is empty. Ingest documents first.")

    if dataset_path is None:
        dataset_path = DEFAULT_DATASET

    if not dataset_path.exists():
        raise FileNotFoundError(f"Golden dataset not found: {dataset_path}")

    print(f"ChromaDB: {count} chunks indexed")
    print(f"Dataset:  {dataset_path}")
    print(f"doc_scope: {'enabled' if use_doc_scope else 'disabled (corpus-wide)'}")
    print()

    # Run evaluation
    result = await harness.evaluate(
        dataset_path, k_values, use_doc_scope=use_doc_scope,
    )

    # Build config and reports
    config = build_config_snapshot(settings)
    json_report = generate_json_report(result, config)
    md_report = generate_markdown_report(result, config)

    # Save reports
    output_dir.mkdir(parents=True, exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = output_dir / f"baseline_{ts}.json"
    md_path = output_dir / f"baseline_{ts}.md"

    json_path.write_text(json.dumps(json_report, ensure_ascii=False, indent=2))
    md_path.write_text(md_report)

    print(f"JSON report: {json_path}")
    print(f"MD report:   {md_path}")

    # Print summary table
    print()
    print(md_report)

    return result


# ─── CLI ──────────────────────────────────────────────────────────────


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="python -m scorm_agents.evaluation.baseline",
        description="Run baseline retrieval evaluation and generate reports.",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=None,
        help="Path to golden dataset JSON (default: evaluation/data/golden_dataset.json)",
    )
    parser.add_argument(
        "--k",
        type=str,
        default="5,10,15",
        help="Comma-separated k values for @k metrics (default: 5,10,15)",
    )
    parser.add_argument(
        "--doc-scope",
        action="store_true",
        default=False,
        help="Enable doc_scope filtering (per-document search). Default: corpus-wide.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path("reports"),
        help="Directory for report output (default: reports/)",
    )
    return parser.parse_args(argv)


def main() -> None:
    """CLI entry point."""
    args = parse_args()
    settings = get_settings()
    k_values = [int(x.strip()) for x in args.k.split(",")]

    try:
        asyncio.run(
            run_baseline(
                settings,
                dataset_path=args.dataset,
                k_values=k_values,
                use_doc_scope=args.doc_scope,
                output_dir=args.output_dir,
            )
        )
    except (RuntimeError, FileNotFoundError) as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
