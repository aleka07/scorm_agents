"""Module-level sub-graph for parallel lessons → sequential test generation per D-09, D-10.

This module implements the module-as-subgraph pattern from RESEARCH.md Pattern 3:
- Parallel lesson processing via Send API fan-out
- Sequential coordination: module test waits for all lessons (LangGraph fan-in)
- Question bank populated before test generation queries
"""

from __future__ import annotations

import asyncio
import logging
import uuid
from typing import TYPE_CHECKING, Any

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from scorm_agents.assessment.generator import generate_lesson_questions_3pass
from scorm_agents.pipeline.states import LessonInfo, ModuleState
from scorm_agents.question_bank.storage import enrich_and_store_questions
from scorm_agents.writer.agent import write_lesson
from scorm_agents.writer.schema import LessonContent

if TYPE_CHECKING:
    import aiosqlite

    from scorm_agents.config import Settings

logger = logging.getLogger(__name__)


async def process_lesson_for_module(state: dict) -> dict:
    """Process a single lesson within module context.

    Adapter function that bridges module subgraph state to lesson processing.
    Called in parallel via Send API from distribute_module_lessons.

    Args:
        state: Dict with lesson processing context from Send API.
            Required keys: settings, lesson, module_index, module_title,
            course_title, doc_ids, language, course_id.

    Returns:
        Dict with lesson_results list for fan-in aggregation.
    """
    settings: Settings = state["settings"]
    lesson: LessonInfo = state["lesson"]
    module_index: int = state["module_index"]
    module_title: str = state["module_title"]
    course_title: str = state["course_title"]
    doc_ids: list[str] | None = state.get("doc_ids")
    language: str = state.get("language", "en")
    course_id: str = state["course_id"]
    sibling_lessons: list[str] = state.get("sibling_lessons", [])

    lesson_tag = f"[M{module_index}L{lesson['lesson_index']}]"
    lesson_id = lesson["lesson_id"]
    objectives = lesson["objectives"]

    logger.info("%s Processing lesson: %s", lesson_tag, lesson["title"])

    # Create per-lesson Langfuse handler (avoid OTel context deadlock)
    from scorm_agents.tracing import get_langfuse_handler

    handler = get_langfuse_handler(settings)
    callbacks = [handler] if handler else None

    # Write lesson content via multi-query RAG.
    # Hard timeout so a hung writer call (an LLM/embedding request that never
    # returns) degrades to a failed lesson instead of blocking the whole
    # course — every module is awaited together via asyncio.gather, so one
    # stuck lesson would otherwise freeze the entire job indefinitely.
    logger.info("%s Starting content generation...", lesson_tag)
    content_failed = False
    try:
        lesson_content = await asyncio.wait_for(
            write_lesson(
                settings=settings,
                lesson_title=lesson["title"],
                objectives=objectives,
                module_title=module_title,
                course_title=course_title,
                doc_ids=doc_ids,
                callbacks=callbacks,
                language=language,
                sibling_lessons=sibling_lessons,
            ),
            timeout=settings.lesson_content_timeout,
        )
        logger.info(
            "%s Content generated (%d chars)", lesson_tag, len(lesson_content.content)
        )
    except Exception as e:
        content_failed = True
        if isinstance(e, (asyncio.TimeoutError, TimeoutError)):
            logger.error(
                "%s Content generation TIMED OUT after %.0fs — marking lesson failed",
                lesson_tag,
                settings.lesson_content_timeout,
            )
        else:
            logger.error(
                "%s Content generation failed: %s — marking lesson failed",
                lesson_tag,
                e,
            )
        # Placeholder so the lesson still appears in the course (and the job
        # completes) instead of vanishing or hanging.
        lesson_content = LessonContent(
            title=lesson["title"],
            objectives=objectives,
            content=(
                f"# {lesson['title']}\n\n"
                "*Content generation failed for this lesson.*\n"
            ),
            source_chunks=[],
        )

    # Generate questions via 3-pass strategy (QBANK-02)
    questions: list = []
    if content_failed:
        logger.warning(
            "%s Skipping question generation — content failed", lesson_tag
        )
    else:
        logger.info("%s Starting 3-pass question generation...", lesson_tag)
        try:
            (
                questions,
                mcq_options_map,
                matching_pairs_map,
            ) = await generate_lesson_questions_3pass(
                settings=settings,
                lesson_content=lesson_content,
                language=language,
                lesson_id=lesson_id,
                module_id=f"module_{module_index}",
                course_id=course_id,
            )
            logger.info("%s Generated %d questions (3-pass)", lesson_tag, len(questions))

            # Store questions in Question Bank (QBANK-03)
            # Get database connection from settings
            db: aiosqlite.Connection | None = getattr(
                settings, "question_bank_db", None
            )
            if db:
                saved_ids = await enrich_and_store_questions(
                    db=db,
                    raw_questions=questions,
                    lesson_id=lesson_id,
                    module_id=f"module_{module_index}",
                    course_id=course_id,
                    language=language,
                    difficulty="medium",
                    mcq_options_map=mcq_options_map,
                    matching_pairs_map=matching_pairs_map,
                )
                logger.info(
                    "%s Stored %d questions in Question Bank", lesson_tag, len(saved_ids)
                )
            else:
                logger.warning(
                    "%s No question_bank_db in settings — questions not stored!",
                    lesson_tag,
                )

        except Exception as e:
            logger.error("%s Question generation failed: %s", lesson_tag, e)
            # Continue without questions — test generation will handle empty bank
            questions = []

    # Flush per-lesson Langfuse handler
    if handler:
        try:
            client = getattr(handler, "_langfuse_client", None)
            if client:
                client.flush()
                logger.info("%s Langfuse traces flushed", lesson_tag)
        except Exception:
            logger.debug("%s Failed to flush Langfuse", lesson_tag, exc_info=True)

    return {
        "lesson_results": [
            {
                "module_index": module_index,
                "lesson_index": lesson["lesson_index"],
                "module_title": module_title,
                "lesson_id": lesson_id,
                "content": lesson_content.to_dict(),
                "questions_count": len(questions),
            }
        ]
    }


