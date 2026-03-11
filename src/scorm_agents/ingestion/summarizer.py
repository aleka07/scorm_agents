"""Adaptive document summarization — single-shot for small docs, map-reduce for large."""

import asyncio
from dataclasses import dataclass

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

# Rough estimate: 1 token ≈ 4 characters for multilingual (conservative)
CHARS_PER_TOKEN = 4
MAX_CONTEXT_TOKENS = 100_000  # leave headroom from 131K limit
SINGLE_SHOT_THRESHOLD = MAX_CONTEXT_TOKENS  # ~400K chars

SUMMARY_SYSTEM_PROMPT = """You are a document analyst. Generate a comprehensive summary of the provided document.

Output format:
## Summary
[2-4 paragraph summary covering the main topics, key points, and purpose of the document]

## Table of Contents
[Hierarchical TOC extracted from the document structure, using markdown list format]

Write in the SAME LANGUAGE as the source document."""

SECTION_SUMMARY_PROMPT = """Summarize this section of a document concisely in 1-2 paragraphs.
Preserve key facts, names, numbers, and requirements.
Write in the SAME LANGUAGE as the source text."""

REDUCE_PROMPT = """You are given section summaries from a large document titled "{doc_name}".
Synthesize these into a single comprehensive document summary.

Output format:
## Summary
[2-4 paragraph summary covering the main topics, key points, and purpose of the document]

## Table of Contents
[Reconstruct hierarchical TOC from the sections, using markdown list format]

Write in the SAME LANGUAGE as the source sections."""


@dataclass
class DocumentSummary:
    """Summary and TOC for a single document."""

    doc_id: str
    doc_name: str
    summary: str
    toc: str  # table of contents as markdown
    method: str  # "single_shot" or "map_reduce"


async def summarize_document(
    llm: ChatOpenAI,
    doc_id: str,
    doc_name: str,
    full_text: str,
    sections: list[str] | None = None,
    callbacks: list | None = None,
) -> DocumentSummary:
    """Adaptively summarize a document.

    Uses single-shot for small docs, map-reduce for large docs.

    Args:
        llm: Configured ChatOpenAI instance.
        doc_id: Document identifier.
        doc_name: Original filename.
        full_text: The complete document text (for small docs).
        sections: Optional list of section texts (for map-reduce; from Docling headings).
        callbacks: Optional LangChain callbacks (e.g. Langfuse handler).
    """
    char_count = len(full_text)
    token_estimate = char_count // CHARS_PER_TOKEN

    if token_estimate <= SINGLE_SHOT_THRESHOLD:
        return await _single_shot_summary(llm, doc_id, doc_name, full_text, callbacks=callbacks)
    else:
        # Use sections if provided, otherwise split by rough chunks
        if not sections:
            sections = _split_by_size(full_text, MAX_CONTEXT_TOKENS * CHARS_PER_TOKEN // 2)
        return await _map_reduce_summary(llm, doc_id, doc_name, sections, callbacks=callbacks)


async def _single_shot_summary(
    llm: ChatOpenAI,
    doc_id: str,
    doc_name: str,
    text: str,
    callbacks: list | None = None,
) -> DocumentSummary:
    """Summarize a small document in a single LLM call."""
    messages = [
        SystemMessage(content=SUMMARY_SYSTEM_PROMPT),
        HumanMessage(content=text),
    ]
    config = {"callbacks": callbacks} if callbacks else {}
    response = await llm.ainvoke(messages, config=config)
    summary_text, toc_text = _parse_summary_response(response.content)
    return DocumentSummary(
        doc_id=doc_id,
        doc_name=doc_name,
        summary=summary_text,
        toc=toc_text,
        method="single_shot",
    )


async def _map_reduce_summary(
    llm: ChatOpenAI,
    doc_id: str,
    doc_name: str,
    sections: list[str],
    callbacks: list | None = None,
) -> DocumentSummary:
    """Summarize a large document via map-reduce: parallel section summaries then merge."""
    config = {"callbacks": callbacks} if callbacks else {}
    # Map: summarize each section in parallel
    tasks = [
        llm.ainvoke(
            [
                SystemMessage(content=SECTION_SUMMARY_PROMPT),
                HumanMessage(content=section),
            ],
            config=config,
        )
        for section in sections
    ]
    section_summaries = await asyncio.gather(*tasks)

    # Reduce: merge section summaries
    combined = "\n\n---\n\n".join(
        f"### Section {i + 1}\n{resp.content}" for i, resp in enumerate(section_summaries)
    )

    reduce_messages = [
        SystemMessage(content=REDUCE_PROMPT.format(doc_name=doc_name)),
        HumanMessage(content=combined),
    ]
    final = await llm.ainvoke(reduce_messages, config=config)
    summary_text, toc_text = _parse_summary_response(final.content)

    return DocumentSummary(
        doc_id=doc_id,
        doc_name=doc_name,
        summary=summary_text,
        toc=toc_text,
        method="map_reduce",
    )


def _parse_summary_response(content: str) -> tuple[str, str]:
    """Parse LLM response into (summary, toc) parts."""
    parts = content.split("## Table of Contents")
    summary = parts[0].replace("## Summary", "").strip()
    toc = parts[1].strip() if len(parts) > 1 else ""
    return summary, toc


def _split_by_size(text: str, max_chars: int) -> list[str]:
    """Split text into roughly equal sections by character count."""
    sections = []
    for i in range(0, len(text), max_chars):
        sections.append(text[i : i + max_chars])
    return sections
