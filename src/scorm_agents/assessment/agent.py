"""Assessment Agent — grounded question generation from lesson content."""

from __future__ import annotations

import json
import logging
import re
from typing import Callable

from scorm_agents.assessment.schema import (
    ASSESSMENT_JSON_SCHEMA,
    ASSESSMENT_RESPONSE_FORMAT,
    CourseAssessment,
    LessonAssessment,
)
from scorm_agents.clients.llm import create_llm
from scorm_agents.config import Settings
from scorm_agents.writer.schema import LessonContent

logger = logging.getLogger(__name__)

MAX_ASSESSMENT_RETRIES = 2  # retry up to 2 times on JSON parse failure


def _repair_brackets(json_str: str) -> str:
    """Fix bracket mismatches: } where ] expected and vice versa.

    Uses a stack to track expected closing brackets and swaps
    mismatched ones. Handles strings correctly (skips content inside quotes).
    """
    result = list(json_str)
    stack: list[tuple[str, int]] = []  # (expected_close, position)
    in_string = False
    escape = False

    for i, ch in enumerate(result):
        if escape:
            escape = False
            continue
        if ch == '\\':
            if in_string:
                escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if in_string:
            continue

        if ch == '{':
            stack.append(('}'  , i))
        elif ch == '[':
            stack.append((']', i))
        elif ch in ('}', ']'):
            if stack:
                expected, _ = stack[-1]
                if ch != expected:
                    result[i] = expected
                    logger.debug(
                        "Bracket repair: swapped %r → %r at position %d", ch, expected, i
                    )
                stack.pop()

    return ''.join(result)


