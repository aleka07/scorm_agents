"""Tests for 3-pass question generation per QBANK-02."""

from __future__ import annotations

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from scorm_agents.assessment.generator import (
    _build_context_block,
    _build_generation_prompt,
    _convert_to_question_bank_format,
    _deduplicate_exact,
    generate_lesson_questions_3pass,
)
from scorm_agents.assessment.schema import MatchingPair, MatchingQuestion
from scorm_agents.question_bank.schema import Question
from scorm_agents.writer.schema import LessonContent


@pytest.mark.asyncio
async def test_generate_lesson_questions_3pass_returns_18_to_30_questions():
    """
    Verify: 3-pass generation produces 18-30 questions per lesson.

    Expected: Returns list with length between 18 and 30 inclusive.
    Implementation: generate_lesson_questions_3pass() in assessment/generator.py.
    """
    # Mock settings
    settings = MagicMock()
    settings.llm_model = "test-model"
    settings.llm_base_url = "http://test"
    settings.llm_api_key = "test-key"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 2000
    settings.llm_timeout = 60
    settings.llm_enable_thinking = False

    # Create lesson content
    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1", "Objective 2"],
        content="This is test lesson content with enough information to generate questions. "
        * 50,
        source_chunks=["chunk1", "chunk2"],
    )

    # Create different mock responses for each pass to simulate 3-pass generation
    def create_mock_response(pass_num):
        mock_response = MagicMock()
        mock_response.content = f"""{{
            "mcq": [
                {{
                    "question": "Pass {pass_num} MCQ 1?",
                    "options": [
                        {{"text": "Option A", "is_correct": true}},
                        {{"text": "Option B", "is_correct": false}},
                        {{"text": "Option C", "is_correct": false}},
                        {{"text": "Option D", "is_correct": false}}
                    ],
                    "explanation": "Test explanation"
                }},
                {{
                    "question": "Pass {pass_num} MCQ 2?",
                    "options": [
                        {{"text": "Option A", "is_correct": false}},
                        {{"text": "Option B", "is_correct": true}},
                        {{"text": "Option C", "is_correct": false}},
                        {{"text": "Option D", "is_correct": false}}
                    ],
                    "explanation": "Test explanation"
                }},
                {{
                    "question": "Pass {pass_num} MCQ 3?",
                    "options": [
                        {{"text": "Option A", "is_correct": false}},
                        {{"text": "Option B", "is_correct": false}},
                        {{"text": "Option C", "is_correct": true}},
                        {{"text": "Option D", "is_correct": false}}
                    ],
                    "explanation": "Test explanation"
                }}
            ],
            "true_false": [
                {{"statement": "Pass {pass_num} Statement 1 is true", "is_true": true, "explanation": "Test"}},
                {{"statement": "Pass {pass_num} Statement 2 is false", "is_true": false, "explanation": "Test"}}
            ],
            "matching": [
                {{
                    "instruction": "Pass {pass_num} Match items",
                    "pairs": [
                        {{"left": "Pass {pass_num} Item A", "right": "Pass {pass_num} Definition A"}},
                        {{"left": "Pass {pass_num} Item B", "right": "Pass {pass_num} Definition B"}},
                        {{"left": "Pass {pass_num} Item C", "right": "Pass {pass_num} Definition C"}},
                        {{"left": "Pass {pass_num} Item D", "right": "Pass {pass_num} Definition D"}}
                    ]
                }}
            ]
        }}"""
        return mock_response

    with patch("scorm_agents.assessment.generator.create_llm") as mock_create_llm:
        mock_llm = AsyncMock()
        # Return different response for each call (3 passes)
        mock_llm.ainvoke = AsyncMock(
            side_effect=[
                create_mock_response(1),
                create_mock_response(2),
                create_mock_response(3),
            ]
        )
        mock_create_llm.return_value = mock_llm

        # Generate questions
        questions, mcq_options, matching_pairs = await generate_lesson_questions_3pass(
            settings=settings,
            lesson_content=lesson_content,
            language="ru",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
        )

    # Verify: 18-30 questions (3 passes × (3+2+1) = 18 minimum)
    # Note: With different question texts per pass, deduplication won't remove any
    assert 18 <= len(questions) <= 30, f"Expected 18-30 questions, got {len(questions)}"