def distribute_module_lessons(state: ModuleState) -> list[Send]:
    """Fan-out: create a Send for each lesson in the module.

    Per D-09: Module lessons process in parallel via Send API.
    Each Send creates an independent process_lesson execution.

    Args:
        state: ModuleState with lessons list to distribute.

    Returns:
        List of Send objects for LangGraph parallel execution.
    """
    sends = []
    course_id = state.get("course_id", str(uuid.uuid4()))

    for lesson in state["lessons"]:
        # Collect sibling lesson titles (all other lessons in this module)
        sibling_titles = [
            l["title"] for l in state["lessons"]
            if l["lesson_index"] != lesson["lesson_index"]
        ]
        sends.append(
            Send(
                "process_lesson",
                {
                    "settings": state["settings"],
                    "lesson": lesson,
                    "module_index": state["module_index"],
                    "module_title": state["module_title"],
                    "course_title": state.get("course_title") or state["module_title"],
                    "doc_ids": state.get("doc_ids"),
                    "language": state.get("language", "en"),
                    "course_id": course_id,
                    "sibling_lessons": sibling_titles,
                    # No callbacks — avoid OTel context deadlock
                },
            )
        )

    logger.info(
        "Module %d (%s): Distributing %d lessons for parallel processing",
        state["module_index"],
        state["module_title"],
        len(sends),
    )
    return sends


async def generate_module_questions(state: ModuleState) -> dict:
    """Generate and store questions for all lessons in module.

    Per D-10: This node only executes AFTER all lessons complete (fan-in).
    LangGraph guarantees this via Annotated[list[dict], operator.add] reducer.

    Questions are actually generated during lesson processing (for efficiency),
    but this node serves as the synchronization point and can perform
    additional module-level operations.

    Args:
        state: ModuleState with lesson_results populated from parallel processing.

    Returns:
        Dict updating state: question_bank_ready=True.
    """
    module_tag = f"[M{state['module_index']}]"
    lesson_count = len(state["lessons"])
    result_count = len(state.get("lesson_results", []))

    logger.info(
        "%s All lessons complete: %d/%d lessons processed",
        module_tag,
        result_count,
        lesson_count,
    )

    # Verify question bank has entries for this module
    settings: Settings = state["settings"]
    db: aiosqlite.Connection | None = getattr(settings, "question_bank_db", None)

    total_questions = 0
    if db:
        try:
            # Query database for questions in this module (scoped to this course;
            # module_id alone is shared across courses in the persistent DB).
            module_id = f"module_{state['module_index']}"
            course_id = state["course_id"]
            cursor = await db.execute(
                "SELECT COUNT(*) FROM questions WHERE module_id = ? AND course_id = ?",
                (module_id, course_id),
            )
            row = await cursor.fetchone()
            total_questions = row[0] if row else 0
            logger.info(
                "%s Question Bank verified: %d questions stored",
                module_tag,
                total_questions,
            )
        except Exception as e:
            logger.warning("%s Failed to query Question Bank: %s", module_tag, e)

    # Calculate total questions from lesson results
    lesson_questions = sum(
        r.get("questions_count", 0) for r in state.get("lesson_results", [])
    )

    logger.info(
        "%s Question bank ready: %d total questions (DB: %d)",
        module_tag,
        lesson_questions,
        total_questions,
    )

    return {"question_bank_ready": True}


