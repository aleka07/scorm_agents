"""LangGraph pipeline — parallel lesson processing via Send API fan-out."""

from __future__ import annotations

import logging
import operator
from typing import Annotated, Any, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from scorm_agents.assessment.agent import generate_lesson_assessment
from scorm_agents.assessment.schema import CourseAssessment, LessonAssessment
from scorm_agents.config import Settings
from scorm_agents.writer.agent import write_lesson
from scorm_agents.progress import ProgressCallback, StageType, create_stage_tracker
from scorm_agents.writer.schema import CourseContent, LessonContent, ModuleContent

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# State definitions
# ---------------------------------------------------------------------------


class PipelineState(TypedDict):
    """Overall pipeline state — shared across the graph."""

    settings: Settings
    course_structure: Any  # CourseStructure (avoid circular import)
    doc_ids: list[str] | None
    callbacks: list | None  # Langfuse / other LangChain callbacks
    lesson_results: Annotated[list[dict], operator.add]  # fan-in reducer
    course_content: CourseContent | None
    course_assessment: CourseAssessment | None
    language: str  # Language code ('en', 'ru', or 'kk')


class LessonState(TypedDict):
    """Per-lesson state — sent to process_lesson node via Send API."""

    settings: Settings
    lesson_title: str
    objectives: list[str]
    module_title: str
    module_index: int
    lesson_index: int
    course_title: str
    doc_ids: list[str] | None
    callbacks: list | None
    language: str  # Language code ('en', 'ru', or 'kk')


# ---------------------------------------------------------------------------
# Graph nodes
# ---------------------------------------------------------------------------


def distribute_lessons(state: PipelineState) -> list[Send]:
    """Fan-out: create a Send for each lesson in the course structure."""
    structure = state["course_structure"]
    sends = []

    for mi, module in enumerate(structure.modules):
        for li, lesson in enumerate(module.lessons):
            objectives = [obj.text for obj in lesson.objectives]
            # Per-lesson doc_id routing (ADR-042): use lesson-specific IDs if specified
            lesson_doc_ids = (
                lesson.source_doc_ids
                if hasattr(lesson, "source_doc_ids") and lesson.source_doc_ids
                else state["doc_ids"]
            )
            sends.append(
                Send(
                    "process_lesson",
                    {
                        "settings": state["settings"],
                        "lesson_title": lesson.title,
                        "objectives": objectives,
                        "module_title": module.title,
                        "module_index": mi,
                        "lesson_index": li,
                        "course_title": structure.title,
                        "doc_ids": lesson_doc_ids,
                        "language": state.get(
                            "language", "en"
                        ),  # Pass language from state
                        # NOTE: callbacks=None — shared Langfuse handler causes
                        # OpenTelemetry context deadlock when used from parallel
                        # LangGraph Send coroutines (each runs in a different
                        # asyncio context, but OTel contextvars are shared).
                        "callbacks": None,
                    },
                )
            )

    logger.info("Distributing %d lessons for parallel processing", len(sends))
    return sends


async def process_lesson(state: LessonState) -> dict:
    """Process a single lesson: write content + generate assessment."""
    lesson_tag = f"[M{state['module_index']}L{state['lesson_index']}]"
    logger.info("%s Processing lesson: %s", lesson_tag, state["lesson_title"])

    # Create a per-lesson Langfuse handler to avoid OpenTelemetry context
    # deadlock that occurs when sharing a single handler across parallel coroutines.
    from scorm_agents.tracing import get_langfuse_handler

    handler = get_langfuse_handler(state["settings"])
    callbacks = [handler] if handler else None

    # Write lesson content via multi-query RAG
    logger.info("%s Starting content generation (write_lesson)...", lesson_tag)
    content = await write_lesson(
        settings=state["settings"],
        lesson_title=state["lesson_title"],
        objectives=state["objectives"],
        module_title=state["module_title"],
        course_title=state["course_title"],
        doc_ids=state["doc_ids"],
        language=state.get("language", "en"),
        callbacks=callbacks,
    )
    logger.info("%s Content generated (%d chars)", lesson_tag, len(content.content))

    # Generate assessment from written content
    logger.info("%s Starting assessment generation...", lesson_tag)
    assessment = await generate_lesson_assessment(
        settings=state["settings"],
        lesson_content=content,
        language=state.get("language", "en"),  # Pass language from state
        callbacks=callbacks,
    )
    logger.info("%s Assessment generated", lesson_tag)

    # Flush per-lesson Langfuse handler so traces are sent before coroutine ends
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
                "module_index": state["module_index"],
                "lesson_index": state["lesson_index"],
                "module_title": state["module_title"],
                "content": content.to_dict(),
                "assessment": assessment.to_dict(),
            }
        ]
    }