def test_matching_question_text_does_not_include_answers():
    """Matching question_text should not expose left/right answer pairs."""
    matching = MatchingQuestion(
        instruction="Match terms with their definitions.",
        pairs=[
            MatchingPair(left="Term A", right="Definition A"),
            MatchingPair(left="Term B", right="Definition B"),
        ],
    )

    questions, _, matching_pairs = _convert_to_question_bank_format(
        mcq_list=[],
        tf_list=[],
        matching_list=[matching],
        lesson_id="lesson-1",
        module_id="module-1",
        course_id="course-1",
        generation_pass=1,
    )

    question = questions[0]
    assert question.question_text == "Match terms with their definitions."
    assert "Definition A" not in question.question_text
    assert matching_pairs[question.question_id][0].right_text == "Definition A"


@pytest.mark.asyncio
async def test_generation_pass_field_set_correctly():
    """
    Verify: Each question has generation_pass field set to 1, 2, or 3.

    Expected: Pass 1 questions have generation_pass=1, etc.
    Implementation: generation_pass assigned in each iteration.
    """
    # Mock settings
    settings = MagicMock()
    settings.llm_model = "test-model"
    settings.llm_base_url = "http://test"
    settings.llm_api_key = "test-key"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 2000
    settings.llm_timeout = 60
    settings.llm_enable_thinking = False

    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content " * 100,
    )

    # Mock LLM response with distinct questions per pass
    def create_mock_response(pass_num):
        response = MagicMock()
        response.content = f"""{{
            "mcq": [
                {{
                    "question": "Pass {pass_num} MCQ 1?",
                    "options": [
                        {{"text": "Option A", "is_correct": true}},
                        {{"text": "Option B", "is_correct": false}},
                        {{"text": "Option C", "is_correct": false}},
                        {{"text": "Option D", "is_correct": false}}
                    ],
                    "explanation": "Test"
                }}
            ],
            "true_false": [
                {{"statement": "Pass {pass_num} TF 1", "is_true": true, "explanation": "Test"}}
            ],
            "matching": [
                {{
                    "instruction": "Pass {pass_num} matching",
                    "pairs": [
                        {{"left": "A", "right": "1"}},
                        {{"left": "B", "right": "2"}}
                    ]
                }}
            ]
        }}"""
        return response

    with patch("scorm_agents.assessment.generator.create_llm") as mock_create_llm:
        mock_llm = AsyncMock()
        # Return different response for each call
        mock_llm.ainvoke = AsyncMock(
            side_effect=[
                create_mock_response(1),
                create_mock_response(2),
                create_mock_response(3),
            ]
        )
        mock_create_llm.return_value = mock_llm

        questions, _, _ = await generate_lesson_questions_3pass(
            settings=settings,
            lesson_content=lesson_content,
            language="ru",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
        )

    # Group questions by generation_pass
    pass_counts = {1: 0, 2: 0, 3: 0}
    for q in questions:
        assert q.generation_pass in [1, 2, 3], (
            f"Invalid generation_pass: {q.generation_pass}"
        )
        pass_counts[q.generation_pass] += 1

    # Each pass should generate some questions
    assert pass_counts[1] > 0, "Pass 1 should generate questions"
    assert pass_counts[2] > 0, "Pass 2 should generate questions"
    assert pass_counts[3] > 0, "Pass 3 should generate questions"


@pytest.mark.asyncio
async def test_pass_1_generates_without_context():
    """
    Verify: Pass 1 generates questions without previous context.

    Expected: Prompt to LLM does not include "Previously generated" section.
    Implementation: Pass 1 context_block is empty string.
    """
    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content",
    )

    system_prompt, user_prompt = _build_generation_prompt(
        pass_num=1,
        lesson_content=lesson_content,
        language="ru",
        previous_questions_text=[],  # Empty for pass 1
    )

    # Verify no "Previously generated" section in pass 1 prompt
    assert "Previously generated" not in user_prompt, (
        "Pass 1 should not have context block"
    )
    assert "Pass 1 of 3" in user_prompt, "Should indicate pass 1"


@pytest.mark.asyncio
async def test_pass_2_includes_pass_1_context():
    """
    Verify: Pass 2 prompt includes truncated text of pass 1 questions.

    Expected: Prompt contains "Previously generated questions" with pass 1 excerpts.
    Implementation: previous_questions_text passed to pass 2 prompt builder.
    """
    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content",
    )

    # Simulate questions from pass 1
    previous_questions = [
        "What is the main concept of this lesson about testing?",
        "How does the system handle multiple choice questions?",
    ]

    system_prompt, user_prompt = _build_generation_prompt(
        pass_num=2,
        lesson_content=lesson_content,
        language="ru",
        previous_questions_text=previous_questions,
    )

    # Verify context block includes pass 1 questions
    assert "Previously generated questions" in user_prompt, (
        "Pass 2 should have context block"
    )
    assert "DO NOT duplicate these" in user_prompt, "Should include duplicate warning"
    assert "What is the main concept" in user_prompt, (
        "Should include pass 1 question text"
    )
    assert "Pass 2 of 3" in user_prompt, "Should indicate pass 2"


