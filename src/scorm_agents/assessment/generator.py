"""3-pass iterative question generation with context accumulation per D-06, D-07."""

from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from scorm_agents.assessment.schema import (
    ASSESSMENT_RESPONSE_FORMAT,
    LessonAssessment,
    MCQQuestion,
    MatchingQuestion,
    TrueFalseQuestion,
)
from scorm_agents.clients.llm import create_llm
from scorm_agents.errors import LLMError, retry_async
from scorm_agents.question_bank.schema import (
    MCQOption,
    MatchingPair,
    Question,
)
from scorm_agents.translations import get_language_name

if TYPE_CHECKING:
    from scorm_agents.config import Settings
    from scorm_agents.writer.schema import LessonContent

logger = logging.getLogger(__name__)

MAX_GENERATION_RETRIES = 2

QUALITY_RATING_PROMPT = """
After generating the question, rate its quality on a scale of 1-5:
- 5 = Excellent: clear, unambiguous, directly tests the learning objective
- 4 = Good: clear, tests the objective with minor phrasing issues
- 3 = Acceptable: tests the objective but has some ambiguity
- 2 = Poor: confusing or doesn't clearly test the objective
- 1 = Invalid: broken, nonsensical, or completely off-topic

Return quality_score as a float between 1.0 and 5.0.
"""


def _build_context_block(previous_questions_text: list[str]) -> str:
    """Build context block from previously generated questions.

    Args:
        previous_questions_text: List of truncated question texts from previous passes.

    Returns:
        Formatted context block for LLM prompt, or empty string if no previous questions.
    """
    if not previous_questions_text:
        return ""

    context_lines = ["Previously generated questions (DO NOT duplicate these):"]
    for q_text in previous_questions_text:
        # Truncate to 100 chars as per spec
        truncated = q_text[:100] + "..." if len(q_text) > 100 else q_text
        context_lines.append(f"- {truncated}")

    return "\n".join(context_lines)


def _build_generation_prompt(
    pass_num: int,
    lesson_content: "LessonContent",
    language: str,
    previous_questions_text: list[str],
    total_passes: int = 3,
) -> tuple[str, str]:
    """Build system and user prompts for a generation pass.

    Args:
        pass_num: Current pass number (1-based).
        lesson_content: Lesson content with title and body.
        language: Language code ('en', 'ru', or 'kk').
        previous_questions_text: Context from previous passes.
        total_passes: Total number of passes in this run.

    Returns:
        Tuple of (system_prompt, user_prompt).
    """
    context_block = _build_context_block(previous_questions_text)

    lang_name = get_language_name(language)

    system_prompt = f"""You are an assessment designer. Create questions based ONLY on the provided lesson content. Every correct answer must be verifiable from the lesson text.

CRITICAL LANGUAGE REQUIREMENT: ALL text you produce — questions, options, statements, matching pairs, explanations — MUST be written EXCLUSIVELY in {lang_name} ({language}). Not a single word in any other language. If the lesson content is in a different language, translate everything to {lang_name}. This is a strict, non-negotiable requirement.

Output valid JSON matching the schema."""

    context_section = f"\n\n{context_block}" if context_block else ""

    # Add quality rating instruction on the final pass (per D-12, D-13)
    quality_instruction = ""
    if pass_num >= total_passes:
        quality_instruction = f"""

{QUALITY_RATING_PROMPT}"""

    user_prompt = f"""Create assessment questions for this lesson.

**Lesson**: {lesson_content.title}

**MANDATORY Output Language**: {language} ({lang_name}) — ALL text MUST be in {lang_name}. Zero other languages allowed.

**Content**:
{lesson_content.content[:4000]}

Pass {pass_num} of {total_passes}.{context_section}{quality_instruction}

Generate DIFFERENT questions covering various aspects:
- 3-5 MCQ questions (4 options each, exactly 1 correct)
- 2-3 True/False statements
- 1-2 Matching questions with 4-6 pairs each

Ensure questions test different concepts than previous passes.
Output JSON matching the assessment schema exactly.
- true_false items must have "statement" (string) and "is_true" (boolean true/false)
- mcq options must have "is_correct" as boolean true/false
- matching must have "instruction" (string) and "pairs" with "left" and "right" as strings
- Include quality_score field (float 1.0-5.0) for each question
- REMINDER: Every single piece of text MUST be in {lang_name}."""

    return system_prompt, user_prompt


