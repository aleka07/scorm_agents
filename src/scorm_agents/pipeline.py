"""LangGraph pipeline — parallel lesson processing via Send API fan-out."""

from __future__ import annotations

import logging
import operator
from typing import Annotated, Any, Callable, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send

from scorm_agents.assessment.agent import generate_lesson_assessment
from scorm_agents.assessment.schema import CourseAssessment, LessonAssessment
from scorm_agents.config import Settings
from scorm_agents.writer.agent import write_lesson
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
    lesson_results: Annotated[list[dict], operator.add]  # fan-in reducer
    course_content: CourseContent | None
    course_assessment: CourseAssessment | None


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
                        "doc_ids": state["doc_ids"],
                    },
                )
            )

    logger.info("Distributing %d lessons for parallel processing", len(sends))
    return sends


async def process_lesson(state: LessonState) -> dict:
    """Process a single lesson: write content + generate assessment."""
    logger.info("Processing lesson: %s", state["lesson_title"])

    # Write lesson content via multi-query RAG
    content = await write_lesson(
        settings=state["settings"],
        lesson_title=state["lesson_title"],
        objectives=state["objectives"],
        module_title=state["module_title"],
        course_title=state["course_title"],
        doc_ids=state["doc_ids"],
    )

    # Generate assessment from written content
    assessment = await generate_lesson_assessment(
        settings=state["settings"],
        lesson_content=content,
    )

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

    builder.add_node("distribute_lessons", distribute_lessons)
    builder.add_node("process_lesson", process_lesson)
    builder.add_node("assemble", assemble)

    builder.add_edge(START, "distribute_lessons")
    builder.add_conditional_edges("distribute_lessons", distribute_lessons, ["process_lesson"])
    builder.add_edge("process_lesson", "assemble")
    builder.add_edge("assemble", END)

    return builder


async def run_pipeline(
    settings: Settings,
    structure: Any,
    doc_ids: list[str] | None = None,
    on_progress: Callable[[str], None] | None = None,
) -> tuple[CourseContent, CourseAssessment]:
    """Run the full content generation + assessment pipeline.

    Uses LangGraph Send API for parallel lesson processing.

    Args:
        settings: Application settings.
        structure: CourseStructure from the Architect Agent.
        doc_ids: Optional document scope filter.
        on_progress: Optional callback for progress updates.

    Returns:
        Tuple of (CourseContent, CourseAssessment).
    """
    total_lessons = sum(len(m.lessons) for m in structure.modules)
    if on_progress:
        on_progress(f"🚀 Starting parallel content generation for {total_lessons} lessons...")

    graph = _build_graph().compile()

    result = await graph.ainvoke(
        {
            "settings": settings,
            "course_structure": structure,
            "doc_ids": doc_ids,
            "lesson_results": [],
            "course_content": None,
            "course_assessment": None,
        }
    )

    course_content = result["course_content"]
    course_assessment = result["course_assessment"]

    if on_progress:
        total_mcq = sum(len(a.mcq) for a in course_assessment.assessments)
        total_tf = sum(len(a.true_false) for a in course_assessment.assessments)
        total_match = sum(len(a.matching) for a in course_assessment.assessments)
        on_progress(
            f"✅ Generated {total_lessons} lessons, "
            f"{total_mcq} MCQ + {total_tf} T/F + {total_match} matching questions"
        )

    return course_content, course_assessment
