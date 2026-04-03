"""Jinja2 lesson renderer — converts lesson data to HTML via template."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Callable

import jinja2
import markdown

from scorm_agents.assessment.schema import LessonAssessment
from scorm_agents.writer.schema import LessonContent

# Template directory (sibling to this file)
_TEMPLATE_DIR = Path(__file__).parent / "templates"


def _prepare_ui_strings(language: str) -> dict[str, str]:
    """Prepare all UI strings for template rendering.

    Translates terminology and UI labels to the target language.

    Args:
        language: Language code ('ru' or 'kk')

    Returns:
        Dictionary of translated UI strings for template
    """
    from scorm_agents.translations import get_text

    return {
        # Headings
        "learning_objectives_heading": get_text(
            "terminology.learning_objectives", lang=language
        ),
        "knowledge_check_heading": get_text(
            "terminology.knowledge_check", lang=language
        ),
        # Assessment type badges
        "mcq_badge": get_text("terminology.single_choice", lang=language),
        "true_false_badge": get_text("terminology.true_false", lang=language),
        "matching_badge": get_text("terminology.matching", lang=language),
        # Assessment UI
        "check_answers_btn": get_text("terminology.check_answers", lang=language),
        "correct_label": get_text("terminology.correct", lang=language),
        "incorrect_label": get_text("terminology.incorrect", lang=language),
        "score_label": get_text("terminology.score", lang=language),
        "select_placeholder": get_text("terminology.select_option", lang=language),
    }


def _apply_smart_justification(html_content: str) -> str:
    """Apply smart justification to long paragraphs in HTML content.

    Paragraphs with 100+ characters get the 'long-paragraph' CSS class
    for text-align: justify. Shorter paragraphs remain left-aligned.

    Args:
        html_content: HTML string containing lesson content

    Returns:
        HTML with long-paragraph classes added where appropriate
    """
    import re

    # Pattern to match paragraph tags with their content
    # This adds class to <p> tags that don't already have one
    def add_class_if_long(match: re.Match) -> str:
        content = match.group(1)
        # Strip HTML tags for character counting
        text_only = re.sub(r"<[^>]+>", "", content)
        if len(text_only) >= 100:
            return f'<p class="long-paragraph">{content}</p>'
        return f"<p>{content}</p>"

    # Replace <p>...</p> tags, preserving content
    return re.sub(r"<p>(.*?)</p>", add_class_if_long, html_content, flags=re.DOTALL)


def create_renderer() -> Callable:
    """Create and return a lesson HTML rendering function.

    The returned callable matches the `HtmlRenderer` signature expected
    by `packager.package_course()`.

    Returns:
        A function:
            (lesson_content, lesson_assessment, lesson_index, module_index,
             course_title, mastery_score, total_lessons, language) -> str
    """
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=False,  # We control the HTML output
    )
    template = env.get_template("lesson.html.j2")

    md = markdown.Markdown(
        extensions=["tables", "fenced_code", "codehilite", "toc"],
        extension_configs={
            "codehilite": {"css_class": "highlight", "guess_lang": False},
        },
    )

    def render(
        lesson_content: LessonContent,
        lesson_assessment: LessonAssessment,
        lesson_index: int,
        module_index: int,
        course_title: str,
        mastery_score: int,
        total_lessons: int,
        language: str = "ru",
    ) -> str:
        """Render a single lesson SCO page.

        Args:
            lesson_content: Lesson markdown body + objectives.
            lesson_assessment: Assessment questions for this lesson.
            lesson_index: 0-based index within the module.
            module_index: 0-based index of the module.
            course_title: Course title for the header.
            mastery_score: Pass threshold (0-100).
            total_lessons: Total number of lessons in the course.
            language: Language code ('ru' or 'kk'), defaults to 'ru'.

        Returns:
            Complete HTML string for the lesson SCO page.
        """
        # Convert markdown content to HTML
        md.reset()
        content_html = md.convert(lesson_content.content)

        # Apply smart justification to long paragraphs
        justified_content = _apply_smart_justification(content_html)

        # Prepare UI strings for localization
        ui_strings = _prepare_ui_strings(language)

        # Prepare assessment data for the template
        has_assessment = bool(
            lesson_assessment.mcq
            or lesson_assessment.true_false
            or lesson_assessment.matching
        )

        assessment_data = _prepare_assessment_data(lesson_assessment)
        answers_json = json.dumps(
            _build_answer_key(lesson_assessment), ensure_ascii=False
        )

        return template.render(
            course_title=course_title,
            lesson_title=lesson_content.title,
            module_index=module_index,
            lesson_index=lesson_index,
            objectives=lesson_content.objectives,
            content_html=justified_content,
            has_assessment=has_assessment,
            assessment_data=assessment_data,
            answers_json=answers_json,
            mastery_score=mastery_score,
            total_lessons=total_lessons,
            **ui_strings,
        )

    return render


def _prepare_assessment_data(assessment: LessonAssessment) -> dict:
    """Prepare assessment data for the Jinja2 template.

    Shuffles matching question right-side options for interactivity.
    """
    mcq_list = []
    for q in assessment.mcq:
        mcq_list.append(
            {
                "question": q.question,
                "options": [{"text": o.text} for o in q.options],
            }
        )

    tf_list = []
    for q in assessment.true_false:
        tf_list.append(
            {
                "statement": q.statement,
            }
        )

    matching_list = []
    for q in assessment.matching:
        rights = [p.right for p in q.pairs]
        shuffled = list(rights)
        random.shuffle(shuffled)
        matching_list.append(
            {
                "instruction": q.instruction,
                "pairs": [{"left": p.left, "right": p.right} for p in q.pairs],
                "shuffled_rights": shuffled,
            }
        )

    return {
        "mcq": mcq_list,
        "true_false": tf_list,
        "matching": matching_list,
    }


def _build_answer_key(assessment: LessonAssessment) -> list[dict]:
    """Build the JSON answer key for client-side grading.

    Returns a list of answer objects in question display order:
    MCQ → True/False → Matching (matching the template rendering order).
    """
    answers = []

    for q in assessment.mcq:
        correct_idx = next((i for i, o in enumerate(q.options) if o.is_correct), 0)
        answers.append(
            {
                "type": "mcq",
                "correct": correct_idx,
                "explanation": q.explanation,
            }
        )

    for q in assessment.true_false:
        answers.append(
            {
                "type": "tf",
                "correct": "true" if q.is_true else "false",
                "explanation": q.explanation,
            }
        )

    for q in assessment.matching:
        answers.append(
            {
                "type": "matching",
                "correct": [p.right for p in q.pairs],
                "explanation": "",
            }
        )

    return answers


def _prepare_test_ui_strings(language: str) -> dict[str, str]:
    """Prepare all UI strings for test template rendering.

    Translates test-specific terminology and UI labels to the target language.

    Args:
        language: Language code ('ru' or 'kk')

    Returns:
        Dictionary of translated UI strings for test template
    """
    from scorm_agents.translations import get_text

    return {
        # Instructions and labels
        "instructions_heading": get_text(
            "terminology.test_instructions", lang=language, default="Test Instructions"
        ),
        "passing_score_text": get_text(
            "terminology.passing_score", lang=language, default="Passing Score"
        ),
        "question_label": get_text(
            "terminology.question", lang=language, default="Question"
        ),
        "true_label": get_text("terminology.true", lang=language, default="True"),
        "false_label": get_text("terminology.false", lang=language, default="False"),
        "select_placeholder": get_text(
            "terminology.select_option", lang=language, default="Select..."
        ),
        "submit_button": get_text(
            "terminology.submit_test", lang=language, default="Submit Test"
        ),
        # Results
        "results_heading": get_text(
            "terminology.test_results", lang=language, default="Test Results"
        ),
        "pass_status": get_text("terminology.passed", lang=language, default="PASSED"),
        "fail_status": get_text(
            "terminology.failed", lang=language, default="NOT PASSED"
        ),
        "correct_label": get_text(
            "terminology.correct", lang=language, default="Correct"
        ),
        "incorrect_label": get_text(
            "terminology.incorrect", lang=language, default="Incorrect"
        ),
        "review_heading": get_text(
            "terminology.question_review", lang=language, default="Question Review"
        ),
    }


async def _prepare_test_assessment_data(questions: list, db) -> list[dict]:
    """Prepare assessment data for the test template with database lookup.

    Fetches MCQ options and matching pairs from database and formats
    them for the Jinja2 template.

    Args:
        questions: List of Question objects from Question Bank
        db: Database connection for fetching options/pairs

    Returns:
        List of formatted question data for template
    """
    from scorm_agents.question_bank.db import get_mcq_options, get_matching_pairs

    formatted = []

    for idx, q in enumerate(questions):
        q_data = {
            "index": idx,
            "type": q.question_type,
            "text": q.question_text,
        }

        if q.question_type == "mcq":
            # Fetch MCQ options from database
            options = await get_mcq_options(db, q.question_id)
            q_data["options"] = [{"text": opt.option_text} for opt in options]

        elif q.question_type == "matching":
            # Fetch matching pairs from database
            pairs = await get_matching_pairs(db, q.question_id)
            q_data["pairs"] = [
                {"left": p.left_text, "right": p.right_text} for p in pairs
            ]
            # Get all right-side values for dropdown options
            q_data["all_rights"] = [p.right_text for p in pairs]

        # True/False needs no additional data

        formatted.append(q_data)

    return formatted


def _build_test_answer_key(questions: list) -> list[dict]:
    """Build the JSON answer key for client-side grading from Question Bank data.

    Args:
        questions: List of Question objects from Question Bank

    Returns:
        List of answer objects for JavaScript scoring
    """
    from scorm_agents.question_bank.schema import Question

    answers = []

    for idx, q in enumerate(questions):
        ans = {"type": q.question_type}

        if q.question_type == "mcq":
            # correct_answer contains the option_id or index
            # Parse as index if it's numeric
            try:
                ans["correct"] = int(q.correct_answer)
            except (ValueError, TypeError):
                # If not numeric, default to first option
                ans["correct"] = 0

        elif q.question_type == "true_false":
            ans["correct"] = (
                q.correct_answer.lower()
                if isinstance(q.correct_answer, str)
                else "true"
            )

        elif q.question_type == "matching":
            # correct_answer contains JSON of pairs
            try:
                import json

                ans["correct"] = json.loads(q.correct_answer)
            except (json.JSONDecodeError, TypeError):
                # Fallback to empty list
                ans["correct"] = []

        # Add short text for review
        ans["shortText"] = (
            q.question_text[:50] + "..."
            if len(q.question_text) > 50
            else q.question_text
        )

        answers.append(ans)

    return answers


async def render_test(
    questions: list,
    test_title: str,
    course_title: str,
    db,
    mastery_score: int = 80,
    language: str = "ru",
    test_type: str = "module",
) -> str:
    """Render an assessment SCO page (module test or final test).

    Args:
        questions: Selected questions from Question Bank (10 for module, 20 for final)
        test_title: Title displayed in header (e.g., "Module 1 Test" or "Final Test")
        course_title: Course title for context
        db: Database connection for fetching MCQ options and matching pairs
        mastery_score: Passing score (default 80)
        language: Language code ('ru' or 'kk')
        test_type: "module" or "final" for template differentiation

    Returns:
        Complete HTML string for the test SCO page.
    """
    import json
    import jinja2

    # Create Jinja2 environment and load test template
    env = jinja2.Environment(
        loader=jinja2.FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=False,
    )
    template = env.get_template("test.html.j2")

    # Prepare UI strings for localization
    ui_strings = _prepare_test_ui_strings(language)

    # Prepare question data (fetch options/pairs from DB)
    questions_data = await _prepare_test_assessment_data(questions, db)

    # Build answer key for client-side grading
    answers_json = json.dumps(_build_test_answer_key(questions), ensure_ascii=False)

    # Build test info text
    question_count = len(questions)
    if language == "ru":
        test_info_text = f"Всего вопросов: {question_count}"
        instructions_text = f"Ответьте на все вопросы. Для прохождения теста необходимо набрать не менее {mastery_score}% правильных ответов."
    elif language == "kk":
        test_info_text = f"Барлық сұрақтар: {question_count}"
        instructions_text = f"Барлық сұрақтарға жауап беріңіз. Тестті тапсыру үшін кемінде {mastery_score}% дұрыс жауап жинау қажет."
    else:
        test_info_text = f"Total questions: {question_count}"
        instructions_text = f"Answer all questions. To pass the test, you need at least {mastery_score}% correct answers."

    return template.render(
        course_title=course_title,
        test_title=test_title,
        test_info_text=test_info_text,
        instructions_text=instructions_text,
        questions=questions_data,
        answers_json=answers_json,
        mastery_score=mastery_score,
        language=language,
        test_type=test_type,
        **ui_strings,
    )
