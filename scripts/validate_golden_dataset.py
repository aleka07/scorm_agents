"""Validate the golden dataset for integrity and consistency.

Checks that all chunk IDs exist in ChromaDB, validates required fields,
detects duplicates, and reports statistics.

Usage:
    uv run python scripts/validate_golden_dataset.py
    uv run python scripts/validate_golden_dataset.py --file tests/fixtures/golden_dataset_draft.json
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter

from scorm_agents.config import get_settings
from scorm_agents.ingestion.store import VectorStore


REQUIRED_FIELDS = ["query_id", "query", "relevant_chunk_ids"]
VALID_DIFFICULTIES = {"easy", "medium", "hard"}
VALID_CATEGORIES = {"definition", "procedure", "comparison", "factual"}


def validate(dataset_path: str, store: VectorStore) -> bool:
    """Validate the golden dataset. Returns True if valid."""
    with open(dataset_path, encoding="utf-8") as f:
        data = json.load(f)

    queries = data.get("queries", [])
    if not queries:
        print("❌ No queries found in dataset")
        return False

    errors: list[str] = []
    warnings: list[str] = []

    # Get all chunk IDs from ChromaDB
    all_chunks = store.collection.get(include=[])
    valid_chunk_ids = set(all_chunks["ids"])

    # Track seen query IDs for dedup
    seen_ids: set[str] = set()

    # Per-query validation
    for i, q in enumerate(queries):
        prefix = f"Query [{i}]"

        # Required fields
        for field in REQUIRED_FIELDS:
            if field not in q or not q[field]:
                errors.append(f"{prefix}: missing required field '{field}'")

        # Duplicate query_id
        qid = q.get("query_id", "")
        if qid:
            if qid in seen_ids:
                errors.append(f"{prefix}: duplicate query_id '{qid}'")
            seen_ids.add(qid)

        # Validate chunk IDs exist in ChromaDB
        chunk_ids = q.get("relevant_chunk_ids", [])
        if not isinstance(chunk_ids, list) or len(chunk_ids) == 0:
            errors.append(f"{prefix} ({qid}): relevant_chunk_ids must be non-empty list")
        else:
            for cid in chunk_ids:
                if cid not in valid_chunk_ids:
                    errors.append(f"{prefix} ({qid}): chunk '{cid}' NOT found in ChromaDB")

        # Validate difficulty
        difficulty = q.get("difficulty", "")
        if difficulty and difficulty not in VALID_DIFFICULTIES:
            warnings.append(f"{prefix} ({qid}): unknown difficulty '{difficulty}'")

        # Validate category
        category = q.get("category", "")
        if category and category not in VALID_CATEGORIES:
            warnings.append(f"{prefix} ({qid}): unknown category '{category}'")

    # Report
    print(f"═══════════════════════════════════════════════")
    print(f"  Golden Dataset Validation Report")
    print(f"═══════════════════════════════════════════════\n")
    print(f"  File: {dataset_path}")
    print(f"  Total queries: {len(queries)}")

    # Statistics
    by_doc = Counter(q.get("doc_scope", "unknown") for q in queries)
    by_diff = Counter(q.get("difficulty", "unknown") for q in queries)
    by_cat = Counter(q.get("category", "unknown") for q in queries)
    avg_chunks = sum(len(q.get("relevant_chunk_ids", [])) for q in queries) / max(len(queries), 1)

    print(f"\n  By document:")
    for k, v in sorted(by_doc.items()):
        print(f"    • {k}: {v}")

    print(f"\n  By difficulty:")
    for k, v in sorted(by_diff.items()):
        print(f"    • {k}: {v}")

    print(f"\n  By category:")
    for k, v in sorted(by_cat.items()):
        print(f"    • {k}: {v}")

    print(f"\n  Avg relevant chunks/query: {avg_chunks:.1f}")

    if warnings:
        print(f"\n  ⚠ Warnings ({len(warnings)}):")
        for w in warnings:
            print(f"    {w}")

    if errors:
        print(f"\n  ❌ Errors ({len(errors)}):")
        for e in errors[:20]:  # Cap at 20
            print(f"    {e}")
        if len(errors) > 20:
            print(f"    ... and {len(errors) - 20} more")
        print(f"\n  VERDICT: FAIL")
        return False

    print(f"\n  ✅ VERDICT: PASS")
    return True


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Validate golden dataset integrity",
    )
    parser.add_argument(
        "--file",
        default="tests/fixtures/golden_dataset.json",
        help="Path to golden dataset JSON (default: tests/fixtures/golden_dataset.json)",
    )
    args = parser.parse_args()

    settings = get_settings()
    store = VectorStore(settings)

    if store.count() == 0:
        print("❌ ChromaDB is empty. Run ingestion first.")
        sys.exit(1)

    ok = validate(args.file, store)
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