async def generate_module_test(state: ModuleState) -> dict:
    """Generate module-level test from Question Bank.

    Per PIPE-01: Module test generation only starts after ALL lessons complete
    and question bank is populated. This node queries the bank and selects
    questions per TEST_COMPOSITION rules.

    Args:
        state: ModuleState with question_bank_ready=True.

    Returns:
        Dict with module_test containing selected questions.
    """
    module_tag = f"[M{state['module_index']}]"
    logger.info("%s Generating module test from Question Bank...", module_tag)

    settings: Settings = state["settings"]
    db: aiosqlite.Connection | None = getattr(settings, "question_bank_db", None)

    module_id = f"module_{state['module_index']}"
    course_id = state["course_id"]
    selected_questions: list[dict] = []

    if not db:
        logger.warning("%s No question_bank_db available", module_tag)
        return {"module_test": {"questions": [], "error": "No database connection"}}

    try:
        # Query questions from this module's lessons.
        # Filter by course_id too: module_id is generic ("module_0", ...) and
        # reused by every course, while question_bank.db is shared across jobs —
        # without course_id the test would pull questions from other courses.
        cursor = await db.execute(
            """
            SELECT question_id, question_type, difficulty, question_text, correct_answer
            FROM questions
            WHERE module_id = ? AND course_id = ?
            ORDER BY RANDOM()
            LIMIT 10
            """,
            (module_id, course_id),
        )
        rows = await cursor.fetchall()

        # Build question list with type-specific details
        for row in rows:
            q_id, q_type, difficulty, text, correct = row
            question_data = {
                "question_id": q_id,
                "question_type": q_type,
                "difficulty": difficulty,
                "question_text": text,
                "correct_answer": correct,
            }

            # Add options for MCQ questions
            if q_type == "mcq":
                opt_cursor = await db.execute(
                    """
                    SELECT option_id, option_text, is_correct
                    FROM mcq_options
                    WHERE question_id = ?
                    ORDER BY display_order
                    """,
                    (q_id,),
                )
                options = await opt_cursor.fetchall()
                question_data["options"] = [
                    {"id": opt[0], "text": opt[1], "is_correct": bool(opt[2])}
                    for opt in options
                ]

            selected_questions.append(question_data)

        logger.info(
            "%s Module test generated: %d questions selected",
            module_tag,
            len(selected_questions),
        )

    except Exception as e:
        logger.error("%s Failed to generate module test: %s", module_tag, e)
        return {"module_test": {"questions": [], "error": str(e)}}

    # Placeholder for Phase 6: SCO generation
    # In Phase 6, this will call the assessment SCO generator
    module_test = {
        "module_index": state["module_index"],
        "module_title": state["module_title"],
        "questions": selected_questions,
        "total_questions": len(selected_questions),
        "question_types": {
            "mcq": sum(1 for q in selected_questions if q["question_type"] == "mcq"),
            "true_false": sum(
                1 for q in selected_questions if q["question_type"] == "true_false"
            ),
            "matching": sum(
                1 for q in selected_questions if q["question_type"] == "matching"
            ),
        },
    }

    return {"module_test": module_test}


def build_module_graph() -> StateGraph:
    """Construct the module-level sub-graph.

    Per D-09: Module as sub-graph pattern with minimal changes to existing code.
    Per D-10: Sequential coordination via LangGraph fan-in.

    Graph structure:
    ```
    START → distribute_module_lessons (conditional)
              ↓
    process_lesson (parallel, one per lesson)
              ↓
    generate_module_questions (sequential after all lessons complete)
              ↓
    generate_module_test (sequential after questions stored)
              ↓
    END
    ```

    Returns:
        Compiled StateGraph for module processing.
    """
    builder = StateGraph(ModuleState)

    # Add nodes
    builder.add_node("process_lesson", process_lesson_for_module)
    builder.add_node("generate_module_questions", generate_module_questions)
    builder.add_node("generate_module_test", generate_module_test)

    # Fan-out: START → distribute → process_lesson(s)
    # distribute_module_lessons returns Send objects for parallel execution
    builder.add_conditional_edges(START, distribute_module_lessons, ["process_lesson"])

    # Sequential: All process_lesson instances must complete before proceeding
    # LangGraph automatically waits for all fan-out tasks due to fan-in reducer
    builder.add_edge("process_lesson", "generate_module_questions")

    # Sequential: Questions must be verified/stored before test generation
    builder.add_edge("generate_module_questions", "generate_module_test")

    # End
    builder.add_edge("generate_module_test", END)

    return builder


# Compiled module graph instance for import
module_graph = build_module_graph().compile()
