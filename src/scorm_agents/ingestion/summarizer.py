"""Educational profile extraction — Hybrid B+C single-shot summarization (ADR-049).

Single-shot approach:
1. Format TOC + extract chapter intros
2. Build user prompt with document structure
3. Single LLM call → educational profile JSON

Map-Reduce functions kept as dead code for potential re-enablement.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from scorm_agents.ingestion.chapter_extractor import Chapter, TocEntry
from scorm_agents.ingestion.chunker import DocumentChunk
from scorm_agents.translations import get_language_name

logger = logging.getLogger(__name__)

# Max chars for chapter intros — include whole chunks up to this limit
CHAPTER_INTRO_MAX_CHARS = 2000

# Headings to skip during grouping (bibliography, references, ToC)
SKIP_HEADINGS: set[str] = {
    "список источников",
    "библиография",
    "используемые источники",
    "references",
    "bibliography",
    "содержание",
    "table of contents",
}

# ---------------------------------------------------------------------------
# Prompts
# ---------------------------------------------------------------------------

MAP_SYSTEM_PROMPT_TEMPLATE = """\
You are an educational content analyst. You are given text from one document section.

Analyze the text and output a JSON object with these fields:
- "key_topics": list of 5-15 key section topics
- "definitions": list of objects {"term": "...", "definition": "..."} with definitions from the text
- "key_facts": list of 3-10 key facts, formulas, or statements
- "summary": short section summary (2-4 sentences)

Write the analysis in **{language}** language ({lang_name}). If the source text is in a different language, translate the analysis to the target language.
Output ONLY the JSON object — no explanations, no code fences.\
"""

REDUCE_SYSTEM_PROMPT_TEMPLATE = """\
You are an educational content analyst. You are given summaries for each document section.

Synthesize the overall educational profile of the document. Output a JSON object:
- "target_audience": who the document is written for
- "global_description": document description (2-3 sentences)
- "core_topics": list of 5-15 central topics across the document
- "extractable_skills": list of 5-15 concrete skills/knowledge items
- "key_terms_glossary": list of objects {"term": "...", "definition": "..."} as a combined glossary

Write the profile in **{language}** language ({lang_name}). If the source summaries are in a different language, translate to the target language.
Output ONLY the JSON object — no explanations, no code fences.\
"""

# Old prompt kept for potential fallback
EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE = """\
You are an educational content analyst. Your task is to analyze a document's \
table of contents and chapter introductions to produce a structured educational profile.

Analyze the provided document structure and chapter previews. Output a JSON object with these fields:

- "target_audience": Who this document is written for (e.g., "university students", "professional engineers")
- "global_description": 2-3 sentence description of the overall document content and purpose
- "core_topics": List of main topics covered in the document (5-15 items)
- "extractable_skills": List of concrete skills or knowledge items a learner can extract (5-15 items)

Write the summary in **{language}** language ({lang_name}). If the source document is in a different language, translate and summarize in the target language.

