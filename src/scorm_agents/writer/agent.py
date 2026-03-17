"""Writer Agent — ReAct agent for iterative retrieval + content generation (ADR-052)."""

from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Callable

from langchain_core.messages import HumanMessage
from langgraph.errors import GraphRecursionError
from langgraph.prebuilt import create_react_agent

from scorm_agents.errors import retry_async

from scorm_agents.clients.embeddings import create_embeddings
from scorm_agents.clients.llm import create_llm
from scorm_agents.clients.reranker import RerankerClient
from scorm_agents.config import Settings
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.writer.schema import CourseContent, LessonContent, ModuleContent
from scorm_agents.writer.tools import create_writer_tools

logger = logging.getLogger(__name__)

# Maximum chunk length (characters) before truncation for reranker input.
# ~8000 tokens ≈ 32000 chars for English; conservative estimate.
MAX_CHUNK_CHARS = 24_000

WRITER_SYSTEM_PROMPT = """\
You are a Course Content Writer. Your task is to write a comprehensive, \
well-structured lesson based on source documents.

## Workflow
1. Start with `search_chunks(query)` to find relevant content
2. Use `list_available_chapters(doc_id)` to see what chapters exist
3. Use `get_chapter_text(doc_id, chapter)` to read full chapters when search \
results lack depth or you need complete context on a topic
4. After gathering enough material, write the lesson content

## CRITICAL: Time Management
- You have a LIMITED number of steps. Do NOT spend all steps on tool calls.
- Do at most 2-3 rounds of search/read, then WRITE the lesson.
- NEVER respond with "need more steps" or similar — always write the lesson \
with whatever material you have gathered so far.
- If you only did one search, that is fine — write the lesson from those results.

## Strategy
- Start with search_chunks() for quick discovery
- Read full chapters freely when you need deeper understanding
- Avoid reading ALL chapters from the same document — be selective

## Output Rules
- Write in Markdown format starting with a level-1 heading
- Write in the SAME LANGUAGE as the source material
- Base content ONLY on information found via your tools — do NOT invent
- Cite sources inline as [Source N]
- Cover all learning objectives
- Your FINAL message must be the complete lesson content (no JSON, no tool calls)
"""


@retry_async(max_retries=3, backoff=1.0)
async def _generate_queries(settings: Settings, lesson_title: str, objectives: list[str], module_title: str, course_title: str, relevant_headings: list[str] | None = None, callbacks: list | None = None) -> list[str]:
    """Generate 3-5 diverse search queries for a lesson using LLM."""
    llm = create_llm(settings, callbacks=callbacks)

    objectives_text = "\n".join(f"- {obj}" for obj in objectives) if objectives else "- (no specific objectives)"

    headings_hint = ""
    if relevant_headings:
        headings_text = "\n".join(f"- {h}" for h in relevant_headings)
        headings_hint = f"\n\nFocus your queries on content from these document sections:\n{headings_text}\nInclude section/chapter names in your queries to improve retrieval precision."

    prompt = f"""Generate 3 to 5 search queries to find information about the following lesson topic.
The queries should be diverse and cover different aspects of the topic.

CRITICAL: Generate ALL queries in the SAME LANGUAGE as the lesson title. If the lesson title is in Russian, write queries in Russian. If in English, write in English. Never mix languages.

Lesson title: {lesson_title}
Learning objectives:
{objectives_text}
Context: This is part of module '{module_title}' in course '{course_title}'.{headings_hint}

Output ONLY a JSON array of query strings, nothing else. Example:
["query 1", "query 2", "query 3"]"""

    config = {"callbacks": callbacks} if callbacks else {}
    response = await llm.ainvoke(prompt, config=config)

    try:
        content = response.content
        # Handle potential markdown code blocks in response
        if "```" in content:
            content = content.split("```")[1]
            if content.startswith("json"):
                content = content[4:]
            content = content.strip()
        queries = json.loads(content)
        if isinstance(queries, list) and all(isinstance(q, str) for q in queries):
            return queries[:5]
    except (json.JSONDecodeError, IndexError, KeyError):
        logger.warning("Failed to parse query list from LLM, using fallback queries")

    # Fallback: generate queries from title and objectives
    fallback = [lesson_title]
    for obj in objectives[:3]:
        fallback.append(f"{lesson_title}: {obj}")
    return fallback


