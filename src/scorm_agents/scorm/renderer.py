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
        language: Language code ('en', 'ru', or 'kk')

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
        # Navigation
        "nav_previous": get_text("terminology.previous_lesson", lang=language),
        "nav_next": get_text("terminology.next_lesson", lang=language),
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
        prev_file: str | None = None,
        next_file: str | None = None,
        language: str = "en",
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
            prev_file: Filename of previous lesson (for navigation).
            next_file: Filename of next lesson (for navigation).
            language: Language code ('en', 'ru', or 'kk'), defaults to 'en'.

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
            "assessment_test.test_instructions", lang=language
        ),
        "passing_score_text": get_text(
            "assessment_test.passing_score", lang=language
        ),
        "question_label": get_text(
            "assessment_test.question_label", lang=language
        ),
        "true_label": get_text("assessment_test.true_label", lang=language),
        "false_label": get_text("assessment_test.false_label", lang=language),
        "select_placeholder": get_text(
            "assessment_test.select_option", lang=language
        ),
        "submit_button": get_text(
            "assessment_test.submit_test", lang=language
        ),
        # Results
        "results_heading": get_text(
            "assessment_test.result", lang=language
        ),
        "pass_status": get_text("assessment_test.test_passed", lang=language),
        "fail_status": get_text(
            "assessment_test.test_failed", lang=language
        ),
        "correct_label": get_text(
            "terminology.correct", lang=language
        ),
        "incorrect_label": get_text(
            "terminology.incorrect", lang=language
        ),
        "review_heading": get_text(
            "assessment_test.review_answers", lang=language
        ),
    }


async def _prepare_test_assessment_data(questions: list, db) -> list[dict]:
    """Prepare assessment data for the test template with database lookup.

    Fetches MCQ options and matching pairs from database and formats
    them for the Jinja2 template.  MCQ options are shuffled to prevent
    the correct answer from always being in the same position.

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
            # Shuffle options to randomize correct answer position
            shuffled = list(options)
            random.shuffle(shuffled)
            q_data["options"] = [{"text": opt.option_text} for opt in shuffled]
            # Store shuffled order for answer key alignment
            q_data["_shuffled_options"] = shuffled

        elif q.question_type == "matching":
            # Fetch matching pairs from database
            pairs = await get_matching_pairs(db, q.question_id)
            q_data["text"] = _clean_matching_question_text(q.question_text, pairs)
            q_data["pairs"] = [
                {"left": p.left_text, "right": p.right_text} for p in pairs
            ]
            # Shuffle right-side values for dropdown options
            rights = [p.right_text for p in pairs]
            shuffled_rights = list(rights)
            random.shuffle(shuffled_rights)
            q_data["all_rights"] = shuffled_rights

        # True/False needs no additional data

        formatted.append(q_data)

    return formatted


def _clean_matching_question_text(question_text: str, pairs: list) -> str:
    """Remove leaked matching answers from legacy question_text values."""
    text = (question_text or "").strip()
    if not text:
        return text

    earliest_pair_pos: int | None = None
    for pair in pairs:
        left = getattr(pair, "left_text", "")
        right = getattr(pair, "right_text", "")
        if not left or not right:
            continue

        left_pos = text.find(left)
        right_pos = text.find(right)
        if left_pos >= 0 and right_pos > left_pos:
            earliest_pair_pos = (
                left_pos
                if earliest_pair_pos is None
                else min(earliest_pair_pos, left_pos)
            )

    if earliest_pair_pos is not None:
        cleaned = text[:earliest_pair_pos].strip(" \t\r\n:-—–")
        if cleaned:
            return cleaned

    first_line = next(
        (line.strip() for line in text.splitlines() if line.strip()), text
    )
    return first_line


async def _build_test_answer_key(
    questions: list, questions_data: list[dict], db
) -> list[dict]:
    """Build the JSON answer key for client-side grading from Question Bank data.

    Uses the shuffled options from _prepare_test_assessment_data to find
    the correct index AFTER shuffling, so the answer key matches the
    displayed order exactly.

    Args:
        questions: List of Question objects from Question Bank
        questions_data: Prepared question data from _prepare_test_assessment_data
            (contains _shuffled_options for MCQs)
        db: Database connection for fallback lookups

    Returns:
        List of answer objects for JavaScript scoring
    """
    import json as _json

    from scorm_agents.question_bank.db import get_mcq_options, get_matching_pairs

    answers = []

    for idx, q in enumerate(questions):
        ans = {"type": q.question_type}
        q_data = questions_data[idx] if idx < len(questions_data) else {}

        if q.question_type == "mcq":
            # Use the shuffled options stored during _prepare_test_assessment_data
            shuffled_opts = q_data.get("_shuffled_options")
            if shuffled_opts:
                # Find the correct option index in the shuffled order
                correct_idx = next(
                    (i for i, opt in enumerate(shuffled_opts) if opt.is_correct),
                    0,
                )
                ans["correct"] = correct_idx
                # Add explanation: show the correct option text
                correct_opt = shuffled_opts[correct_idx]
                ans["explanation"] = correct_opt.option_text
            else:
                # Fallback: fetch from DB directly
                options = await get_mcq_options(db, q.question_id)
                # correct_answer stores the option_id of the correct option
                correct_idx = next(
                    (i for i, opt in enumerate(options) if opt.is_correct),
                    0,
                )
                ans["correct"] = correct_idx
                if options and correct_idx < len(options):
                    ans["explanation"] = options[correct_idx].option_text
                else:
                    ans["explanation"] = ""

        elif q.question_type == "true_false":
            ans["correct"] = (
                q.correct_answer.lower()
                if isinstance(q.correct_answer, str)
                else "true"
            )
            # Explanation: show the correct boolean
            ans["explanation"] = (
                "True / Верно" if ans["correct"] == "true" else "False / Неверно"
            )

        elif q.question_type == "matching":
            # correct_answer stores JSON of pairs: [{"left":"...","right":"..."},...]
            # JS template compares against flat right-side strings from <select>
            try:
                parsed = _json.loads(q.correct_answer)
                # Extract ONLY right-side values as flat strings
                ans["correct"] = [p["right"] for p in parsed]
            except (_json.JSONDecodeError, TypeError, KeyError):
                # Fallback: fetch from DB
                pairs = await get_matching_pairs(db, q.question_id)
                ans["correct"] = [p.right_text for p in pairs]
            ans["explanation"] = ""

        # Add the visible prompt for review; for matching this may differ from
        # legacy question_text because old rows stored answer pairs there.
        display_text = q_data.get("text", q.question_text)
        ans["shortText"] = (
            display_text[:80] + "..." if len(display_text) > 80 else display_text
        )

        answers.append(ans)

    return answers


async def render_test(
    questions: list,
    test_title: str,
    course_title: str,
    db,
    mastery_score: int = 80,
    language: str = "en",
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

    # Build answer key for client-side grading (async — uses shuffled options)
    answer_key = await _build_test_answer_key(questions, questions_data, db)
    answers_json = json.dumps(answer_key, ensure_ascii=False)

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
