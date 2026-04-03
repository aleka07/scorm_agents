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
