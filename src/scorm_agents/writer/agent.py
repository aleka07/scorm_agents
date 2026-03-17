"""Writer Agent — multi-query RAG + reranker content generation pipeline."""

from __future__ import annotations

import json
import logging
from typing import Callable

from scorm_agents.errors import retry_async

from scorm_agents.clients.embeddings import create_embeddings
from scorm_agents.clients.llm import create_llm
from scorm_agents.clients.reranker import RerankerClient
from scorm_agents.config import Settings
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.writer.schema import CourseContent, LessonContent, ModuleContent

logger = logging.getLogger(__name__)

# Maximum chunk length (characters) before truncation for reranker input.
# ~8000 tokens ≈ 32000 chars for English; conservative estimate.
MAX_CHUNK_CHARS = 24_000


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
    """Generate grounded content for a single lesson using multi-query RAG.

    Pipeline: query generation → embed → search → dedupe → rerank → generate.
    """
    # Step 1: Generate diverse search queries
    queries = await _generate_queries(settings, lesson_title, objectives, module_title, course_title, relevant_headings=relevant_headings, callbacks=callbacks)
    logger.info("Generated %d queries for lesson '%s'", len(queries), lesson_title)

    # Step 2-5: Retrieve and rerank
    source_chunks = await _retrieve_and_rerank(settings, queries, lesson_title, doc_ids, callbacks=callbacks)
    logger.info("Retrieved %d reranked chunks for lesson '%s'", len(source_chunks), lesson_title)

    if not source_chunks:
        # No sources found — return minimal content
        return LessonContent(
            title=lesson_title,
            objectives=objectives,
            content=f"# {lesson_title}\n\n*No source material found for this lesson.*\n",
            source_chunks=[],
        )

    # Step 6: Build grounded content generation prompt
    sources_text = "\n\n".join(
        f"[Source {i+1}]:\n{chunk}" for i, chunk in enumerate(source_chunks)
    )

    objectives_text = "\n".join(f"- {obj}" for obj in objectives) if objectives else ""

    system_prompt = """You are a course content writer. Write a comprehensive lesson based ONLY on the provided source material. Do NOT invent information. Write in the SAME LANGUAGE as the source material. Write in Markdown format.

Guidelines:
- Structure the content with clear headings and subheadings
- Include relevant details, examples, and explanations from the source material
- Cover all learning objectives if provided
- Use bullet points and numbered lists where appropriate
- Maintain a professional, educational tone
- When using information from a source, cite it inline as [Source N] where N matches the source number provided in the Source Material"""

    user_prompt = f"""Write a comprehensive lesson on the following topic.

**Lesson Title**: {lesson_title}
{f'**Learning Objectives**:{chr(10)}{objectives_text}' if objectives_text else ''}

**Source Material**:
{sources_text}

Write the lesson content in Markdown format. Start with a level-1 heading."""

    # Step 7: Generate content (with retry for transient failures)
    @retry_async(max_retries=3, backoff=1.0)
    async def _invoke_llm() -> object:
        llm = create_llm(settings, callbacks=callbacks)
        config = {"callbacks": callbacks} if callbacks else {}
        return await llm.ainvoke([
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ], config=config)

    response = await _invoke_llm()

    # Step 8: Return LessonContent with citations
    return LessonContent(
        title=lesson_title,
        objectives=objectives,
        content=response.content,
        source_chunks=source_chunks,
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
