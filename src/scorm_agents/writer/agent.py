"""Writer Agent — deterministic 3-step pipeline for content generation (ADR-057).

Flow: generate queries → retrieve + rerank chunks → generate lesson content.
Replaces the ReAct agent (ADR-052) with exactly 2 LLM calls per lesson.
"""

from __future__ import annotations

import json
import logging
from typing import Callable


from scorm_agents.clients.embeddings import create_embeddings, embed_queries
from scorm_agents.clients.llm import create_llm
from scorm_agents.clients.reranker import RerankerClient
from scorm_agents.config import Settings
from scorm_agents.ingestion.store import VectorStore
from scorm_agents.writer.schema import CourseContent, LessonContent, ModuleContent

logger = logging.getLogger(__name__)

# Maximum chunk length (characters) before truncation for reranker input.
# ~8000 tokens ≈ 32000 chars for English; conservative estimate.
MAX_CHUNK_CHARS = 24_000

GENERATION_PROMPT = """\
You are a Course Content Writer. Write a comprehensive, well-structured lesson \
based EXCLUSIVELY on the provided source chunks.

Rules:
- Write in Markdown format starting with a level-1 heading
- Write in the TARGET LANGUAGE specified (translate/adapt from source if needed)
- Base content ONLY on the provided chunks — do NOT invent facts
- Cover all learning objectives
- Do NOT cite or reference source numbers in the output

Writing style:
- Write in clear, flowing prose using complete paragraphs and sentences
- Use standard paragraph breaks for organization
- Reserve markdown primarily for headings (##, ###) and `inline code` or code blocks
- Use less **bold** or *italic* formatting
- Use bullet points or numbered lists for presenting discrete items
- Your goal is readable, flowing text that guides the reader naturally through ideas
"""


def _generate_queries(
    lesson_title: str,
    objectives: list[str],
    module_title: str,
    course_title: str,
    relevant_headings: list[str] | None = None,
) -> list[str]:
    """Generate search queries deterministically from title, objectives, and headings (ADR-058)."""
    queries = [lesson_title]
    for obj in objectives:
        queries.append(obj)
    if relevant_headings:
        for h in relevant_headings:
            queries.append(f"{lesson_title} {h}")
    return queries


async def _retrieve_and_rerank(
    settings: Settings,
    queries: list[str],
    lesson_title: str,
    doc_ids: list[str] | None,
    callbacks: list | None = None,
) -> list[tuple[str, str]]:
    """Multi-query retrieval + deduplication + reranking (or cosine-ranked bypass).

    Returns list of (formatted_text, query_text) tuples for query attribution.
    """
    embeddings_client = create_embeddings(settings, callbacks=callbacks)
    store = VectorStore(settings)

    # Build doc_ids filter
    where = None
    if doc_ids:
        if len(doc_ids) == 1:
            where = {"doc_id": doc_ids[0]}
        else:
            where = {"doc_id": {"$in": doc_ids}}

    # Embed all queries with Instruct-prefix (ADR-054)
    query_embeddings = await embed_queries(embeddings_client, queries)

    if settings.reranker_enabled:
        # --- Reranker path (original behavior + heading context ADR-041) ---
        all_chunks: dict[str, tuple[list[str], str]] = {}  # text -> (headings, query)
        for qe, query_text in zip(query_embeddings, queries):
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
                    all_chunks[doc_text] = (headings, query_text)

        unique_texts = list(all_chunks.keys())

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

        # Format with heading context (ADR-041) + query attribution
        formatted = []
        for r in results:
            text = unique_texts[r.index]
            headings, query = all_chunks[text]
            if headings:
                heading_ctx = " > ".join(headings)
                formatted.append((f"[Контекст: {heading_ctx}]\n{text}", query))
            else:
                formatted.append((text, query))
        return formatted
    else:
        # --- Cosine-ranked path (ADR-036 + heading context ADR-041) ---
        # text -> (best_distance, headings_list, query_text)
        best_chunks: dict[str, tuple[float, list[str], str]] = {}
        for qe, query_text in zip(query_embeddings, queries):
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
                if doc_text and (
                    doc_text not in best_chunks or dist < best_chunks[doc_text][0]
                ):
                    headings_raw = (meta or {}).get("headings", "[]")
                    try:
                        headings = json.loads(headings_raw)
                    except (json.JSONDecodeError, TypeError):
                        headings = []
                    best_chunks[doc_text] = (dist, headings, query_text)

        if not best_chunks:
            logger.warning("No chunks retrieved for queries: %s", queries)
            return []

        ranked = sorted(best_chunks.items(), key=lambda x: x[1][0])
        # Quality gate: filter chunks above distance threshold (ADR-P2)
        pre_filter_ranked = ranked  # keep for fallback
        ranked = [
            (text, (dist, hdgs, q))
            for text, (dist, hdgs, q) in ranked
            if dist < settings.retrieval_similarity_threshold
        ]
        logger.info(
            "After threshold filter (<%s): %d chunks remain",
            settings.retrieval_similarity_threshold,
            len(ranked),
        )
        # Fallback: if threshold filtered everything, use top-N without threshold
        if not ranked and pre_filter_ranked:
            ranked = pre_filter_ranked
            logger.warning(
                "Quality gate filtered ALL %d chunks — falling back to top-N without threshold",
                len(pre_filter_ranked),
            )
        top_n = settings.retrieval_top_n
        formatted = []
        for text, (_dist, headings, query) in ranked[:top_n]:
            if headings:
                heading_ctx = " > ".join(headings)
                formatted.append((f"[Контекст: {heading_ctx}]\n{text}", query))
            else:
                formatted.append((text, query))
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
    language: str = "ru",
) -> LessonContent:
    """Generate grounded content for a single lesson using a deterministic pipeline.

    Three-step flow (ADR-057 + ADR-058):
      1. Generate search queries deterministically from objectives
      2. Multi-query retrieval + reranking
      3. Generate lesson content from retrieved chunks

    Exactly 1 LLM call per lesson (content generation only).
    """
    # Step 0: Small doc bypass — skip retrieval for small documents
    if settings.small_doc_bypass_retrieval:
        store = VectorStore(settings)
        all_pairs = store.get_all_chunks(doc_ids)
        if all_pairs:
            all_small = all(meta.get("detected_as_small") for _, meta in all_pairs)
            if all_small:
                logger.info(
                    "Small doc bypass: returning all %d chunks for doc_ids=%s",
                    len(all_pairs),
                    doc_ids,
                )
                formatted_chunks = []
                for text, meta in all_pairs:
                    headings_raw = meta.get("headings", "[]")
                    try:
                        headings = json.loads(headings_raw)
                    except (json.JSONDecodeError, TypeError):
                        headings = []
                    if headings:
                        heading_ctx = " > ".join(headings)
                        formatted_chunks.append((f"[Контекст: {heading_ctx}]\n{text}", "bypass"))
                    else:
                        formatted_chunks.append((text, "bypass"))
                # Skip to Step 3 (generation)
                return await _generate_from_chunks(
                    settings, formatted_chunks, lesson_title,
                    objectives, module_title, course_title, language, callbacks,
                )

    # Step 1: Generate search queries (deterministic, no LLM)
    queries = _generate_queries(
        lesson_title,
        objectives,
        module_title,
        course_title,
        relevant_headings=relevant_headings,
    )

    # Step 2: Retrieve + rank chunks
    formatted_chunks = await _retrieve_and_rerank(
        settings,
        queries,
        lesson_title,
        doc_ids,
        callbacks=callbacks,
    )

    if not formatted_chunks:
        return LessonContent(
            title=lesson_title,
            objectives=objectives,
            content=f"# {lesson_title}\n\n*No relevant content found.*\n",
            source_chunks=[],
        )

    # Step 3: Generate lesson content
    return await _generate_from_chunks(
        settings, formatted_chunks, lesson_title,
        objectives, module_title, course_title, language, callbacks,
    )