def _parse_json_response(content: str) -> dict:
    """Parse JSON from LLM response with comprehensive preprocessing.

    Handles markdown code blocks, trailing commas, control characters,
    single quotes, comments, and other common LLM formatting issues.
    """
    # Try to extract from ```json code block
    match = re.search(r"```json\s*\n(.*?)\n?\s*```", content, re.DOTALL)
    if match:
        json_str = match.group(1)
    else:
        # Try to find raw JSON object/array
        # Look for outermost braces or brackets
        match = re.search(r"(\{[\s\S]*\}|\[[\s\S]*\])", content)
        if match:
            json_str = match.group(0)
        else:
            json_str = content

    # Remove JSON comments (// and /* */)
    json_str = re.sub(r"//.*?$", "", json_str, flags=re.MULTILINE)
    json_str = re.sub(r"/\*.*?\*/", "", json_str, flags=re.DOTALL)

    # Fix invalid \' escape sequences (not valid in JSON, only \" is)
    # Replace \' with plain ' — must be done BEFORE other quote processing
    json_str = json_str.replace("\\'", "'")

    # Fix unescaped double quotes inside JSON string values.
    # LLMs often produce: "text": "Он служит "лицом системы", превращая..."
    # Strategy: walk through the string tracking whether we're inside a JSON
    # string value, and replace inner unescaped " with ' (single quote).
    fixed_chars: list[str] = []
    in_string = False
    i = 0
    depth = 0  # track nesting after ':'  to detect value strings
    while i < len(json_str):
        ch = json_str[i]
        if ch == "\\" and in_string and i + 1 < len(json_str):
            # Escaped character — keep as-is
            fixed_chars.append(ch)
            fixed_chars.append(json_str[i + 1])
            i += 2
            continue
        if ch == '"':
            if not in_string:
                in_string = True
                fixed_chars.append(ch)
            else:
                # We're inside a string and hit ". Is this the closing quote?
                # Look ahead: closing quote should be followed by
                # whitespace/comma/colon/bracket/brace or EOF.
                rest = json_str[i + 1:i + 80].lstrip()
                if not rest or rest[0] in ':}]\n\r':
                    # Definitely a legitimate closing quote
                    in_string = False
                    fixed_chars.append(ch)
                elif rest[0] == ',':
                    # Could be closing quote + comma (next field),
                    # OR inner quote + comma in natural text like:
                    #   "Он как "почтальон", принимающий данные"
                    # Look past the comma to see what follows.
                    after_comma = rest[1:].lstrip()
                    if (not after_comma
                            or after_comma[0] in '"}]'
                            or after_comma[0] == '{'
                            or after_comma[0] == '['
                            or after_comma[0].isdigit()
                            or after_comma.startswith('true')
                            or after_comma.startswith('false')
                            or after_comma.startswith('null')):
                        # After comma: JSON value/key/bracket → real closing quote
                        in_string = False
                        fixed_chars.append(ch)
                    else:
                        # After comma: continuing text → inner quote
                        fixed_chars.append("'")
                else:
                    # Unescaped quote inside string value — replace with '
                    fixed_chars.append("'")
            i += 1
            continue
        fixed_chars.append(ch)
        i += 1
    json_str = "".join(fixed_chars)

    # NOTE: Previously had a single-quote-to-double-quote regex here, but it
    # conflicts with the unescaped-quote repair above (which converts inner
    # double quotes to single quotes). Removed to prevent re-breaking repaired text.

    # Multi-pass trailing comma removal to handle nested structures
    # Keep applying until no more changes
    for _ in range(5):  # Max 5 passes for deeply nested structures
        new_str = re.sub(r",(\s*[}\]])", r"\1", json_str)
        if new_str == json_str:
            break
        json_str = new_str

    # Handle NaN and Infinity values - replace with null
    json_str = re.sub(r":\s*NaN\b", ": null", json_str)
    json_str = re.sub(r":\s*Infinity\b", ": null", json_str)
    json_str = re.sub(r":\s*-Infinity\b", ": null", json_str)

    # Sanitize control characters that are invalid in JSON strings
    # Allow valid whitespace (space, tab, newline, carriage return)
    # Remove other control characters (0x00-0x1F except 0x09, 0x0A, 0x0D)
    def sanitize_control_chars(match: re.Match) -> str:
        char = match.group(0)
        code = ord(char)
        if code in (0x09, 0x0A, 0x0D):  # Tab, LF, CR are valid
            return char
        elif code < 0x20:  # Other control characters are invalid
            return ""
        return char

    json_str = re.sub(r"[\x00-\x1F]", sanitize_control_chars, json_str)

    # Bracket mismatch repair: fix } where ] expected and vice versa
    json_str = _repair_brackets(json_str)

    # Log the preprocessed content for debugging (truncated if very long)
    if len(json_str) > 500:
        logger.debug(
            "Preprocessed JSON (truncated): %s...%s", json_str[:250], json_str[-250:]
        )
    else:
        logger.debug("Preprocessed JSON: %s", json_str)

    try:
        return json.loads(json_str)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse JSON from LLM response: %s", e)
        logger.error(
            "Error location: line %s, column %s, char %s", e.lineno, e.colno, e.pos
        )
        # Log the problematic section around the error
        if hasattr(e, "pos") and e.pos is not None:
            start = max(0, e.pos - 200)
            end = min(len(json_str), e.pos + 200)
            logger.error("Content around error: %r", json_str[start:end])
        logger.debug("Raw content: %r", content)
        raise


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
    language: str = "en",
    callbacks: list | None = None,
) -> LessonAssessment:
    """Generate grounded assessment questions for a single lesson.

    Returns a LessonAssessment with MCQ, True/False, and Matching questions.
    Questions are grounded in lesson content.
    Uses vLLM guided_json for guaranteed valid JSON output.
    """
    from scorm_agents.translations import get_language_name, get_text

    # Get localized terminology for prompts
    tf_label = get_text("terminology.true_false_statements", lang=language)
    mcq_label = get_text("terminology.single_choice", lang=language)
    matching_label = get_text("terminology.matching_question", lang=language)

    system_prompt = f"""You are an assessment designer. Create questions based ONLY on the provided lesson content. Every correct answer must be verifiable from the lesson text. Write ALL assessment content in the TARGET LANGUAGE: {language}. If the lesson content is in a different language, translate questions and answers appropriately while maintaining accuracy.

Output valid JSON matching the schema."""

    user_prompt = f"""Create assessment questions for this lesson.

**Lesson**: {lesson_content.title}

**Target Language**: {language} ({get_language_name(language)})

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

    # Create LLM with OpenAI-standard response_format for guaranteed valid JSON
    llm = create_llm(
        settings,
        response_format=ASSESSMENT_RESPONSE_FORMAT,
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

    # Parse guaranteed-valid JSON (with preprocessing for robustness)
    # Retry once on JSON parse failure with fresh LLM call
    for attempt in range(MAX_ASSESSMENT_RETRIES + 1):
        try:
            data = _parse_json_response(response.content)
            break
        except json.JSONDecodeError:
            if attempt < MAX_ASSESSMENT_RETRIES:
                logger.warning(
                    "Assessment JSON parse failed for '%s' — retrying (attempt %d/%d)",
                    lesson_content.title,
                    attempt + 1,
                    MAX_ASSESSMENT_RETRIES,
                )
                response = await llm.ainvoke(
                    [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    config=config,
                )
            else:
                raise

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
    language: str = "en",
) -> CourseAssessment:
    """Generate assessments for all lessons in a course.

    Iterates sequentially (parallelism is in Plan 4.3).

    Args:
        settings: Application settings.
        course_content: Generated course content with source chunks.
        on_progress: Optional callback for progress updates.
        language: Language code ('ru' or 'kk') for question generation.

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

            assessment = await generate_lesson_assessment(settings, lesson, language=language)
            assessments.append(assessment)

    return CourseAssessment(assessments=assessments)
