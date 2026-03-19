"""Generate golden dataset queries from ChromaDB chunks using LLM.

Samples chunks from ChromaDB (stratified by document and heading), sends them
to the LLM to generate natural-language search queries, and outputs a draft
JSON file for human review.

Usage:
    uv run python scripts/generate_golden_queries.py --chunks-per-doc 30
    uv run python scripts/generate_golden_queries.py --chunks-per-doc 3 --output /tmp/test.json
    uv run python scripts/generate_golden_queries.py --doc-id digital_twin_book --chunks-per-doc 10
"""

from __future__ import annotations

import argparse
import asyncio
import json
import random
import sys
from collections import defaultdict
from datetime import datetime, timezone

from langchain_openai import ChatOpenAI

from scorm_agents.config import get_settings
from scorm_agents.ingestion.store import VectorStore

# Maximum parallel LLM calls
MAX_CONCURRENCY = 5

QUERY_GENERATION_PROMPT = """\
You are a search query generator for an educational document retrieval system.

Given a text chunk from a document, generate 1-2 natural-language search queries
that a real student or professional would use to find this information.

Rules:
- Write queries in the SAME LANGUAGE as the chunk text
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
--- END CHUNK TEXT ---

Respond ONLY with valid JSON (no markdown fences, no extra text):
{{
  "queries": [
    {{
      "query": "the search query text",
      "difficulty": "easy|medium|hard",
      "category": "definition|procedure|comparison|factual"
    }}
  ]
}}
"""


def _parse_headings(meta: dict) -> list[str]:
    """Parse headings from chunk metadata."""
    raw = meta.get("headings", "[]")
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return [raw] if raw else []
    return raw if raw else []


def _stratified_sample(
    ids: list[str],
    metadatas: list[dict],
    documents: list[str],
    n: int,
) -> list[tuple[str, dict, str]]:
    """Sample chunks stratified by heading group."""
    # Group by top-level heading
    groups: dict[str, list[int]] = defaultdict(list)
    for i, meta in enumerate(metadatas):
        headings = _parse_headings(meta)
        key = headings[0] if headings else "(no heading)"
        groups[key].append(i)

    # Sample proportionally from each group
    result_indices: list[int] = []
    group_keys = sorted(groups.keys())
    total = sum(len(v) for v in groups.values())

    for key in group_keys:
        indices = groups[key]
        # Proportional allocation, at least 1
        alloc = max(1, round(n * len(indices) / total))
        sampled = random.sample(indices, min(alloc, len(indices)))
        result_indices.extend(sampled)

    # Trim to exactly n if overallocated
    if len(result_indices) > n:
        result_indices = sorted(random.sample(result_indices, n))

    return [(ids[i], metadatas[i], documents[i]) for i in sorted(result_indices)]


async def _generate_for_chunk(
    llm: ChatOpenAI,
    chunk_id: str,
    doc_id: str,
    headings: list[str],
    chunk_text: str,
    semaphore: asyncio.Semaphore,
) -> list[dict]:
    """Generate queries for a single chunk via LLM."""
    prompt = QUERY_GENERATION_PROMPT.format(
        chunk_id=chunk_id,
        doc_id=doc_id,
        headings=" > ".join(headings) if headings else "(none)",
        chunk_text=chunk_text[:1500],  # Limit token usage
    )

    async with semaphore:
        try:
            response = await llm.ainvoke(prompt)
            content = response.content.strip()
            # Strip markdown fences if present
            if content.startswith("```"):
                content = content.split("\n", 1)[1] if "\n" in content else content
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()
            parsed = json.loads(content)
            queries = parsed.get("queries", [])
            return [
                {
                    "query": q["query"],
                    "relevant_chunk_ids": [chunk_id],
                    "doc_scope": doc_id,
                    "difficulty": q.get("difficulty", "medium"),
                    "category": q.get("category", "factual"),
                }
                for q in queries
                if "query" in q
            ]
        except (json.JSONDecodeError, KeyError, Exception) as e:
            print(f"  ⚠ Failed for {chunk_id}: {e}", file=sys.stderr)
            return []