async def _generate_from_chunks(
    settings: Settings,
    formatted_chunks: list[tuple[str, str]],
    lesson_title: str,
    objectives: list[str],
    module_title: str,
    course_title: str,
    language: str = "ru",
    callbacks: list | None = None,
) -> LessonContent:
    """Generate lesson content from pre-collected chunks (shared by normal + bypass paths)."""
    llm = create_llm(settings, callbacks=callbacks)
    chunks_text = "\n\n---\n\n".join(text for text, _query in formatted_chunks)

    objectives_text = (
        "\n".join(f"- {o}" for o in objectives) if objectives else "- (none)"
    )
    lang_name = "Russian" if language == "ru" else "Kazakh"
    prompt = f"""{GENERATION_PROMPT}

Lesson: {lesson_title}
Module: {module_title}
Course: {course_title}
Target Language: {language} ({lang_name})
Objectives:
{objectives_text}

Source material:
{chunks_text}

IMPORTANT: Write the lesson content in {language} language ({lang_name}). Translate and adapt from the source material if it is in a different language. Use culturally-appropriate terminology and avoid anglicisms."""

    logger.info(
        "Invoking LLM for '%s' — prompt ~%d chars, %d chunks",
        lesson_title,
        len(prompt),
        len(formatted_chunks),
    )
    config = {"callbacks": callbacks} if callbacks else {}
    response = await llm.ainvoke(prompt, config=config)
    logger.info(
        "LLM response for '%s' — %d chars",
        lesson_title,
        len(response.content),
    )

    return LessonContent(
        title=lesson_title,
        objectives=objectives,
        content=response.content,
        source_chunks=[text for text, _query in formatted_chunks],
    )


async def write_course(
    settings: Settings,
    structure: "CourseStructure",
    on_progress: Callable[[str], None] | None = None,
    doc_ids: list[str] | None = None,
    language: str = "ru",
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
                on_progress(
                    f"✍️  Writing lesson {lesson_num}/{total_lessons}: {lesson.title}"
                )

            objectives = [obj.text for obj in lesson.objectives]

            # Resolve per-lesson headings (silent fallback to None)
            lesson_headings = (
                lesson.relevant_headings if lesson.relevant_headings else None
            )

            content = await write_lesson(
                settings=settings,
                lesson_title=lesson.title,
                objectives=objectives,
                module_title=module.title,
                course_title=structure.title,
                doc_ids=doc_ids,
                relevant_headings=lesson_headings,
                language=language,
            )
            lesson_contents.append(content)

        modules.append(
            ModuleContent(
                title=module.title,
                lessons=lesson_contents,
            )
        )

    return CourseContent(
        title=structure.title,
        description=structure.description,
        modules=modules,
    )
