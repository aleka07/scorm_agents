"""Golden dataset generation and validation.

Generates evaluation queries from ChromaDB chunks via LLM, and validates
dataset integrity (chunk ID existence, required fields, duplicates).

CLI usage:
    uv run python -m scorm_agents.evaluation.golden generate
    uv run python -m scorm_agents.evaluation.golden validate
    uv run python -m scorm_agents.evaluation.golden validate --file path/to/dataset.json
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

from langchain_openai import ChatOpenAI

from scorm_agents.config import Settings, get_settings
from scorm_agents.evaluation.harness import DEFAULT_DATASET
from scorm_agents.ingestion.store import VectorStore

# ─── Constants ────────────────────────────────────────────────────────

REQUIRED_FIELDS = ["query_id", "query", "relevant_chunk_ids"]
VALID_DIFFICULTIES = {"easy", "medium", "hard"}
VALID_CATEGORIES = {"definition", "procedure", "comparison", "factual"}

GENERATION_PROMPT = """\
You are creating evaluation queries for an information retrieval system.
Given a text chunk from a document, generate 1 search query that a real
person would type to find this information.

Rules:
- Make queries natural (how a real person would search)
- Avoid trivial queries (don't just repeat the heading or title)
- Avoid copying phrases verbatim from the chunk
- Each query should be answerable by the given chunk
- Classify difficulty: easy (single fact), medium (requires understanding), hard (synthesis/comparison)
- Classify category: definition, procedure, comparison, factual

Chunk ID: {chunk_id}
Document: {doc_id}
Headings: {headings}

--- CHUNK TEXT ---
{chunk_text}
--- END ---

Respond ONLY with valid JSON (no markdown fences, no extra text):
{{
  "queries": [
    {{
      "query": "the search query text",
      "difficulty": "easy|medium|hard",
      "category": "definition|procedure|comparison|factual"
    }}
  ]
}}"""


# ─── Generation ───────────────────────────────────────────────────────


def _parse_headings(meta: dict) -> list[str]:
    """Parse headings from chunk metadata."""
    raw = meta.get("headings", "[]")
    try:
        return json.loads(raw) if isinstance(raw, str) else raw
    except (json.JSONDecodeError, TypeError):
        return []


def _stratified_sample(
    ids: list[str],
    metadatas: list[dict],
    documents: list[str],
    n: int,
) -> list[tuple[str, dict, str]]:
    """Sample chunks stratified by heading group."""
    groups: dict[str, list[int]] = defaultdict(list)
    for idx, meta in enumerate(metadatas):
        headings = _parse_headings(meta)
        key = headings[0] if headings else "__no_heading__"
        groups[key].append(idx)

    selected: list[int] = []
    group_list = list(groups.values())
    random.shuffle(group_list)

    while len(selected) < n and group_list:
        for group in group_list:
            if len(selected) >= n:
                break
            if group:
                idx = group.pop(random.randrange(len(group)))
                selected.append(idx)
        group_list = [g for g in group_list if g]

    return [(ids[i], metadatas[i], documents[i]) for i in selected]


async def _generate_for_chunk(
    llm: ChatOpenAI,
    chunk_id: str,
    doc_id: str,
    headings: list[str],
    chunk_text: str,
    semaphore: asyncio.Semaphore,
) -> list[dict]:
    """Generate queries for a single chunk via LLM."""
    prompt = GENERATION_PROMPT.format(
        chunk_id=chunk_id,
        doc_id=doc_id,
        headings=" > ".join(headings) if headings else "(no headings)",
        chunk_text=chunk_text[:3000],  # Truncate long chunks
    )

    async with semaphore:
        try:
            response = await llm.ainvoke(prompt)
            content = response.content.strip()

            # Strip markdown fences if present
            if content.startswith("```"):
                content = content.split("\n", 1)[-1]
            if content.endswith("```"):
                content = content.rsplit("```", 1)[0]

            data = json.loads(content)
            queries = data.get("queries", [])

            results = []
            for q in queries:
                results.append({
                    "query": q["query"],
                    "relevant_chunk_ids": [chunk_id],
                    "doc_scope": doc_id,
                    "difficulty": q.get("difficulty", "medium"),
                    "category": q.get("category", "factual"),
                })
            return results
        except Exception as exc:
            print(f"  ⚠ Failed for {chunk_id}: {exc}", file=sys.stderr)
            return []


async def generate_queries(
    store: VectorStore,
    llm: ChatOpenAI,
    chunks_per_doc: int = 50,
    doc_id_filter: str | None = None,
    concurrency: int = 5,
) -> list[dict]:
    """Generate golden queries across all documents.

    Args:
        store: ChromaDB vector store.
        llm: LLM for query generation.
        chunks_per_doc: Number of chunks to sample per document.
        doc_id_filter: Optional document ID to filter for.
        concurrency: Max parallel LLM calls.

    Returns:
        List of query entries for golden dataset.
    """
    # Get all chunks grouped by document
    all_data = store.collection.get(include=["metadatas", "documents"])
    ids = all_data["ids"]
    metadatas = all_data["metadatas"]
    documents = all_data["documents"]

    # Group by doc_id
    by_doc: dict[str, tuple[list[str], list[dict], list[str]]] = defaultdict(
        lambda: ([], [], [])
    )
    for i, (cid, meta, doc) in enumerate(zip(ids, metadatas, documents)):
        doc_id = (meta or {}).get("doc_id", "unknown")
        if doc_id_filter and doc_id != doc_id_filter:
            continue
        by_doc[doc_id][0].append(cid)
        by_doc[doc_id][1].append(meta or {})
        by_doc[doc_id][2].append(doc or "")

    all_queries: list[dict] = []
    semaphore = asyncio.Semaphore(concurrency)
    query_counter = 0

    for doc_id, (doc_ids, doc_metas, doc_texts) in sorted(by_doc.items()):
        print(f"Processing {doc_id} ({len(doc_ids)} chunks, sampling {chunks_per_doc})...")
        sampled = _stratified_sample(doc_ids, doc_metas, doc_texts, chunks_per_doc)

        tasks = []
        for chunk_id, meta, text in sampled:
            headings = _parse_headings(meta)
            tasks.append(
                _generate_for_chunk(llm, chunk_id, doc_id, headings, text, semaphore)
            )

        results = await asyncio.gather(*tasks)
        for chunk_queries in results:
            for q in chunk_queries:
                query_counter += 1
                q["query_id"] = f"q{query_counter:03d}"
                all_queries.append(q)

    return all_queries


# ─── Validation ───────────────────────────────────────────────────────


def validate_dataset(dataset_path: str | Path, store: VectorStore) -> bool:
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

    for i, q in enumerate(queries):
        prefix = f"Query [{i}]"

        # Required fields
        for field_name in REQUIRED_FIELDS:
            if field_name not in q or not q[field_name]:
                errors.append(f"{prefix}: missing required field '{field_name}'")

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

        # Validate difficulty / category
        difficulty = q.get("difficulty", "")
        if difficulty and difficulty not in VALID_DIFFICULTIES:
            warnings.append(f"{prefix} ({qid}): unknown difficulty '{difficulty}'")

        category = q.get("category", "")
        if category and category not in VALID_CATEGORIES:
            warnings.append(f"{prefix} ({qid}): unknown category '{category}'")

    # Report
    print("═══════════════════════════════════════════════")
    print("  Golden Dataset Validation Report")
    print("═══════════════════════════════════════════════\n")
    print(f"  File: {dataset_path}")
    print(f"  Total queries: {len(queries)}")

    by_doc = Counter(q.get("doc_scope", "unknown") for q in queries)
    by_diff = Counter(q.get("difficulty", "unknown") for q in queries)
    avg_chunks = sum(
        len(q.get("relevant_chunk_ids", [])) for q in queries
    ) / max(len(queries), 1)

    print("\n  By document:")
    for k, v in sorted(by_doc.items()):
        print(f"    • {k}: {v}")
    print(f"\n  By difficulty:")
    for k, v in sorted(by_diff.items()):
        print(f"    • {k}: {v}")
    print(f"\n  Avg relevant chunks/query: {avg_chunks:.1f}")

    if warnings:
        print(f"\n  ⚠ Warnings ({len(warnings)}):")
        for w in warnings[:10]:
            print(f"    {w}")

    if errors:
        print(f"\n  ❌ Errors ({len(errors)}):")
        for e in errors[:20]:
            print(f"    {e}")
        if len(errors) > 20:
            print(f"    ... and {len(errors) - 20} more")
        print("\n  VERDICT: FAIL")
        return False

    print("\n  ✅ VERDICT: PASS")
    return True


# ─── CLI ──────────────────────────────────────────────────────────────


def main() -> None:
    """CLI entry point for golden dataset management."""
    parser = argparse.ArgumentParser(
        prog="python -m scorm_agents.evaluation.golden",
        description="Golden dataset generation and validation.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    # Validate subcommand
    validate_parser = subparsers.add_parser("validate", help="Validate golden dataset")
    validate_parser.add_argument(
        "--file",
        type=str,
        default=str(DEFAULT_DATASET),
        help="Path to golden dataset JSON",
    )

    # Generate subcommand
    gen_parser = subparsers.add_parser("generate", help="Generate golden queries")
    gen_parser.add_argument(
        "--chunks-per-doc", type=int, default=50,
        help="Chunks to sample per document (default: 50)",
    )
    gen_parser.add_argument(
        "--doc-id", type=str, default=None,
        help="Filter to specific document",
    )
    gen_parser.add_argument(
        "--output", type=str, default=str(DEFAULT_DATASET),
        help="Output path for generated dataset",
    )
    gen_parser.add_argument(
        "--concurrency", type=int, default=5,
        help="Max parallel LLM calls (default: 5)",
    )

    args = parser.parse_args()
    settings = get_settings()
    store = VectorStore(settings)

    if store.count() == 0:
        print("❌ ChromaDB is empty. Run ingestion first.", file=sys.stderr)
        sys.exit(1)

    if args.command == "validate":
        ok = validate_dataset(args.file, store)
        sys.exit(0 if ok else 1)

    elif args.command == "generate":
        llm = ChatOpenAI(
            base_url=settings.llm_base_url,
            model=settings.llm_model,
            api_key=settings.llm_api_key,
            temperature=0.7,
        )
        queries = asyncio.run(
            generate_queries(
                store, llm,
                chunks_per_doc=args.chunks_per_doc,
                doc_id_filter=args.doc_id,
                concurrency=args.concurrency,
            )
        )

        # Build dataset
        doc_ids = sorted({q.get("doc_scope", "unknown") for q in queries})
        dataset = {
            "version": "2.0",
            "created_at": __import__("datetime").date.today().isoformat(),
            "description": f"Golden dataset ({len(queries)} queries)",
            "documents": doc_ids,
            "queries": queries,
        }

        output_path = Path(args.output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            json.dumps(dataset, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print(f"\n✅ Generated {len(queries)} queries → {output_path}")


if __name__ == "__main__":
    main()