@pytest.mark.asyncio
async def test_pass_3_includes_passes_1_and_2_context():
    """
    Verify: Pass 3 prompt includes context from both previous passes.

    Expected: Prompt contains truncated excerpts from passes 1 and 2.
    Implementation: previous_questions_text accumulates across passes.
    """
    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content",
    )

    # Simulate questions from passes 1 and 2
    previous_questions = [
        "Pass 1 question about testing concepts",
        "Another pass 1 question about validation",
        "Pass 2 question about context accumulation",
        "Another pass 2 question about deduplication",
    ]

    system_prompt, user_prompt = _build_generation_prompt(
        pass_num=3,
        lesson_content=lesson_content,
        language="ru",
        previous_questions_text=previous_questions,
    )

    # Verify context block includes all previous questions
    assert "Previously generated questions" in user_prompt, (
        "Pass 3 should have context block"
    )
    assert "Pass 1 question" in user_prompt or "Pass 1 questi..." in user_prompt
    assert "Pass 2 question" in user_prompt or "Pass 2 questi..." in user_prompt
    assert "Pass 3 of 3" in user_prompt, "Should indicate pass 3"


@pytest.mark.asyncio
async def test_mcq_count_9_to_15_total():
    """
    Verify: Total MCQ count across all passes is 9-15.

    Expected: 3-5 MCQ per pass × 3 passes = 9-15 total.
    Implementation: Each pass generates 3-5 MCQ per D-07.
    """
    # Mock settings
    settings = MagicMock()
    settings.llm_model = "test-model"
    settings.llm_base_url = "http://test"
    settings.llm_api_key = "test-key"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 2000
    settings.llm_timeout = 60
    settings.llm_enable_thinking = False

    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content " * 100,
    )

    # Create different mock responses with distinct questions per pass
    def create_mock_response(pass_num):
        mock_response = MagicMock()
        mock_response.content = f"""{{
            "mcq": [
                {{
                    "question": "Pass {pass_num} MCQ 1?",
                    "options": [
                        {{"text": "A", "is_correct": true}},
                        {{"text": "B", "is_correct": false}},
                        {{"text": "C", "is_correct": false}},
                        {{"text": "D", "is_correct": false}}
                    ],
                    "explanation": "Test"
                }},
                {{
                    "question": "Pass {pass_num} MCQ 2?",
                    "options": [
                        {{"text": "A", "is_correct": false}},
                        {{"text": "B", "is_correct": true}},
                        {{"text": "C", "is_correct": false}},
                        {{"text": "D", "is_correct": false}}
                    ],
                    "explanation": "Test"
                }},
                {{
                    "question": "Pass {pass_num} MCQ 3?",
                    "options": [
                        {{"text": "A", "is_correct": false}},
                        {{"text": "B", "is_correct": false}},
                        {{"text": "C", "is_correct": true}},
                        {{"text": "D", "is_correct": false}}
                    ],
                    "explanation": "Test"
                }}
            ],
            "true_false": [
                {{"statement": "Pass {pass_num} TF 1", "is_true": true, "explanation": "Test"}},
                {{"statement": "Pass {pass_num} TF 2", "is_true": false, "explanation": "Test"}}
            ],
            "matching": [
                {{
                    "instruction": "Pass {pass_num} matching",
                    "pairs": [
                        {{"left": "A", "right": "1"}},
                        {{"left": "B", "right": "2"}}
                    ]
                }}
            ]
        }}"""
        return mock_response

    with patch("scorm_agents.assessment.generator.create_llm") as mock_create_llm:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(
            side_effect=[
                create_mock_response(1),
                create_mock_response(2),
                create_mock_response(3),
            ]
        )
        mock_create_llm.return_value = mock_llm

        questions, _, _ = await generate_lesson_questions_3pass(
            settings=settings,
            lesson_content=lesson_content,
            language="ru",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
        )

    # Count MCQ questions
    mcq_count = sum(1 for q in questions if q.question_type == "mcq")

    # Verify: 9-15 MCQ total (3-5 per pass × 3 passes)
    assert 9 <= mcq_count <= 15, f"Expected 9-15 MCQ, got {mcq_count}"