def _parse_llm_questions(
    data: dict,
) -> tuple[
    list[MCQQuestion], list[TrueFalseQuestion], list[MatchingQuestion], list[float]
]:
    """Parse LLM response dict into typed question lists with quality scores.

    Args:
        data: Parsed JSON dict from LLM response.

    Returns:
        Tuple of (mcq_list, tf_list, matching_list, quality_scores).
        quality_scores is a parallel list with score for each question in order.
    """
    mcq_list = []
    tf_list = []
    matching_list = []
    quality_scores = []

    # Helper to extract quality score from question data
    def extract_quality_score(q_data: dict) -> float:
        score = q_data.get("quality_score", 3.0)
        # Clamp to valid range
        try:
            score = float(score)
            return max(1.0, min(5.0, score))
        except (TypeError, ValueError):
            return 3.0

    # Parse MCQ questions
    for mcq_data in data.get("mcq", []):
        try:
            question = MCQQuestion.from_dict(mcq_data)
            if question:
                mcq_list.append(question)
                quality_scores.append(extract_quality_score(mcq_data))
        except (KeyError, TypeError) as e:
            logger.warning("Failed to parse MCQ question: %s", e)

    # Parse True/False questions
    for tf_data in data.get("true_false", []):
        try:
            question = TrueFalseQuestion.from_dict(tf_data)
            if question:
                tf_list.append(question)
                quality_scores.append(extract_quality_score(tf_data))
        except (KeyError, TypeError) as e:
            logger.warning("Failed to parse True/False question: %s", e)
            logger.warning("Failed to parse True/False question: %s", e)

    # Parse Matching questions
    for matching_data in data.get("matching", []):
        try:
            question = MatchingQuestion.from_dict(matching_data)
            if question:
                matching_list.append(question)
                quality_scores.append(extract_quality_score(matching_data))
        except (KeyError, TypeError) as e:
            logger.warning("Failed to parse Matching question: %s", e)

    return mcq_list, tf_list, matching_list, quality_scores


def _deduplicate_exact(questions: list[Question]) -> list[Question]:
    """Remove questions with identical question_text values.

    Keeps the first occurrence of each question text.

    Args:
        questions: List of Question objects.

    Returns:
        List with exact duplicates removed.
    """
    seen_texts: set[str] = set()
    unique_questions: list[Question] = []

    for question in questions:
        # Normalize text for comparison (lowercase, strip whitespace)
        normalized = question.question_text.lower().strip()
        if normalized not in seen_texts:
            seen_texts.add(normalized)
            unique_questions.append(question)
        else:
            logger.debug(
                "Deduplicating exact duplicate question: %s...",
                question.question_text[:50],
            )

    if len(unique_questions) < len(questions):
        logger.info(
            "Removed %d exact duplicate questions (%d → %d)",
            len(questions) - len(unique_questions),
            len(questions),
            len(unique_questions),
        )

    return unique_questions