async def _retrieve_and_rerank(
    settings: Settings,
    queries: list[str],
    lesson_title: str,
    doc_ids: list[str] | None,
    callbacks: list | None = None,
) -> list[str]:
    """Multi-query retrieval + deduplication + reranking (or cosine-ranked bypass)."""
    embeddings_client = create_embeddings(settings, callbacks=callbacks)
    store = VectorStore(settings)

    # Build doc_ids filter
    where = None
    if doc_ids:
        if len(doc_ids) == 1:
            where = {"doc_id": doc_ids[0]}
        else:
            where = {"doc_id": {"$in": doc_ids}}

    # Embed all queries
    query_embeddings = await embeddings_client.aembed_documents(queries)

    if settings.reranker_enabled:
        # --- Reranker path (original behavior + heading context ADR-041) ---
        all_chunks: dict[str, list[str]] = {}  # text -> headings
        for qe in query_embeddings:
            results = store.query(
                query_embeddings=[qe],
                n_results=settings.retrieval_n_results,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            for doc_text, meta in zip(
                results.get("documents", [[]])[0],
                results.get("metadatas", [[]])[0],
            ):
                if doc_text and doc_text not in all_chunks:
                    headings_raw = (meta or {}).get("headings", "[]")
                    try:
                        headings = json.loads(headings_raw)
                    except (json.JSONDecodeError, TypeError):
                        headings = []
                    all_chunks[doc_text] = headings

        unique_texts = list(all_chunks.keys())
        all_headings = list(all_chunks.values())

        if not unique_texts:
            logger.warning("No chunks retrieved for queries: %s", queries)
            return []

        # Truncate chunks for reranker
        truncated_chunks = [c[:MAX_CHUNK_CHARS] for c in unique_texts]

        # Rerank
        async with RerankerClient(settings) as reranker:
            results = await reranker.rerank(
                query=lesson_title,
                documents=truncated_chunks,
                top_n=settings.reranker_top_n,
            )

        # Format with heading context (ADR-041)
        formatted = []
        for r in results:
            text = unique_texts[r.index]
            headings = all_headings[r.index]
            if headings:
                heading_ctx = " > ".join(headings)
                formatted.append(f"[Контекст: {heading_ctx}]\n{text}")
            else:
                formatted.append(text)
        return formatted
    else:
        # --- Cosine-ranked path (ADR-036 + heading context ADR-041) ---
        # text -> (best_distance, headings_list)
        best_chunks: dict[str, tuple[float, list[str]]] = {}
        for qe in query_embeddings:
            results = store.query(
                query_embeddings=[qe],
                n_results=settings.retrieval_n_results,
                where=where,
                include=["documents", "metadatas", "distances"],
            )
            documents = results.get("documents", [[]])[0]
            distances = results.get("distances", [[]])[0]
            metadatas = results.get("metadatas", [[]])[0]
            for doc_text, dist, meta in zip(documents, distances, metadatas):
                if doc_text and (doc_text not in best_chunks or dist < best_chunks[doc_text][0]):
                    headings_raw = (meta or {}).get("headings", "[]")
                    try:
                        headings = json.loads(headings_raw)
                    except (json.JSONDecodeError, TypeError):
                        headings = []
                    best_chunks[doc_text] = (dist, headings)

        if not best_chunks:
            logger.warning("No chunks retrieved for queries: %s", queries)
            return []

        ranked = sorted(best_chunks.items(), key=lambda x: x[1][0])
        # Quality gate: filter chunks above distance threshold (ADR-P2)
        ranked = [(text, (dist, hdgs)) for text, (dist, hdgs) in ranked if dist < settings.retrieval_similarity_threshold]
        logger.info("After threshold filter (<%s): %d chunks remain", settings.retrieval_similarity_threshold, len(ranked))
        top_n = settings.retrieval_top_n
        formatted = []
        for text, (_dist, headings) in ranked[:top_n]:
            if headings:
                heading_ctx = " > ".join(headings)
                formatted.append(f"[Контекст: {heading_ctx}]\n{text}")
            else:
                formatted.append(text)
        return formatted


async def write_lesson(
    settings: Settings,
    lesson_title: str,
    objectives: list[str],
    module_title: str,
    course_title: str,
    doc_ids: list[str] | None = None,
    relevant_headings: list[str] | None = None,
    callbacks: list | None = None,
) -> LessonContent:
    """Generate grounded content for a single lesson using a ReAct agent.

    The agent autonomously searches for relevant content via tools, then writes
    the lesson in its final message. Replaces the old fixed pipeline (ADR-052).
    """
    llm = create_llm(settings, callbacks=callbacks)
    summaries_dir = Path(settings.chroma_persist_dir).parent / "summaries"
    tools = create_writer_tools(settings, doc_ids=doc_ids, summaries_dir=summaries_dir)

    agent = create_react_agent(
        model=llm,
        tools=tools,
        prompt=WRITER_SYSTEM_PROMPT,
    )

    # Build human message with lesson context
    objectives_text = "\n".join(f"- {obj}" for obj in objectives) if objectives else ""
    parts = [
        f"Write a comprehensive lesson on: **{lesson_title}**",
        f"This lesson is part of module '{module_title}' in course '{course_title}'.",
    ]
    if objectives_text:
        parts.append(f"\nLearning objectives:\n{objectives_text}")
    if doc_ids:
        ids_text = ", ".join(f'"{d}"' for d in doc_ids)
        parts.append(f"\nAvailable document IDs (use these exact values with tools): {ids_text}")
    if relevant_headings:
        headings_text = ", ".join(relevant_headings)
        parts.append(
            f"\nHint: The most relevant document sections are: {headings_text}. "
            f"Start by searching for content from these sections."
        )

    human_content = "\n".join(parts)

    config = {"callbacks": callbacks, "recursion_limit": settings.writer_recursion_limit} if callbacks else {"recursion_limit": settings.writer_recursion_limit}
    try:
        result = await agent.ainvoke(
            {"messages": [HumanMessage(content=human_content)]},
            config=config,
        )
    except GraphRecursionError:
        logger.warning(
            "Writer agent exceeded recursion limit (%d) for lesson '%s'",
            settings.writer_recursion_limit, lesson_title,
        )
        return LessonContent(
            title=lesson_title,
            objectives=objectives,
            content=(
                f"# {lesson_title}\n\n"
                f"*Content generation exceeded iteration limit. "
                f"The agent may need more search iterations.*\n"
            ),
            source_chunks=[],
        )

    # Extract final AI message as lesson content
    messages = result.get("messages", [])
    final_content = ""
    for msg in reversed(messages):
        if hasattr(msg, "content") and msg.content and getattr(msg, "type", "") == "ai":
            # Skip messages that are just tool calls
            if not (hasattr(msg, "tool_calls") and msg.tool_calls and not msg.content.strip()):
                final_content = msg.content
                break

    if not final_content:
        final_content = f"# {lesson_title}\n\n*No content generated.*\n"

    return LessonContent(
        title=lesson_title,
        objectives=objectives,
        content=final_content,
        source_chunks=[],  # Agent manages retrieval internally
    )


async def write_course(
    settings: Settings,
    structure: "CourseStructure",
    on_progress: Callable[[str], None] | None = None,
    doc_ids: list[str] | None = None,
) -> CourseContent:
    """Generate content for all lessons in a course structure.

    Iterates sequentially through modules and lessons (parallelism is in Plan 4.3).

    Args:
        settings: Application settings.
        structure: Course structure from the Architect Agent.
        on_progress: Optional callback for progress updates.
        doc_ids: Optional document scope filter.

    Returns:
        Full CourseContent with generated lesson content.
    """
    from scorm_agents.architect.schema import CourseStructure  # noqa: F811

    modules = []
    total_lessons = sum(len(m.lessons) for m in structure.modules)
    lesson_num = 0

    for module in structure.modules:
        lesson_contents = []

        for lesson in module.lessons:
            lesson_num += 1
            if on_progress:
                on_progress(f"✍️  Writing lesson {lesson_num}/{total_lessons}: {lesson.title}")

            objectives = [obj.text for obj in lesson.objectives]

            # Resolve per-lesson headings (silent fallback to None)
            lesson_headings = lesson.relevant_headings if lesson.relevant_headings else None

            content = await write_lesson(
                settings=settings,
                lesson_title=lesson.title,
                objectives=objectives,
                module_title=module.title,
                course_title=structure.title,
                doc_ids=doc_ids,
                relevant_headings=lesson_headings,
            )
            lesson_contents.append(content)

        modules.append(ModuleContent(
            title=module.title,
            lessons=lesson_contents,
        ))

    return CourseContent(
        title=structure.title,
        description=structure.description,
        modules=modules,
    )
