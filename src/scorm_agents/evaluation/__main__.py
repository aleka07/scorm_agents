"""CLI entry point for retrieval evaluation.

Usage:
    uv run python -m scorm_agents.evaluation
    uv run python -m scorm_agents.evaluation --dataset path/to/dataset.json
    uv run python -m scorm_agents.evaluation --k 5,10,15,20
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="python -m scorm_agents.evaluation",
        description="Run retrieval quality evaluation against ChromaDB.",
    )
    parser.add_argument(
        "--dataset",
        type=Path,
        default=Path("tests/fixtures/golden_dataset.json"),
        help="Path to golden dataset JSON (default: tests/fixtures/golden_dataset.json)",
    )
    parser.add_argument(
        "--k",
        type=str,
        default="5,10,15",
        help="Comma-separated k values for @k metrics (default: 5,10,15)",
    )
    return parser.parse_args(argv)


def format_results_table(result) -> str:  # noqa: ANN001
    """Format evaluation results as a Markdown-style table."""
    lines: list[str] = []

    # Determine k labels from precision (or any metric with @k variants)
    k_labels = sorted(
        [k for k in result.aggregate.get("precision", {}).keys()],
        key=lambda x: int(x.replace("@", "")) if x.startswith("@") else 0,
    )

    # Header
    header = f"| {'Metric':<12} |" + "".join(f" {k:>8} |" for k in k_labels)
    separator = f"|{'-' * 14}|" + "".join(f"{'-' * 10}|" for _ in k_labels)
    lines.append(header)
    lines.append(separator)

    # Rows
    for metric_name in ["precision", "recall", "ndcg", "mrr"]:
        values = result.aggregate.get(metric_name, {})
        if metric_name == "mrr":
            mrr_val = values.get("@all", 0.0)
            row = f"| {metric_name:<12} |" + f" {mrr_val:>8.4f} |"
            # Pad remaining columns
            row += "".join(f" {'—':>8} |" for _ in k_labels[1:])
        else:
            row = f"| {metric_name:<12} |" + "".join(
                f" {values.get(k, 0.0):>8.4f} |" for k in k_labels
            )
        lines.append(row)

    return "\n".join(lines)


async def main(args: argparse.Namespace) -> int:
    """Run evaluation and print results."""
    from scorm_agents.config import get_settings
    from scorm_agents.evaluation.harness import EvaluationHarness

    k_values = [int(x.strip()) for x in args.k.split(",")]

    settings = get_settings()
    harness = EvaluationHarness(settings)

    # Check data availability
    count = harness.store.count()
    if count == 0:
        print("ERROR: ChromaDB is empty. Ingest documents first.", file=sys.stderr)
        return 1

    print(f"ChromaDB: {count} chunks indexed")
    print(f"Dataset:  {args.dataset}")
    print(f"k values: {k_values}")
    print()

    result = await harness.evaluate(args.dataset, k_values)

    print(format_results_table(result))
    print()
    print(f"Queries evaluated: {result.metadata.get('num_queries', '?')}")
    print(f"Dataset version:   v{result.metadata.get('dataset_version', '?')}")
    print(f"Timestamp:         {result.metadata.get('run_timestamp', '?')}")

    return 0


if __name__ == "__main__":
    args = parse_args()
    sys.exit(asyncio.run(main(args)))