async def generate_queries(
    store: VectorStore,
    llm: ChatOpenAI,
    chunks_per_doc: int,
    doc_id_filter: str | None,
) -> list[dict]:
    """Generate golden queries across all documents."""
    doc_ids = store.get_document_ids()
    if doc_id_filter:
        doc_ids = [d for d in doc_ids if d == doc_id_filter]
        if not doc_ids:
            print(f"❌ Document '{doc_id_filter}' not found in ChromaDB")
            sys.exit(1)

    all_queries: list[dict] = []
    semaphore = asyncio.Semaphore(MAX_CONCURRENCY)
    query_counter = 0

    for doc_id in doc_ids:
        print(f"\n📄 Processing: {doc_id}")

        # Fetch all chunks for this document
        results = store.collection.get(
            where={"doc_id": doc_id},
            include=["documents", "metadatas"],
        )

        ids = results["ids"]
        metadatas = results["metadatas"]
        documents = results["documents"]

        print(f"   Total chunks: {len(ids)}, sampling {min(chunks_per_doc, len(ids))}")

        # Stratified sample
        sampled = _stratified_sample(ids, metadatas, documents, chunks_per_doc)
        print(f"   Sampled: {len(sampled)} chunks")

        # Generate queries in parallel
        tasks = []
        for chunk_id, meta, text in sampled:
            headings = _parse_headings(meta)
            tasks.append(
                _generate_for_chunk(llm, chunk_id, doc_id, headings, text, semaphore)
            )

        results_list = await asyncio.gather(*tasks)

        for chunk_queries in results_list:
            for q in chunk_queries:
                query_counter += 1
                q["query_id"] = f"q{query_counter:03d}"
                all_queries.append(q)

        print(f"   Generated: {sum(len(r) for r in results_list)} queries")

    return all_queries


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate golden dataset queries from ChromaDB chunks via LLM",
    )
    parser.add_argument(
        "--chunks-per-doc",
        type=int,
        default=30,
        help="Number of chunks to sample per document (default: 30)",
    )
    parser.add_argument(
        "--output",
        default="tests/fixtures/golden_dataset_draft.json",
        help="Output path for draft JSON (default: tests/fixtures/golden_dataset_draft.json)",
    )
    parser.add_argument(
        "--doc-id",
        help="Optional: only process this document",
    )
    args = parser.parse_args()

    settings = get_settings()
    store = VectorStore(settings)

    if store.count() == 0:
        print("❌ ChromaDB is empty. Run ingestion first.")
        sys.exit(1)

    # Create LLM client (using existing settings)
    llm = ChatOpenAI(
        model=settings.llm_model,
        base_url=settings.llm_base_url,
        api_key=settings.llm_api_key,
        temperature=0.7,  # Slightly higher for query diversity
        max_tokens=512,   # Short outputs only
        request_timeout=settings.llm_timeout,
        max_retries=3,
        extra_body={
            "chat_template_kwargs": {
                "enable_thinking": False,
            }
        },
    )

    print(f"🔧 LLM: {settings.llm_model}")
    print(f"🔧 Chunks per doc: {args.chunks_per_doc}")
    print(f"🔧 Output: {args.output}")

    queries = asyncio.run(
        generate_queries(store, llm, args.chunks_per_doc, args.doc_id)
    )

    # Build output
    dataset = {
        "version": "1.0",
        "created_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "description": "LLM-generated draft golden dataset for retrieval evaluation (needs human review)",
        "documents": store.get_document_ids(),
        "queries": queries,
    }

    with open(args.output, "w", encoding="utf-8") as f:
        json.dump(dataset, f, ensure_ascii=False, indent=2)

    print(f"\n✅ Generated {len(queries)} queries → {args.output}")
    print(f"   Next: review the draft and copy to tests/fixtures/golden_dataset.json")


if __name__ == "__main__":
    main()
