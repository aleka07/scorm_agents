"""Assessment Agent — grounded question generation from lesson content."""

from __future__ import annotations

import json
import logging
from typing import Callable

from scorm_agents.errors import retry_async

from scorm_agents.assessment.schema import (
    CourseAssessment,
    LessonAssessment,
    MatchingPair,
    MatchingQuestion,
    MCQOption,
    MCQQuestion,
    TrueFalseQuestion,
)
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import Settings
from scorm_agents.writer.schema import LessonContent

logger = logging.getLogger(__name__)

ASSESSMENT_SCHEMA = """{
  "mcq": [
    {
      "question": "Question text?",
      "options": [
        {"text": "Option A", "is_correct": false},
        {"text": "Option B", "is_correct": true},
        {"text": "Option C", "is_correct": false},
        {"text": "Option D", "is_correct": false}
      ],
      "explanation": "Why B is correct, referencing the source."
    }
  ],
  "true_false": [
    {
      "statement": "Statement text.",
      "is_true": true,
      "explanation": "Why this is true, referencing the source."
    }
  ],
  "matching": [
    {
      "instruction": "Match the items on the left with the items on the right.",
      "pairs": [
        {"left": "Term 1", "right": "Definition 1"},
        {"left": "Term 2", "right": "Definition 2"}
      ]
    }
  ]
}"""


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


def _parse_assessment_json(data: dict, lesson_title: str) -> LessonAssessment:
    """Parse raw JSON dict into a LessonAssessment."""
    mcqs = []
    for q in data.get("mcq", []):
        if not isinstance(q, dict):
            continue
        options = []
        for o in q.get("options", []):
            if isinstance(o, dict) and "text" in o:
                options.append(
                    MCQOption(
                        text=o["text"], is_correct=bool(o.get("is_correct", False))
                    )
                )
        if options and "question" in q:
            mcqs.append(
                MCQQuestion(
                    question=q["question"],
                    options=options,
                    explanation=q.get("explanation", ""),
                )
            )

    tfs = []
    for q in data.get("true_false", []):
        if not isinstance(q, dict):
            continue
        if "statement" in q and "is_true" in q:
            tfs.append(
                TrueFalseQuestion(
                    statement=q["statement"],
                    is_true=bool(q["is_true"]),
                    explanation=q.get("explanation", ""),
                )
            )

    matchings = []
    for q in data.get("matching", []):
        if not isinstance(q, dict):
            continue
        pairs = []
        for p in q.get("pairs", []):
            if isinstance(p, dict) and "left" in p and "right" in p:
                pairs.append(MatchingPair(left=p["left"], right=p["right"]))
        if pairs:
            matchings.append(
                MatchingQuestion(
                    instruction=q.get("instruction", "Match the items."),
                    pairs=pairs,
                )
            )

    return LessonAssessment(
        lesson_title=lesson_title,
        mcq=mcqs,
        true_false=tfs,
        matching=matchings,
    )


async def generate_lesson_assessment(
    settings: Settings,
    lesson_content: LessonContent,
    language: str = "ru",
    callbacks: list | None = None,
) -> LessonAssessment:
    """Generate grounded assessment questions for a single lesson.

    Returns a LessonAssessment with MCQ, True/False, and Matching questions.
    Questions are grounded in lesson content.
    Includes validation with one retry on structural errors.
    """
    from scorm_agents.translations import get_text

    # Get localized terminology for prompts
    tf_label = get_text("terminology.true_false_statements", lang=language)
    mcq_label = get_text("terminology.single_choice", lang=language)
    matching_label = get_text("terminology.matching_question", lang=language)

    system_prompt = """You are an assessment designer. Create questions based ONLY on the provided lesson content. Every correct answer must be verifiable from the lesson text. Write in the SAME LANGUAGE as the lesson content.

Output ONLY valid JSON matching the provided schema. No markdown fences, no explanations outside the JSON."""

    user_prompt = f"""Create assessment questions for this lesson.

**Lesson**: {lesson_content.title}

**Content**:
{lesson_content.content[:8000]}

Generate:
- 3-5 {mcq_label} questions (4 options each, exactly ONE correct answer)
- 2-3 {tf_label} (clear true/false statements about the content)
- 1 {matching_label} (4-6 pairs of related concepts)

Use the following terminology:
- For true/false questions: Use "{get_text("assessment.true", lang=language)}" and "{get_text("assessment.false", lang=language)}" as answer labels
- For multiple choice: Label options as A, B, C, D
- For matching: Use letters (A, B, C...) for left column and numbers (1, 2, 3...) for right column

Output format (JSON only):
{ASSESSMENT_SCHEMA}"""

    llm = create_llm(settings, callbacks=callbacks)
    config = {"callbacks": callbacks} if callbacks else {}

    @retry_async(max_retries=3, backoff=1.0)
    async def _invoke_assessment_llm(messages: list[dict]) -> object:
        return await llm.ainvoke(messages, config=config)

    for attempt in range(2):
        response = await _invoke_assessment_llm(
            [
                {"role": "system", "content": system_prompt},
                {
                    "role": "user",
                    "content": user_prompt
                    if attempt == 0
                    else _retry_prompt(user_prompt, issues),
                },
            ]
        )

        try:
            content = response.content.strip()
            # Strip markdown code fences if present
            if content.startswith("```"):
                lines = content.split("\n")
                content = "\n".join(lines[1:])
                if content.endswith("```"):
                    content = content[:-3]
                content = content.strip()

            data = json.loads(content)
            assessment = _parse_assessment_json(data, lesson_content.title)

            # Validate
            issues = _validate_assessment(assessment)
            if not issues:
                return assessment

            if attempt == 0:
                logger.warning(
                    "Assessment validation issues for '%s' (retrying): %s",
                    lesson_content.title,
                    issues,
                )
                continue
            else:
                logger.warning(
                    "Assessment validation issues for '%s' (keeping with issues): %s",
                    lesson_content.title,
                    issues,
                )
                return assessment

        except (json.JSONDecodeError, KeyError, TypeError, AttributeError) as e:
            logger.warning(
                "Failed to parse assessment JSON for '%s' (attempt %d): %s",
                lesson_content.title,
                attempt + 1,
                e,
            )
            issues = [f"JSON parse error: {e}"]
            if attempt == 1:
                # Return empty assessment on final failure
                return LessonAssessment(lesson_title=lesson_content.title)

    # Should not reach here, but just in case
    return LessonAssessment(lesson_title=lesson_content.title)


def _retry_prompt(original_prompt: str, issues: list[str]) -> str:
    """Build a corrective retry prompt."""
    issues_text = "\n".join(f"- {issue}" for issue in issues)
    return f"""{original_prompt}

IMPORTANT: Your previous attempt had the following issues:
{issues_text}

Please fix these issues. Ensure:
- Each MCQ has EXACTLY one correct option (is_correct: true)
- Matching questions have NO duplicate left or right values
- Output is valid JSON"""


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