def _convert_to_question_bank_format(
    mcq_list: list[MCQQuestion],
    tf_list: list[TrueFalseQuestion],
    matching_list: list[MatchingQuestion],
    lesson_id: str,
    module_id: str,
    course_id: str,
    generation_pass: int,
    quality_scores: list[float] | None = None,
) -> tuple[list[Question], dict[str, list[MCQOption]], dict[str, list[MatchingPair]]]:
    """Convert assessment questions to Question Bank format with quality scores.

    Args:
        mcq_list: List of MCQ questions from LLM.
        tf_list: List of True/False questions from LLM.
        matching_list: List of Matching questions from LLM.
        lesson_id: Lesson identifier.
        module_id: Module identifier.
        course_id: Course identifier.
        generation_pass: Pass number (1, 2, or 3).
        quality_scores: Optional list of quality scores parallel to question order.

    Returns:
        Tuple of (questions, mcq_options_map, matching_pairs_map).
    """
    questions: list[Question] = []
    mcq_options_map: dict[str, list[MCQOption]] = {}
    matching_pairs_map: dict[str, list[MatchingPair]] = {}

    created_at = datetime.now(timezone.utc).isoformat()

    # Flatten all questions to iterate with quality scores
    all_input_questions: list[tuple[str, object]] = []
    for q in mcq_list:
        all_input_questions.append(("mcq", q))
    for q in tf_list:
        all_input_questions.append(("tf", q))
    for q in matching_list:
        all_input_questions.append(("matching", q))

    # Iterate with quality scores
    for idx, (q_type, q_obj) in enumerate(all_input_questions):
        question_id = str(uuid.uuid4())

        # Get quality score (default 3.0 if not available)
        quality_score = 3.0
        if quality_scores and idx < len(quality_scores):
            quality_score = quality_scores[idx]
        elif hasattr(q_obj, "quality_score"):
            quality_score = q_obj.quality_score

        if q_type == "mcq":
            # Convert MCQ question
            mcq = q_obj  # type: ignore

            # Find the correct option
            correct_option_id = None
            options: list[MCQOption] = []

            for opt_idx, opt in enumerate(mcq.options):
                option_id = str(uuid.uuid4())
                option = MCQOption(
                    option_id=option_id,
                    question_id=question_id,
                    option_text=opt.text,
                    is_correct=opt.is_correct,
                    display_order=opt_idx,
                )
                options.append(option)
                if opt.is_correct:
                    correct_option_id = option_id

            # Create question with actual quality score
            question = Question(
                question_id=question_id,
                lesson_id=lesson_id,
                module_id=module_id,
                course_id=course_id,
                question_type="mcq",
                difficulty="medium",
                quality_score=quality_score,
                question_text=mcq.question,
                correct_answer=correct_option_id or "",
                created_at=created_at,
                used_in_tests=0,
                generation_pass=generation_pass,
            )

            questions.append(question)
            mcq_options_map[question_id] = options

        elif q_type == "tf":
            # Convert True/False question
            tf = q_obj  # type: ignore

            question = Question(
                question_id=question_id,
                lesson_id=lesson_id,
                module_id=module_id,
                course_id=course_id,
                question_type="true_false",
                difficulty="medium",
                quality_score=quality_score,
                question_text=tf.statement,
                correct_answer="true" if tf.is_true else "false",
                created_at=created_at,
                used_in_tests=0,
                generation_pass=generation_pass,
            )

            questions.append(question)

        elif q_type == "matching":
            # Convert Matching question
            matching = q_obj  # type: ignore

            # Create pairs
            pairs: list[MatchingPair] = []
            pair_order_data: list[dict] = []

            for pair_idx, pair in enumerate(matching.pairs):
                pair_id = str(uuid.uuid4())
                mp = MatchingPair(
                    pair_id=pair_id,
                    question_id=question_id,
                    left_text=pair.left,
                    right_text=pair.right,
                    display_order=pair_idx,
                )
                pairs.append(mp)
                pair_order_data.append({"left": pair.left, "right": pair.right})

            # Keep answers out of visible question_text. Matching pairs are stored
            # separately in matching_pairs and correct_answer.
            question_text = matching.instruction.strip()

            question = Question(
                question_id=question_id,
                lesson_id=lesson_id,
                module_id=module_id,
                course_id=course_id,
                question_type="matching",
                difficulty="medium",
                quality_score=quality_score,
                question_text=question_text,
                correct_answer=json.dumps(pair_order_data, ensure_ascii=False),
                created_at=created_at,
                used_in_tests=0,
                generation_pass=generation_pass,
            )

            questions.append(question)
            matching_pairs_map[question_id] = pairs

    return questions, mcq_options_map, matching_pairs_map


@retry_async(max_retries=2, backoff=1.0)
async def _generate_single_pass(
    settings: "Settings",
    lesson_content: "LessonContent",
    language: str,
    pass_num: int,
    previous_questions_text: list[str],
    total_passes: int = 3,
) -> tuple[
    list[MCQQuestion],
    list[TrueFalseQuestion],
    list[MatchingQuestion],
    list[float] | None,
]:
    """Generate questions for a single pass.

    Args:
        settings: Application settings.
        lesson_content: Lesson content with title and body.
        language: Language code ('ru' or 'kk').
        pass_num: Current pass number (1, 2, or 3).
        previous_questions_text: Context from previous passes.

    Returns:
        Tuple of (mcq_list, tf_list, matching_list, quality_scores).
        quality_scores is None for passes 1-2, list of floats for pass 3.

    Raises:
        LLMError: If generation fails after retries.
    """
    system_prompt, user_prompt = _build_generation_prompt(
        pass_num, lesson_content, language, previous_questions_text, total_passes
    )

    llm = create_llm(
        settings,
        response_format=ASSESSMENT_RESPONSE_FORMAT,
    )

    response = await llm.ainvoke(
        [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ]
    )

    # Parse JSON response
    from scorm_agents.assessment.agent import _parse_json_response

    try:
        data = _parse_json_response(response.content)
    except json.JSONDecodeError as e:
        logger.error("Failed to parse JSON response for pass %d: %s", pass_num, e)
        raise LLMError(f"JSON parse failed for pass {pass_num}") from e

    # Parse into typed questions with quality scores
    mcq_list, tf_list, matching_list, quality_scores = _parse_llm_questions(data)

    logger.info(
        "Pass %d generated: %d MCQ, %d TF, %d Matching",
        pass_num,
        len(mcq_list),
        len(tf_list),
        len(matching_list),
    )

    # Return quality scores only on the final pass
    if pass_num >= total_passes:
        return mcq_list, tf_list, matching_list, quality_scores
    return mcq_list, tf_list, matching_list, None