Output ONLY the JSON object — no explanation, no code fences, just raw JSON."""


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class HeadingSummary:
    """Summary of a single heading group (Map phase output)."""

    heading: str
    chunk_count: int
    key_topics: list[str] = field(default_factory=list)
    definitions: list[dict[str, str]] = field(default_factory=list)
    key_facts: list[str] = field(default_factory=list)
    summary: str = ""


@dataclass
class EducationalProfile:
    """Structured educational profile for a single document (ADR-028)."""

    doc_id: str
    doc_name: str
    native_toc: list[dict] = field(default_factory=list)
    educational_summary: dict = field(default_factory=dict)
    chapters: dict[str, str] = field(default_factory=dict)  # title -> relative path
    method: str = "map_reduce"
    heading_summaries: list[dict] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Chunk grouping
# ---------------------------------------------------------------------------


def _group_chunks_by_heading(
    chunks: list[DocumentChunk],
) -> dict[str, list[DocumentChunk]]:
    """Group chunks by their first heading (headings[0]).

    Chunks without headings go under "__no_heading__".
    Headings matching SKIP_HEADINGS (case-insensitive) are dropped.
    """
    groups: dict[str, list[DocumentChunk]] = {}
    for chunk in chunks:
        heading = chunk.headings[0] if chunk.headings else "__no_heading__"
        # Skip bibliography / ToC headings
        if heading.strip().lower() in SKIP_HEADINGS:
            continue
        groups.setdefault(heading, []).append(chunk)
    return groups


# ---------------------------------------------------------------------------
# Map phase
# ---------------------------------------------------------------------------


async def _summarize_heading_group(
    llm: ChatOpenAI,
    heading: str,
    chunks: list[DocumentChunk],
    callbacks: list | None = None,
    language: str = "en",
) -> HeadingSummary:
    """Summarize a single heading group via LLM call."""
    config = {"callbacks": callbacks} if callbacks else {}

    concatenated = "\n\n".join(c.text for c in chunks)

    # Sub-split guard: if text is extremely long (>320K chars ≈ 80K tokens),
    # truncate to fit in context window — the LLM will still see the majority.
    MAX_CHARS = 320_000
    if len(concatenated) > MAX_CHARS:
        concatenated = concatenated[:MAX_CHARS] + "\n\n[...text truncated...]"

    # Build system prompt with target language
    lang_name = get_language_name(language)
    system_prompt = MAP_SYSTEM_PROMPT_TEMPLATE.format(
        language=language, lang_name=lang_name
    )

    user_msg = f"## Section: {heading}\n\n{concatenated}"
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_msg),
    ]

    response = await llm.ainvoke(messages, config=config)
    parsed = _parse_json_response(response.content)

    return HeadingSummary(
        heading=heading,
        chunk_count=len(chunks),
        key_topics=parsed.get("key_topics", []),
        definitions=parsed.get("definitions", []),
        key_facts=parsed.get("key_facts", []),
        summary=parsed.get("summary", ""),
    )


async def _map_heading_summaries(
    llm: ChatOpenAI,
    groups: dict[str, list[DocumentChunk]],
    concurrency: int = 10,
    callbacks: list | None = None,
    language: str = "en",
) -> list[HeadingSummary]:
    """Run Map phase: parallel per-heading LLM summaries with bounded concurrency."""
    semaphore = asyncio.Semaphore(concurrency)

    async def _bounded(
        heading: str, chunks: list[DocumentChunk]
    ) -> HeadingSummary | None:
        async with semaphore:
            try:
                return await _summarize_heading_group(
                    llm, heading, chunks, callbacks, language
                )
            except Exception as exc:
                logger.warning("Map failed for heading '%s': %s", heading, exc)
                return None

    tasks = [_bounded(h, c) for h, c in groups.items()]
    results = await asyncio.gather(*tasks)
    # Filter out None (failed) and return
    return [r for r in results if r is not None]


# ---------------------------------------------------------------------------
# Reduce phase
# ---------------------------------------------------------------------------


async def _reduce_to_profile(
    llm: ChatOpenAI,
    doc_name: str,
    heading_summaries: list[HeadingSummary],
    callbacks: list | None = None,
    language: str = "en",
) -> dict:
    """Reduce heading summaries into a global educational profile."""
    config = {"callbacks": callbacks} if callbacks else {}

    # Format heading summaries for the reduce prompt
    parts = [f"# Document: {doc_name}\n"]
    for hs in heading_summaries:
        topics_str = ", ".join(hs.key_topics) if hs.key_topics else "—"
        parts.append(f"## Section: {hs.heading}\nTopics: {topics_str}\n{hs.summary}\n")

    # Build system prompt with target language
    lang_name = get_language_name(language)
    system_prompt = REDUCE_SYSTEM_PROMPT_TEMPLATE.format(
        language=language, lang_name=lang_name
    )

    user_msg = "\n".join(parts)
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_msg),
    ]

    response = await llm.ainvoke(messages, config=config)
    return _parse_json_response(response.content)


# ---------------------------------------------------------------------------
# Main entry point (rewritten)
# ---------------------------------------------------------------------------


async def summarize_document(
    llm: ChatOpenAI,
    doc_id: str,
    doc_name: str,
    toc_entries: list[TocEntry],
    chapters: list[Chapter],
    chunks: list[DocumentChunk],
    summaries_dir: Path,
    concurrency: int = 10,
    callbacks: list | None = None,
    skip_headings: set[str] | None = None,
    language: str = "en",
) -> EducationalProfile:
    """Produce an EducationalProfile via single-shot Hybrid B+C summarization.

    1. Format TOC from toc_entries
    2. Extract chapter intros (~500 chars each)
    3. Build user prompt with document structure
    4. Single LLM call with EDUCATIONAL_PROFILE_SYSTEM_PROMPT
    5. Parse JSON response → educational profile
    6. Save chapters as individual .md files
    7. Return EducationalProfile with method="hybrid_bc"

    Args:
        llm: Configured ChatOpenAI instance.
        doc_id: Document identifier.
        doc_name: Original filename.
        toc_entries: Native TOC from DoclingDocument heading nodes.
        chapters: Chapter list from chapter splitter.
        chunks: Document chunks with heading metadata (used for chunk-aware intros).
        summaries_dir: Base directory for summaries.
        concurrency: Unused — kept for API compatibility.
        callbacks: Optional LangChain callbacks.
        skip_headings: Optional set of headings classified as non-educational.
    """
    config = {"callbacks": callbacks} if callbacks else {}

    # 1. Format TOC
    toc_text = _format_toc(toc_entries)

    # 2. Extract chapter intros (chunk-aware: whole chunks up to 2000 chars)
    chapter_intros = _extract_chapter_intros(chapters, chunks)

    # 3. Build user prompt
    user_prompt = _build_user_prompt(doc_name, toc_text, chapter_intros)

    logger.info(
        "Hybrid B+C summarization for %s: %d TOC entries, %d chapters",
        doc_name,
        len(toc_entries),
        len(chapters),
    )

    # Build system prompt with target language
    lang_name = get_language_name(language)
    system_prompt = EDUCATIONAL_PROFILE_SYSTEM_PROMPT_TEMPLATE.format(
        language=language, lang_name=lang_name
    )

    # 4. Single LLM call
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=user_prompt),
    ]
    response = await llm.ainvoke(messages, config=config)

    # 5. Parse response
    educational_summary = _parse_json_response(response.content)

    # Store skip_headings in profile for inspection
    if skip_headings:
        educational_summary["skip_headings"] = sorted(skip_headings)

    # 6. Save chapters to disk
    chapters_map = _save_chapters_to_disk(doc_id, chapters, summaries_dir)

    # Build native_toc as JSON-serializable list
    native_toc = [
        {"level": e.level, "title": e.title, "page": e.page} for e in toc_entries
    ]

    profile = EducationalProfile(
        doc_id=doc_id,
        doc_name=doc_name,
        native_toc=native_toc,
        educational_summary=educational_summary,
        chapters=chapters_map,
        method="hybrid_bc",
        heading_summaries=[],
    )

    # 7. Save profile JSON to disk
    profile_path = summaries_dir / f"{doc_id}.json"
    profile_path.write_text(
        json.dumps(asdict(profile), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Educational profile saved: %s", profile_path)

    return profile


# ---------------------------------------------------------------------------
# Helper functions (kept for compatibility)
# ---------------------------------------------------------------------------


def _format_toc(entries: list[TocEntry]) -> str:
    """Format TocEntry list as indented markdown list."""
    if not entries:
        return "(No table of contents available)"

    lines = []
    for entry in entries:
        indent = "  " * (entry.level - 1)
        page_suffix = f" (p. {entry.page})" if entry.page else ""
        lines.append(f"{indent}- {entry.title}{page_suffix}")
    return "\n".join(lines)


def _extract_chapter_intros(
    chapters: list[Chapter],
    chunks: list[DocumentChunk] | None = None,
) -> list[tuple[str, str]]:
    """Extract chapter intros using whole chunks up to CHAPTER_INTRO_MAX_CHARS.

    Groups chunks by headings[0] to match chapter titles, then includes
    complete chunks until the cumulative length reaches the char limit
    (inclusive — the chunk that crosses the threshold is included).

    Falls back to character-based slicing if no chunks are provided.
    """
    # Build heading -> [chunk_texts] mapping from chunks
    heading_chunks: dict[str, list[str]] = {}
    if chunks:
        for chunk in chunks:
            heading = chunk.headings[0] if chunk.headings else None
            if heading:
                heading_chunks.setdefault(heading, []).append(chunk.text)

    intros = []
    for chapter in chapters:
        chunk_texts = heading_chunks.get(chapter.title)

        if chunk_texts:
            # Chunk-aware: include whole chunks up to limit
            selected: list[str] = []
            total_chars = 0
            for ct in chunk_texts:
                selected.append(ct)
                total_chars += len(ct)
                if total_chars >= CHAPTER_INTRO_MAX_CHARS:
                    break
            intros.append((chapter.title, "\n\n".join(selected)))
        else:
            # Fallback: character-based slicing (no matching chunks)
            content = chapter.content
            lines = content.split("\n", 1)
            body = lines[1].strip() if len(lines) > 1 else content.strip()
            intro = body[:CHAPTER_INTRO_MAX_CHARS]
            last_period = intro.rfind(".")
            if last_period > CHAPTER_INTRO_MAX_CHARS // 2:
                intro = intro[: last_period + 1]
            intros.append((chapter.title, intro))

    return intros


def _build_user_prompt(
    doc_name: str,
    toc_text: str,
    chapter_intros: list[tuple[str, str]],
) -> str:
    """Build the user prompt for the LLM call."""
    parts = [
        f"# Document: {doc_name}\n",
        "## Table of Contents\n",
        toc_text,
        "\n\n## Chapter Previews\n",
    ]

    for title, intro in chapter_intros:
        parts.append(f"\n### {title}\n{intro}\n")

    return "\n".join(parts)


def _parse_json_response(content: str) -> dict:
    """Parse educational profile JSON from LLM response.

    Looks for ```json block first, then tries raw JSON parsing.
    """
    # Try to extract from ```json code block
    match = re.search(r"```json\s*\n(.*?)\n\s*```", content, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        # Try to find raw JSON object
        match = re.search(r"\{[\s\S]*\}", content)
        if match:
            json_str = match.group(0)
        else:
            logger.warning("Could not parse JSON from LLM response, using defaults")
            return {
                "target_audience": "unknown",
                "global_description": content[:500],
                "core_topics": [],
                "extractable_skills": [],
            }

    # Remove trailing commas
    json_str = re.sub(r",\s*([}\]])", r"\1", json_str)

    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.warning("JSON parse error: %s, using raw content", e)
        return {
            "target_audience": "unknown",
            "global_description": content[:500],
            "core_topics": [],
            "extractable_skills": [],
        }


def _slugify(title: str) -> str:
    """Convert a title to a URL-safe slug."""
    slug = title.lower().strip()
    slug = re.sub(r"[^\w\s-]", "", slug)
    slug = re.sub(r"[\s_]+", "-", slug)
    slug = re.sub(r"-+", "-", slug)
    return slug[:80] or "untitled"


def _save_chapters_to_disk(
    doc_id: str,
    chapters: list[Chapter],
    summaries_dir: Path,
) -> dict[str, str]:
    """Save each chapter as a .md file and return the chapters map.

    Returns:
        Dict mapping chapter title to relative path from summaries_dir.
    """
    chapters_dir = summaries_dir / doc_id / "chapters"
    chapters_dir.mkdir(parents=True, exist_ok=True)

    chapters_map: dict[str, str] = {}
    for chapter in chapters:
        slug = _slugify(chapter.title)
        chapter_path = chapters_dir / f"{slug}.md"
        chapter_path.write_text(chapter.content, encoding="utf-8")

        # Relative path from summaries_dir
        rel_path = f"{doc_id}/chapters/{slug}.md"
        chapters_map[chapter.title] = rel_path

    logger.info(
        "Saved %d chapters for %s to %s",
        len(chapters),
        doc_id,
        chapters_dir,
    )
    return chapters_map
