"""Baseline retrieval metrics runner.

Runs EvaluationHarness against the current RAG pipeline,
captures configuration snapshot, and persists results as
Markdown and JSON reports.

Usage:
    uv run python scripts/run_baseline.py
    uv run python scripts/run_baseline.py --dataset path/to/dataset.json
    uv run python scripts/run_baseline.py --k 5,10,15,20
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

# Ensure project root is importable when running as script
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from scorm_agents.config import Settings, get_settings  # noqa: E402
from scorm_agents.evaluation.__main__ import format_results_table  # noqa: E402
from scorm_agents.evaluation.harness import (  # noqa: E402
    EvaluationHarness,
    EvaluationResult,
)
from scorm_agents.ingestion.embedder import embed_query  # noqa: E402


# ---------------------------------------------------------------------------
# Report generation (pure functions — no I/O)
# ---------------------------------------------------------------------------


def build_config_snapshot(settings: Settings) -> dict[str, str | int | float | bool]:
    """Extract pipeline configuration relevant to retrieval."""
    return {
        "embedding_base_url": settings.embedding_base_url,
        "embedding_model": settings.embedding_model,
        "chroma_persist_dir": settings.chroma_persist_dir,
        "retrieval_n_results": settings.retrieval_n_results,
        "retrieval_similarity_threshold": settings.retrieval_similarity_threshold,
        "reranker_enabled": settings.reranker_enabled,
        "reranker_model": settings.reranker_model if settings.reranker_enabled else "N/A",
        "chunk_max_tokens": settings.chunk_max_tokens,
    }


def generate_markdown_report(
    result: EvaluationResult,
    config_snapshot: dict,
) -> str:
    """Generate a human-readable Markdown baseline report."""
    lines: list[str] = []

    lines.append("# Baseline Retrieval Metrics")
    lines.append("")
    lines.append("## Pipeline Configuration")
    lines.append("")
    lines.append("| Parameter | Value |")
    lines.append("|-----------|-------|")
    for key, value in config_snapshot.items():
        lines.append(f"| `{key}` | `{value}` |")
    lines.append("")

    lines.append("## Aggregate Results")
    lines.append("")
    lines.append(format_results_table(result))
    lines.append("")

    lines.append("## Note")
    lines.append("")
    lines.append(
        "> The evaluation harness retrieves the top-k chunks by cosine similarity "
        "**without** applying the production similarity threshold filter "
        f"(`{config_snapshot.get('retrieval_similarity_threshold', 'N/A')}`). "
        "This measures raw retrieval quality independent of threshold tuning."
    )
    lines.append("")

    # Footer
    meta = result.metadata
    lines.append("---")
    lines.append("")
    lines.append(f"- **Timestamp**: {meta.get('run_timestamp', 'N/A')}")
    lines.append(f"- **Dataset version**: v{meta.get('dataset_version', 'N/A')}")
    lines.append(f"- **Queries evaluated**: {meta.get('num_queries', 'N/A')}")
    lines.append(f"- **k values**: {meta.get('k_values', 'N/A')}")
    lines.append("")

    return "\n".join(lines)


def generate_json_report(
    result: EvaluationResult,
    config_snapshot: dict,
) -> dict:
    """Generate a JSON-serializable report dict."""
    per_query = []
    for qr in result.per_query:
        per_query.append(
            {
                "query_id": qr.query_id,
                "query": qr.query,
                "retrieved_ids": qr.retrieved_ids,
                "relevant_ids": qr.relevant_ids,
                "metrics": qr.metrics,
            }
        )

    return {
        "metadata": {
            "run_timestamp": result.metadata.get("run_timestamp"),
            "pipeline_config": config_snapshot,
            "dataset_version": result.metadata.get("dataset_version"),
            "num_queries": result.metadata.get("num_queries"),
            "k_values": result.metadata.get("k_values"),
        },
        "aggregate": result.aggregate,
        "per_query": per_query,
    }


# ---------------------------------------------------------------------------
# Pre-flight checks
# ---------------------------------------------------------------------------


async def preflight(settings: Settings, harness: EvaluationHarness, dataset_path: Path) -> bool:
    """Run pre-flight checks. Returns True if all pass."""
    ok = True

    # 1. Dataset exists
    if not dataset_path.exists():
        print(f"FAIL: Golden dataset not found at {dataset_path}", file=sys.stderr)
        ok = False

    # 2. ChromaDB has data
    count = harness.store.count()
    if count == 0:
        print("FAIL: ChromaDB is empty — ingest documents first.", file=sys.stderr)
        ok = False
    else:
        print(f"  ✓ ChromaDB: {count} chunks indexed")

    # 3. Embedding service connectivity
    try:
        from scorm_agents.clients.embeddings import create_embeddings

        client = create_embeddings(settings)
        _embedding = await embed_query(client, "connectivity test")
        print(f"  ✓ Embedding service: {settings.embedding_base_url}")
    except Exception as e:
        print(f"FAIL: Embedding service unreachable: {e}", file=sys.stderr)
        ok = False

    return ok


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        prog="run_baseline",
        description="Run baseline retrieval evaluation and generate reports.",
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


async def run(args: argparse.Namespace) -> int:
    """Main async entry point."""
    settings = get_settings()
    harness = EvaluationHarness(settings)
    k_values = [int(x.strip()) for x in args.k.split(",")]

    # --- Pre-flight ---
    print("Pre-flight checks:")
    if not await preflight(settings, harness, args.dataset):
        return 1
    print()

    # --- Evaluate ---
    print(f"Running evaluation (k={k_values}) ...")
    result = await harness.evaluate(args.dataset, k_values)
    print("Done.\n")

    # --- Reports ---
    config_snapshot = build_config_snapshot(settings)

    # Markdown
    md_report = generate_markdown_report(result, config_snapshot)
    md_path = Path(".gsd/phases/3/baseline_report.md")
    md_path.parent.mkdir(parents=True, exist_ok=True)
    md_path.write_text(md_report, encoding="utf-8")

    # JSON
    json_report = generate_json_report(result, config_snapshot)
    json_dir = Path("reports")
    json_dir.mkdir(exist_ok=True)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    json_path = json_dir / f"baseline_{ts}.json"
    json_path.write_text(json.dumps(json_report, indent=2, ensure_ascii=False), encoding="utf-8")

    # --- Summary ---
    print(format_results_table(result))
    print()
    print(f"Queries evaluated: {result.metadata.get('num_queries', '?')}")
    print(f"Dataset version:   v{result.metadata.get('dataset_version', '?')}")
    print()
    print(f"Reports written:")
    print(f"  📄 {md_path}")
    print(f"  📊 {json_path}")

    return 0


def main() -> None:
    """CLI entry point."""
    args = parse_args()
    sys.exit(asyncio.run(run(args)))


if __name__ == "__main__":
    main()
