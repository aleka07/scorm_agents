"""Educational profile extraction — Hybrid B+C summarization (ADR-028).

One LLM call: native TOC + chapter intros → structured educational profile JSON.
Replaces the old text-based single-shot/map-reduce summarization.
"""

from __future__ import annotations

import json
import logging
import re
from dataclasses import asdict, dataclass, field
from pathlib import Path

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from scorm_agents.ingestion.chapter_extractor import Chapter, TocEntry

logger = logging.getLogger(__name__)

# Max chars to extract from each chapter intro
CHAPTER_INTRO_MAX_CHARS = 500

EDUCATIONAL_PROFILE_SYSTEM_PROMPT = """\
You are an educational content analyst. Your task is to analyze a document's \
table of contents and chapter introductions to produce a structured educational profile.

Analyze the provided document structure and chapter previews. Output a JSON object with these fields:

- "target_audience": Who this document is written for (e.g., "university students", "professional engineers")
- "global_description": 2-3 sentence description of the overall document content and purpose
- "core_topics": List of main topics covered in the document (5-15 items)
- "extractable_skills": List of concrete skills or knowledge items a learner can extract (5-15 items)

Write ALL text in the SAME LANGUAGE as the source document.

Output ONLY the JSON object — no explanation, no code fences, just raw JSON."""


@dataclass
class EducationalProfile:
    """Structured educational profile for a single document (ADR-028)."""

    doc_id: str
    doc_name: str
    native_toc: list[dict] = field(default_factory=list)
    educational_summary: dict = field(default_factory=dict)
    chapters: dict[str, str] = field(default_factory=dict)  # title -> relative path
    method: str = "hybrid_bc"


async def summarize_document(
    llm: ChatOpenAI,
    doc_id: str,
    doc_name: str,
    toc_entries: list[TocEntry],
    chapters: list[Chapter],
    summaries_dir: Path,
    callbacks: list | None = None,
) -> EducationalProfile:
    """Produce an EducationalProfile via Hybrid B+C approach.

    1. Format native TOC as indented markdown list
    2. Extract first ~500 chars from each chapter as intro
    3. One LLM call → structured educational profile JSON
    4. Save chapters as individual .md files
    5. Return EducationalProfile with all fields

    Args:
        llm: Configured ChatOpenAI instance.
        doc_id: Document identifier.
        doc_name: Original filename.
        toc_entries: Native TOC from DoclingDocument heading nodes.
        chapters: Chapter list from chapter splitter.
        summaries_dir: Base directory for summaries.
        callbacks: Optional LangChain callbacks.
    """
    config = {"callbacks": callbacks} if callbacks else {}

    # 1. Format TOC as indented markdown list
    toc_text = _format_toc(toc_entries)

    # 2. Extract chapter intros
    chapter_intros = _extract_chapter_intros(chapters)

    # 3. Build prompt and call LLM (one call)
    user_prompt = _build_user_prompt(doc_name, toc_text, chapter_intros)
    messages = [
        SystemMessage(content=EDUCATIONAL_PROFILE_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ]

    response = await llm.ainvoke(messages, config=config)
    educational_summary = _parse_json_response(response.content)

    # 4. Save chapters to disk
    chapters_map = _save_chapters_to_disk(doc_id, chapters, summaries_dir)

    # 5. Build native_toc as JSON-serializable list
    native_toc = [
        {"level": e.level, "title": e.title, "page": e.page}
        for e in toc_entries
    ]

    profile = EducationalProfile(
        doc_id=doc_id,
        doc_name=doc_name,
        native_toc=native_toc,
        educational_summary=educational_summary,
        chapters=chapters_map,
        method="hybrid_bc",
    )

    # 6. Save profile JSON to disk
    profile_path = summaries_dir / f"{doc_id}.json"
    profile_path.write_text(
        json.dumps(asdict(profile), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Educational profile saved: %s", profile_path)

    return profile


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


def _extract_chapter_intros(chapters: list[Chapter]) -> list[tuple[str, str]]:
    """Extract first ~500 chars from each chapter as intro."""
    intros = []
    for chapter in chapters:
        # Strip heading from content to get the body
        content = chapter.content
        # Remove the first heading line if it matches the title
        lines = content.split("\n", 1)
        body = lines[1].strip() if len(lines) > 1 else content.strip()

        # Take first ~500 chars, trying to end at a sentence boundary
        intro = body[:CHAPTER_INTRO_MAX_CHARS]
        # Try to end at a sentence boundary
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