def assemble(state: PipelineState) -> dict:
    """Fan-in: assemble all lesson results into CourseContent + CourseAssessment."""
    structure = state["course_structure"]
    results = state["lesson_results"]

    # Group results by module
    module_map: dict[int, list[dict]] = {}
    for result in results:
        mi = result["module_index"]
        if mi not in module_map:
            module_map[mi] = []
        module_map[mi].append(result)

    # Sort within each module by lesson index
    for mi in module_map:
        module_map[mi].sort(key=lambda r: r["lesson_index"])

    # Build CourseContent
    modules = []
    assessments = []

    for mi, module in enumerate(structure.modules):
        lesson_results = module_map.get(mi, [])
        lesson_contents = [
            LessonContent.from_dict(r["content"]) for r in lesson_results
        ]
        modules.append(ModuleContent(title=module.title, lessons=lesson_contents))

        for r in lesson_results:
            assessments.append(LessonAssessment.from_dict(r["assessment"]))

    course_content = CourseContent(
        title=structure.title,
        description=structure.description,
        modules=modules,
    )

    course_assessment = CourseAssessment(assessments=assessments)

    logger.info(
        "Assembled course: %d modules, %d assessments",
        len(modules),
        len(assessments),
    )

    return {
        "course_content": course_content,
        "course_assessment": course_assessment,
    }


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------


def _build_graph() -> StateGraph:
    """Construct the LangGraph pipeline."""
    builder = StateGraph(PipelineState)

    builder.add_node("process_lesson", process_lesson)
    builder.add_node("assemble", assemble)

    # Fan-out: START → distribute_lessons (routing function) → process_lesson(s)
    builder.add_conditional_edges(START, distribute_lessons, ["process_lesson"])
    builder.add_edge("process_lesson", "assemble")
    builder.add_edge("assemble", END)

    return builder


async def run_pipeline(
    settings: Settings,
    structure: Any,
    doc_ids: list[str] | None = None,
    on_progress: ProgressCallback | None = None,
    callbacks: list | None = None,
    language: str = "en",
) -> tuple[CourseContent, CourseAssessment]:
    """Run the full content generation + assessment pipeline.

    Uses LangGraph Send API for parallel lesson processing.

    Args:
        settings: Application settings.
        structure: CourseStructure from the Architect Agent.
        doc_ids: Optional document scope filter.
        on_progress: Optional callback for structured progress events.
        callbacks: Optional LangChain callbacks.
        language: Language code ('en', 'ru', or 'kk') for localization.

    Returns:
        Tuple of (CourseContent, CourseAssessment).
    """
    tracker = create_stage_tracker(StageType.CONTENT_GENERATION, on_progress)
    total_lessons = sum(len(m.lessons) for m in structure.modules)
    tracker.start(
        f"🚀 Starting parallel content generation for {total_lessons} lessons..."
    )

    graph = _build_graph().compile()

    result = await graph.ainvoke(
        {
            "settings": settings,
            "course_structure": structure,
            "doc_ids": doc_ids,
            "callbacks": callbacks,
            "lesson_results": [],
            "course_content": None,
            "course_assessment": None,
            "language": language,
        }
    )

    course_content = result["course_content"]
    course_assessment = result["course_assessment"]

    total_mcq = sum(len(a.mcq) for a in course_assessment.assessments)
    total_tf = sum(len(a.true_false) for a in course_assessment.assessments)
    total_match = sum(len(a.matching) for a in course_assessment.assessments)
    total_q = total_mcq + total_tf + total_match
    tracker.complete(
        f"Content complete — {total_lessons} lessons, {total_q} questions",
        detail={
            "total_lessons": total_lessons,
            "total_mcq": total_mcq,
            "total_tf": total_tf,
            "total_matching": total_match,
        },
    )

    return course_content, course_assessment