async def generate_lesson_questions_3pass(
    settings: "Settings",
    lesson_content: "LessonContent",
    language: str,
    lesson_id: str,
    module_id: str,
    course_id: str,
) -> tuple[list[Question], dict[str, list[MCQOption]], dict[str, list[MatchingPair]]]:
    """Generate comprehensive question bank for a lesson using 3-pass strategy.

    Per D-06, D-07: Each pass sees previous questions to avoid duplication.
    Target: 18-30 questions total (9-15 MCQ, 6-9 True/False, 3-6 Matching).

    Args:
        settings: Application settings.
        lesson_content: Lesson content with title and body.
        language: Language code ('ru' or 'kk').
        lesson_id: Unique lesson identifier.
        module_id: Module identifier.
        course_id: Course identifier.

    Returns:
        Tuple of:
        - questions: List of Question objects with all metadata
        - mcq_options_map: Dict mapping question_id to MCQOption list
        - matching_pairs_map: Dict mapping question_id to MatchingPair list

    Raises:
        LLMError: If any pass fails after retries.
    """
    all_questions: list[Question] = []
    all_mcq_options: dict[str, list[MCQOption]] = {}
    all_matching_pairs: dict[str, list[MatchingPair]] = {}

    previous_questions_text: list[str] = []

    total_passes = max(1, getattr(settings, "assessment_passes", 1))

    for pass_num in range(1, total_passes + 1):
        logger.info(
            "Starting pass %d/%d for lesson '%s' (%s)",
            pass_num,
            total_passes,
            lesson_content.title,
            lesson_id,
        )

        # Generate questions for this pass
        mcq_list, tf_list, matching_list, quality_scores = await _generate_single_pass(
            settings=settings,
            lesson_content=lesson_content,
            language=language,
            pass_num=pass_num,
            previous_questions_text=previous_questions_text,
            total_passes=total_passes,
        )

        # Convert to Question Bank format with metadata and quality scores
        questions, mcq_options_map, matching_pairs_map = (
            _convert_to_question_bank_format(
                mcq_list=mcq_list,
                tf_list=tf_list,
                matching_list=matching_list,
                lesson_id=lesson_id,
                module_id=module_id,
                course_id=course_id,
                generation_pass=pass_num,
                quality_scores=quality_scores,
            )
        )

        # Add to accumulator
        all_questions.extend(questions)
        all_mcq_options.update(mcq_options_map)
        all_matching_pairs.update(matching_pairs_map)

        # Add question texts to context for next pass
        for question in questions:
            previous_questions_text.append(question.question_text)

        logger.info(
            "Pass %d complete: %d questions generated", pass_num, len(questions)
        )

    # Deduplicate exact matches across all passes
    all_questions = _deduplicate_exact(all_questions)

    # Filter options/pairs for deduplicated questions
    kept_ids = {q.question_id for q in all_questions}
    all_mcq_options = {
        qid: opts for qid, opts in all_mcq_options.items() if qid in kept_ids
    }
    all_matching_pairs = {
        qid: pairs for qid, pairs in all_matching_pairs.items() if qid in kept_ids
    }

    total_mcq = sum(1 for q in all_questions if q.question_type == "mcq")
    total_tf = sum(1 for q in all_questions if q.question_type == "true_false")
    total_matching = sum(1 for q in all_questions if q.question_type == "matching")

    logger.info(
        "%d-pass generation complete for '%s': %d total (%d MCQ, %d TF, %d Matching)",
        total_passes,
        lesson_content.title,
        len(all_questions),
        total_mcq,
        total_tf,
        total_matching,
    )

    return all_questions, all_mcq_options, all_matching_pairs