@pytest.mark.asyncio
async def test_true_false_count_6_to_9_total():
    """
    Verify: Total True/False count across all passes is 6-9.

    Expected: 2-3 TF per pass × 3 passes = 6-9 total.
    Implementation: Each pass generates 2-3 True/False per D-07.
    """
    # Mock settings
    settings = MagicMock()
    settings.llm_model = "test-model"
    settings.llm_base_url = "http://test"
    settings.llm_api_key = "test-key"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 2000
    settings.llm_timeout = 60
    settings.llm_enable_thinking = False

    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content " * 100,
    )

    # Create different mock responses with distinct questions per pass
    def create_mock_response(pass_num):
        mock_response = MagicMock()
        mock_response.content = f"""{{
            "mcq": [
                {{
                    "question": "Pass {pass_num} MCQ 1?",
                    "options": [
                        {{"text": "A", "is_correct": true}},
                        {{"text": "B", "is_correct": false}},
                        {{"text": "C", "is_correct": false}},
                        {{"text": "D", "is_correct": false}}
                    ],
                    "explanation": "Test"
                }}
            ],
            "true_false": [
                {{"statement": "Pass {pass_num} TF 1", "is_true": true, "explanation": "Test"}},
                {{"statement": "Pass {pass_num} TF 2", "is_true": false, "explanation": "Test"}}
            ],
            "matching": [
                {{
                    "instruction": "Pass {pass_num} matching",
                    "pairs": [
                        {{"left": "A", "right": "1"}},
                        {{"left": "B", "right": "2"}}
                    ]
                }}
            ]
        }}"""
        return mock_response

    with patch("scorm_agents.assessment.generator.create_llm") as mock_create_llm:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(
            side_effect=[
                create_mock_response(1),
                create_mock_response(2),
                create_mock_response(3),
            ]
        )
        mock_create_llm.return_value = mock_llm

        questions, _, _ = await generate_lesson_questions_3pass(
            settings=settings,
            lesson_content=lesson_content,
            language="ru",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
        )

    # Count True/False questions
    tf_count = sum(1 for q in questions if q.question_type == "true_false")

    # Verify: 6-9 TF total (2-3 per pass × 3 passes)
    assert 6 <= tf_count <= 9, f"Expected 6-9 True/False, got {tf_count}"


@pytest.mark.asyncio
async def test_matching_count_3_to_6_total():
    """
    Verify: Total Matching count across all passes is 3-6.

    Expected: 1-2 Matching per pass × 3 passes = 3-6 total.
    Implementation: Each pass generates 1-2 Matching per D-07.
    """
    # Mock settings
    settings = MagicMock()
    settings.llm_model = "test-model"
    settings.llm_base_url = "http://test"
    settings.llm_api_key = "test-key"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 2000
    settings.llm_timeout = 60
    settings.llm_enable_thinking = False

    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content " * 100,
    )

    # Create different mock responses with distinct questions per pass
    def create_mock_response(pass_num):
        mock_response = MagicMock()
        mock_response.content = f"""{{
            "mcq": [
                {{
                    "question": "Pass {pass_num} MCQ 1?",
                    "options": [
                        {{"text": "A", "is_correct": true}},
                        {{"text": "B", "is_correct": false}},
                        {{"text": "C", "is_correct": false}},
                        {{"text": "D", "is_correct": false}}
                    ],
                    "explanation": "Test"
                }}
            ],
            "true_false": [
                {{"statement": "Pass {pass_num} TF 1", "is_true": true, "explanation": "Test"}}
            ],
            "matching": [
                {{
                    "instruction": "Pass {pass_num} Match items",
                    "pairs": [
                        {{"left": "Pass {pass_num} A", "right": "Pass {pass_num} 1"}},
                        {{"left": "Pass {pass_num} B", "right": "Pass {pass_num} 2"}},
                        {{"left": "Pass {pass_num} C", "right": "Pass {pass_num} 3"}},
                        {{"left": "Pass {pass_num} D", "right": "Pass {pass_num} 4"}}
                    ]
                }}
            ]
        }}"""
        return mock_response

    with patch("scorm_agents.assessment.generator.create_llm") as mock_create_llm:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(
            side_effect=[
                create_mock_response(1),
                create_mock_response(2),
                create_mock_response(3),
            ]
        )
        mock_create_llm.return_value = mock_llm

        questions, _, _ = await generate_lesson_questions_3pass(
            settings=settings,
            lesson_content=lesson_content,
            language="ru",
            lesson_id="lesson-1",
            module_id="module-1",
            course_id="course-1",
        )

    # Count Matching questions
    matching_count = sum(1 for q in questions if q.question_type == "matching")

    # Verify: 3-6 Matching total (1-2 per pass × 3 passes)
    assert 3 <= matching_count <= 6, f"Expected 3-6 Matching, got {matching_count}"


