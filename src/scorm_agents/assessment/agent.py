"""Assessment Agent — grounded question generation from lesson content."""

from __future__ import annotations

import json
import logging
from typing import Callable

from scorm_agents.assessment.schema import (
    ASSESSMENT_JSON_SCHEMA,
    CourseAssessment,
    LessonAssessment,
)
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import Settings
from scorm_agents.writer.schema import LessonContent

logger = logging.getLogger(__name__)


def _validate_assessment(assessment: LessonAssessment) -> list[str]:
    """Validate assessment structure. Returns list of issues found."""
    issues = []

    # Check MCQ: exactly one correct answer per question
    for i, mcq in enumerate(assessment.mcq):
        correct_count = sum(1 for o in mcq.options if o.is_correct)
        if correct_count != 1:
            issues.append(
                f"MCQ #{i + 1}: has {correct_count} correct answers (expected 1)"
            )

    # Check Matching: no duplicate left or right values
    for i, mq in enumerate(assessment.matching):
        lefts = [p.left for p in mq.pairs]
        rights = [p.right for p in mq.pairs]
        if len(lefts) != len(set(lefts)):
            issues.append(f"Matching #{i + 1}: duplicate left values")
        if len(rights) != len(set(rights)):
            issues.append(f"Matching #{i + 1}: duplicate right values")

    return issues


async def generate_lesson_assessment(
    settings: Settings,
    lesson_content: LessonContent,
    language: str = "ru",
    callbacks: list | None = None,
) -> LessonAssessment:
    """Generate grounded assessment questions for a single lesson.

    Returns a LessonAssessment with MCQ, True/False, and Matching questions.
    Questions are grounded in lesson content.
    Uses vLLM guided_json for guaranteed valid JSON output.
    """
    from scorm_agents.translations import get_text

    # Get localized terminology for prompts
    tf_label = get_text("terminology.true_false_statements", lang=language)
    mcq_label = get_text("terminology.single_choice", lang=language)
    matching_label = get_text("terminology.matching_question", lang=language)

    system_prompt = f"""You are an assessment designer. Create questions based ONLY on the provided lesson content. Every correct answer must be verifiable from the lesson text. Write ALL assessment content in the TARGET LANGUAGE: {language}. If the lesson content is in a different language, translate questions and answers appropriately while maintaining accuracy.

Output valid JSON matching the schema."""

    user_prompt = f"""Create assessment questions for this lesson.

**Lesson**: {lesson_content.title}

**Target Language**: {language} ({"Russian" if language == "ru" else "Kazakh"})

**Content**:
{lesson_content.content[:8000]}

Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct answer)
- 2-3 {tf_label} (clear true/false statements about the content, with is_true as boolean true/false)
- 1 {matching_label} with:
  - "instruction": brief description of what to match (e.g., "Match terms with their definitions")
  - "pairs": 4-6 pairs of related concepts with "left" and "right" values

IMPORTANT: Write all questions and answers in {language} language. If content is in different language, translate appropriately while maintaining accuracy. Output must match the JSON schema exactly:
- true_false items must have "statement" (string) and "is_true" (boolean true/false), NOT translated strings
- mcq options must have "is_correct" as boolean true/false
- matching must have "instruction" (string describing the matching task) and "pairs" with "left" and "right" as strings"""

    # Create LLM with guided_json for guaranteed schema-compliant output
    llm = create_llm(
        settings,
        guided_json=ASSESSMENT_JSON_SCHEMA,
        callbacks=callbacks,
    )
    config = {"callbacks": callbacks} if callbacks else {}

    # Single invocation — vLLM guarantees valid JSON via guided_json
    response = await llm.ainvoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        config=config,
    )

    # Parse guaranteed-valid JSON
    data = json.loads(response.content)
    assessment = LessonAssessment.from_dict(
        {"lesson_title": lesson_content.title, **data}
    )

    # Validate structure (logic errors only — JSON is guaranteed valid)
    issues = _validate_assessment(assessment)
    if issues:
        logger.warning(
            "Assessment validation issues for '%s': %s",
            lesson_content.title,
            issues,
        )

    return assessment


async def generate_course_assessment(
    settings: Settings,
    course_content: "CourseContent",
    on_progress: Callable[[str], None] | None = None,
) -> CourseAssessment:
    """Generate assessments for all lessons in a course.

    Iterates sequentially (parallelism is in Plan 4.3).

    Args:
        settings: Application settings.
        course_content: Generated course content with source chunks.
        on_progress: Optional callback for progress updates.

    Returns:
        CourseAssessment with assessments for all lessons.
    """
    from scorm_agents.writer.schema import CourseContent  # noqa: F811

    assessments = []
    total_lessons = sum(len(m.lessons) for m in course_content.modules)
    lesson_num = 0

    for module in course_content.modules:
        for lesson in module.lessons:
            lesson_num += 1
            if on_progress:
                on_progress(
                    f"📝 Generating assessment {lesson_num}/{total_lessons}: {lesson.title}"
                )

            assessment = await generate_lesson_assessment(settings, lesson)
            assessments.append(assessment)

    return CourseAssessment(assessments=assessments)