# ---------------------------------------------------------------------------
# Module-aware pipeline with Question Bank integration (05-03)
# ---------------------------------------------------------------------------


async def run_module_subgraph(
    settings: Settings,
    module: Any,  # Module from architect schema
    module_index: int,
    doc_ids: list[str] | None,
    language: str,
    course_id: str,
    course_title: str = "",
) -> dict:
    """Run module sub-graph for a single module.

    Transforms PipelineState → ModuleState and invokes the module sub-graph.
    Per D-09, D-10: Lessons process in parallel, test generation waits for all.

    Args:
        settings: Application settings with question_bank_db connection.
        module: Module dataclass with title and lessons.
        module_index: Index of this module in the course.
        doc_ids: Optional document scope filter.
        language: Language code ('ru' or 'kk').
        course_id: Unique course identifier.
        course_title: Title of the parent course for RAG context.

    Returns:
        Dict with module_test and lesson_results.
    """
    from scorm_agents.pipeline.module_graph import module_graph
    from scorm_agents.pipeline.states import LessonInfo, ModuleState

    module_tag = f"[M{module_index}:{module.title}]"
    logger.info("%s Starting module sub-graph processing...", module_tag)

    # Transform lessons to LessonInfo TypedDict
    lessons: list[LessonInfo] = []
    for li, lesson in enumerate(module.lessons):
        objectives = (
            [obj.text for obj in lesson.objectives] if lesson.objectives else []
        )
        lesson_info: LessonInfo = {
            "title": lesson.title,
            "objectives": objectives,
            "lesson_index": li,
            "lesson_id": f"{course_id}_m{module_index}_l{li}",
        }
        lessons.append(lesson_info)

    # Build ModuleState
    module_state: ModuleState = {
        "settings": settings,
        "module_index": module_index,
        "module_title": module.title,
        "course_title": course_title,
        "lessons": lessons,
        "doc_ids": doc_ids,
        "language": language,
        "course_id": course_id,
        "lesson_results": [],
        "question_bank_ready": False,
        "module_test": None,
    }

    # Invoke module sub-graph
    logger.info(
        "%s Invoking module sub-graph with %d lessons...", module_tag, len(lessons)
    )
    result = await module_graph.ainvoke(module_state)

    logger.info(
        "%s Module complete: %d lessons, bank_ready=%s, test_questions=%d",
        module_tag,
        len(result.get("lesson_results", [])),
        result.get("question_bank_ready"),
        len(result.get("module_test", {}).get("questions", [])),
    )

    return {
        "module_index": module_index,
        "module_title": module.title,
        "lesson_results": result.get("lesson_results", []),
        "question_bank_ready": result.get("question_bank_ready", False),
        "module_test": result.get("module_test"),
    }


