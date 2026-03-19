"""Inspect ChromaDB chunks for golden dataset annotation.

CLI tool to browse chunk content and metadata, helping human reviewers
identify relevant chunks for the golden dataset.

Usage:
    uv run python scripts/inspect_chunks.py --doc-id digital_twin_book --sample 5
    uv run python scripts/inspect_chunks.py --heading-filter "Глава 1"
    uv run python scripts/inspect_chunks.py --list-docs
"""

from __future__ import annotations

import argparse
import json
import random
import sys

from scorm_agents.config import get_settings
from scorm_agents.ingestion.store import VectorStore


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Inspect ChromaDB chunks for golden dataset annotation",
    )
    parser.add_argument(
        "--doc-id",
        help="Filter chunks by document ID (e.g. 'digital_twin_book')",
    )
    parser.add_argument(
        "--sample",
        type=int,
        default=20,
        help="Number of random chunks to show (default: 20)",
    )
    parser.add_argument(
        "--heading-filter",
        help="Filter chunks by heading substring (case-insensitive)",
    )
    parser.add_argument(
        "--list-docs",
        action="store_true",
        help="List all document IDs and exit",
    )
    args = parser.parse_args()

    settings = get_settings()
    store = VectorStore(settings)

    total = store.count()
    if total == 0:
        print("❌ ChromaDB is empty. Run ingestion first.")
        sys.exit(1)

    # List documents mode
    if args.list_docs:
        doc_ids = store.get_document_ids()
        print(f"Documents in ChromaDB ({total} total chunks):\n")
        for doc_id in doc_ids:
            # Count chunks per document
            results = store.collection.get(
                where={"doc_id": doc_id},
                include=[],
            )
            count = len(results["ids"])
            print(f"  • {doc_id} — {count} chunks")
        return

    # Fetch chunks
    where_filter = {"doc_id": args.doc_id} if args.doc_id else None
    results = store.collection.get(
        where=where_filter,
        include=["documents", "metadatas"],
    )

    ids = results["ids"]
    documents = results["documents"]
    metadatas = results["metadatas"]

    if not ids:
        msg = f"No chunks found"
        if args.doc_id:
            msg += f" for doc_id='{args.doc_id}'"
        print(f"❌ {msg}")
        sys.exit(1)

    # Apply heading filter
    if args.heading_filter:
        needle = args.heading_filter.lower()
        filtered = []
        for i, meta in enumerate(metadatas):
            headings = meta.get("headings", "[]")
            if isinstance(headings, str):
                headings_text = headings.lower()
            else:
                headings_text = str(headings).lower()
            if needle in headings_text:
                filtered.append(i)
        if not filtered:
            print(f"❌ No chunks matching heading filter '{args.heading_filter}'")
            sys.exit(1)
        ids = [ids[i] for i in filtered]
        documents = [documents[i] for i in filtered]
        metadatas = [metadatas[i] for i in filtered]

    # Sample
    n = min(args.sample, len(ids))
    indices = sorted(random.sample(range(len(ids)), n))

    doc_label = f" (doc: {args.doc_id})" if args.doc_id else ""
    heading_label = f" (heading: '{args.heading_filter}')" if args.heading_filter else ""
    print(f"Showing {n}/{len(ids)} chunks{doc_label}{heading_label}\n")
    print("=" * 72)

    for idx in indices:
        chunk_id = ids[idx]
        text = documents[idx] or ""
        meta = metadatas[idx]

        # Parse headings
        headings_raw = meta.get("headings", "[]")
        if isinstance(headings_raw, str):
            try:
                headings = json.loads(headings_raw)
            except json.JSONDecodeError:
                headings = [headings_raw]
        else:
            headings = headings_raw if headings_raw else []

        heading_str = " > ".join(headings) if headings else "(no headings)"
        preview = text[:200].replace("\n", " ").strip()
        if len(text) > 200:
            preview += "..."

        print(f"\n  ID:       {chunk_id}")
        print(f"  Doc:      {meta.get('doc_id', '?')}")
        print(f"  Index:    {meta.get('chunk_index', '?')}")
        print(f"  Headings: {heading_str}")
        print(f"  Text:     {preview}")
        print(f"  Length:   {len(text)} chars")
        print("-" * 72)


if __name__ == "__main__":
    main()