@pytest.mark.asyncio
async def test_no_exact_duplicate_questions():
    """
    Verify: No two questions have identical question_text (exact deduplication).

    Expected: All question_text values in result are unique.
    Implementation: _deduplicate_exact() removes exact duplicates.
    """
    # Create questions with some duplicates
    questions = [
        Question(
            question_id="q1",
            lesson_id="l1",
            module_id="m1",
            course_id="c1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="What is testing?",
            correct_answer="opt1",
            created_at="2024-01-01T00:00:00Z",
            used_in_tests=0,
            generation_pass=1,
        ),
        Question(
            question_id="q2",
            lesson_id="l1",
            module_id="m1",
            course_id="c1",
            question_type="true_false",
            difficulty="medium",
            quality_score=3.0,
            question_text="Testing is important.",
            correct_answer="true",
            created_at="2024-01-01T00:00:00Z",
            used_in_tests=0,
            generation_pass=1,
        ),
        Question(
            question_id="q3",
            lesson_id="l1",
            module_id="m1",
            course_id="c1",
            question_type="mcq",
            difficulty="medium",
            quality_score=3.0,
            question_text="What is testing?",  # Duplicate!
            correct_answer="opt2",
            created_at="2024-01-01T00:00:00Z",
            used_in_tests=0,
            generation_pass=2,
        ),
        Question(
            question_id="q4",
            lesson_id="l1",
            module_id="m1",
            course_id="c1",
            question_type="matching",
            difficulty="medium",
            quality_score=3.0,
            question_text="Match the concepts.",
            correct_answer='[{"l":"a","r":"1"}]',
            created_at="2024-01-01T00:00:00Z",
            used_in_tests=0,
            generation_pass=2,
        ),
    ]

    # Deduplicate
    unique = _deduplicate_exact(questions)

    # Verify: 4 questions → 3 unique (one duplicate removed)
    assert len(unique) == 3, f"Expected 3 unique questions, got {len(unique)}"

    # Verify the duplicate was removed (kept first occurrence)
    question_texts = [q.question_text for q in unique]
    assert "What is testing?" in question_texts
    assert "Testing is important." in question_texts
    assert "Match the concepts." in question_texts
    assert question_texts.count("What is testing?") == 1


@pytest.mark.asyncio
async def test_invalid_json_response_handling():
    """
    Verify: Invalid LLM JSON response triggers appropriate error handling.

    Expected: Raises LLMError or returns empty list on parse failure.
    Implementation: Error handling with @retry_async decorator.
    """
    # Mock settings
    settings = MagicMock()
    settings.llm_model = "test-model"
    settings.llm_base_url = "http://test"
    settings.llm_api_key = "test-key"
    settings.llm_temperature = 0.7
    settings.llm_max_tokens = 2000
    settings.llm_timeout = 60
    settings.llm_enable_thinking = False

    lesson_content = LessonContent(
        title="Test Lesson",
        objectives=["Objective 1"],
        content="Test content " * 100,
    )

    # Mock response with invalid JSON
    mock_response = MagicMock()
    mock_response.content = "This is not valid JSON at all"

    with patch("scorm_agents.assessment.generator.create_llm") as mock_create_llm:
        mock_llm = AsyncMock()
        mock_llm.ainvoke = AsyncMock(return_value=mock_response)
        mock_create_llm.return_value = mock_llm

        from scorm_agents.errors import LLMError

        # Should raise LLMError after retries
        with pytest.raises(LLMError):
            await generate_lesson_questions_3pass(
                settings=settings,
                lesson_content=lesson_content,
                language="ru",
                lesson_id="lesson-1",
                module_id="module-1",
                course_id="course-1",
            )


def test_build_context_block_empty():
    """Test context block building with no previous questions."""
    result = _build_context_block([])
    assert result == ""


def test_build_context_block_with_questions():
    """Test context block building with previous questions."""
    questions = [
        "This is a very long question that should be truncated at 100 characters for display",
        "Short question",
    ]
    result = _build_context_block(questions)

    assert "Previously generated questions" in result
    assert "DO NOT duplicate these" in result
    assert (
        "This is a very long question that should be truncated at 100 characters for display"[
            :100
        ]
        in result
    )
    assert "Short question" in result