async def process_course_with_modules(
    settings: Settings,
    structure: Any,  # CourseStructure
    doc_ids: list[str] | None = None,
    on_progress: ProgressCallback | None = None,
    callbacks: list | None = None,
    language: str = "en",
) -> dict:
    """Run course generation with module-level question bank and tests.

    Per PIPE-01: Sequential generation where module tests wait for all lessons.
    Per D-09: Minimal changes to existing parallel lesson code via sub-graph pattern.

    Args:
        settings: Application settings. Must have question_bank_db set.
        structure: CourseStructure from the Architect Agent.
        doc_ids: Optional document scope filter.
        on_progress: Optional callback for structured progress events.
        callbacks: Optional LangChain callbacks (not used in parallel nodes).
        language: Language code ('en', 'ru', or 'kk') for localization.

    Returns:
        Dict with:
        - course_content: Assembled CourseContent
        - module_tests: List of module test results
        - total_lessons: Total lesson count
        - total_questions: Total questions stored in Question Bank
    """
    tracker = create_stage_tracker(StageType.CONTENT_GENERATION, on_progress)
    total_lessons = sum(len(m.lessons) for m in structure.modules)
    total_modules = len(structure.modules)

    tracker.start(
        f"🚀 Starting module-aware generation for {total_modules} modules, "
        f"{total_lessons} lessons..."
    )

    # Generate course_id for this run
    import uuid

    course_id = f"course_{uuid.uuid4().hex[:8]}"
    logger.info("Course ID: %s (%d modules)", course_id, total_modules)

    # Process all modules in parallel (vLLM handles 32+ concurrent requests)
    import asyncio

    tracker.update(
        f"Processing all {total_modules} modules in parallel...",
        detail={"total_modules": total_modules},
    )

    module_tasks = [
        run_module_subgraph(
            settings=settings,
            module=module,
            module_index=mi,
            doc_ids=doc_ids,
            language=language,
            course_id=course_id,
            course_title=structure.title,
        )
        for mi, module in enumerate(structure.modules)
    ]

    module_results = await asyncio.gather(*module_tasks)

    all_lesson_results: list[dict] = []
    all_module_tests: list[dict] = []

    for module_result in module_results:
        all_lesson_results.extend(module_result.get("lesson_results", []))
        if module_result.get("module_test"):
            all_module_tests.append(module_result["module_test"])

    # Assemble course content from lesson results
    # Group by module
    module_map: dict[int, list[dict]] = {}
    for result in all_lesson_results:
        mi = result["module_index"]
        if mi not in module_map:
            module_map[mi] = []
        module_map[mi].append(result)

    # Sort within each module
    for mi in module_map:
        module_map[mi].sort(key=lambda r: r["lesson_index"])

    # Build CourseContent
    modules = []
    for mi, module in enumerate(structure.modules):
        lesson_results = module_map.get(mi, [])
        lesson_contents = [
            LessonContent.from_dict(r["content"])
            for r in lesson_results
            if "content" in r
        ]
        modules.append(ModuleContent(title=module.title, lessons=lesson_contents))

    course_content = CourseContent(
        title=structure.title,
        description=structure.description,
        modules=modules,
    )

    # Query total questions from Question Bank
    total_stored_questions = 0
    db = getattr(settings, "question_bank_db", None)
    if db:
        try:
            import aiosqlite

            cursor = await db.execute(
                "SELECT COUNT(*) FROM questions WHERE course_id = ?",
                (course_id,),
            )
            row = await cursor.fetchone()
            total_stored_questions = row[0] if row else 0
        except Exception as e:
            logger.warning("Failed to query Question Bank count: %s", e)

    # Build legacy CourseAssessment for backward compatibility
    # Note: Individual lesson assessments now come from Question Bank
    assessments = []
    for r in all_lesson_results:
        # Create minimal assessment (full questions are in Question Bank)
        assessments.append(
            LessonAssessment(
                lesson_title=r.get("lesson_id", "Unknown"),
                mcq=[],
                true_false=[],
                matching=[],
            )
        )
    course_assessment = CourseAssessment(assessments=assessments)

    tracker.complete(
        f"Course complete — {total_lessons} lessons, {total_stored_questions} questions stored, "
        f"{len(all_module_tests)} module tests",
        detail={
            "total_lessons": total_lessons,
            "total_modules": total_modules,
            "total_stored_questions": total_stored_questions,
            "module_tests": len(all_module_tests),
        },
    )

    return {
        "course_content": course_content,
        "course_assessment": course_assessment,
        "module_tests": all_module_tests,
        "course_id": course_id,
        "total_lessons": total_lessons,
        "total_stored_questions": total_stored_questions,
    }
