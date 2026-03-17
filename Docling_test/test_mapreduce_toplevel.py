#!/usr/bin/env python3
"""Real-data test: Map-Reduce summarizer on digital_twin_book chunks with Langfuse."""

import asyncio, json, time, sys, logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(name)s %(message)s')

from scorm_agents.ingestion.chunker import DocumentChunk
from scorm_agents.ingestion.summarizer import _group_chunks_by_heading, summarize_document
from scorm_agents.clients import create_llm
from scorm_agents.config import get_settings
from scorm_agents.tracing import get_langfuse_handler, get_trace_url

CHUNKS_FILE = Path(__file__).parent / "output_chunks" / "digital_twin_book_chunks.json"
OUTPUT_DIR = Path(__file__).parent / "output" / "summarization_test_toplevel"


async def main():
    settings = get_settings()
    handler = get_langfuse_handler(settings)
    callbacks = [handler] if handler else []
    print(f"Langfuse: {'ON' if handler else 'OFF'}")

    raw = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    print(f"Loaded {len(raw)} chunks")

    chunks = [DocumentChunk(
        text=c.get("text", ""), doc_id="digital_twin_book",
        doc_name="digital_twin_book.pdf", chunk_index=i,
        headings=c.get("headings", []),
    ) for i, c in enumerate(raw)]

    groups = _group_chunks_by_heading(chunks)
    print(f"Heading groups: {len(groups)}")

    settings.llm_enable_thinking = False
    llm = create_llm(settings, callbacks=callbacks)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    t0 = time.time()
    profile = await summarize_document(
        llm=llm, doc_id="digital_twin_book", doc_name="digital_twin_book.pdf",
        toc_entries=[], chapters=[], chunks=chunks, summaries_dir=OUTPUT_DIR,
        concurrency=settings.summarize_concurrency, callbacks=callbacks,
    )
    elapsed = time.time() - t0

    es = profile.educational_summary
    print(f"\n{'='*60}")
    print(f"RESULTS ({elapsed:.1f}s, {len(profile.heading_summaries)} heading summaries)")
    print(f"{'='*60}")
    print(f"Target audience: {es.get('target_audience')}")
    print(f"Description: {es.get('global_description')}")
    print(f"Core topics: {es.get('core_topics')}")
    print(f"Skills: {es.get('extractable_skills')}")

    result_path = OUTPUT_DIR / "real_data_test_result.json"
    result_path.write_text(json.dumps({
        "elapsed_seconds": round(elapsed, 1),
        "total_chunks": len(chunks),
        "heading_groups": len(groups),
        "heading_summaries_count": len(profile.heading_summaries),
        "educational_summary": es,
        "sample_heading_summaries": profile.heading_summaries[:5],
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nResults: {result_path}")

    if handler:
        handler.flush()
        url = get_trace_url(handler, settings)
        if url:
            print(f"Langfuse trace: {url}")

    print("DONE")


if __name__ == "__main__":
    asyncio.run(main())
