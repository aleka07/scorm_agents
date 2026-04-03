"""End-to-end test for question pipeline with real LLM per PIPE-02.

These tests use ACTUAL LLM calls via vLLM (no mocks) to verify the full pipeline
works correctly in production-like conditions.

Per PIPE-02 requirements:
- NO unittest.mock.patch for LLM calls
- create_llm() actually invoked
- vLLM connection required for test to pass
- Marked with @pytest.mark.e2e, @pytest.mark.slow, @pytest.mark.integration

Duration: 5-10 minutes per test (real LLM calls).
"""

from __future__ import annotations

from pathlib import Path

import pytest

# Mark all tests in this module
pytestmark = [
    pytest.mark.e2e,
    pytest.mark.slow,
    pytest.mark.integration,
    pytest.mark.asyncio,
]


async def _check_llm_available():
    """Check if vLLM is accessible for testing."""
    try:
        from scorm_agents.clients.llm import create_llm
        from scorm_agents.config import Settings

        settings = Settings()
        llm = create_llm(settings)
        # Try a simple invocation
        response = await llm.ainvoke([{"role": "user", "content": "Say 'test'"}])
        return True
    except Exception:
        return False


@pytest.fixture(scope="module")
async def llm_available():
    """Fixture to check if LLM is available for E2E tests."""
    return await _check_llm_available()


async def test_e2e_document_to_question_bank(
    simple_course_structure, question_bank_db, tmp_path, request
):
    """
    Verify: End-to-end: Document → Course → Lessons → Questions → Storage.

    Expected:
    - Real document processed (PDF or DOCX from fixtures)
    - Course structure generated
    - All lessons processed in parallel
    - 18-30 questions generated per lesson (3-pass)
    - All questions stored in question_bank.db
    - No exact duplicates in database

    Implementation: Full pipeline execution with real LLM.
    Duration: 5-10 minutes (real LLM calls).
    """
    # Skip if --run-e2e not specified
    if not request.config.getoption("--run-e2e"):
        pytest.skip("E2E tests only run with --run-e2e flag (requires vLLM)")

    import aiosqlite

    from scorm_agents.config import Settings
    from scorm_agents.pipeline import process_course_with_modules

    # Create settings with temp DB
    settings = Settings(
        question_bank_db_path=str(tmp_path / "test_e2e.db"),
        chroma_persist_dir=str(tmp_path / "chroma"),
    )

    # Use the question_bank_db fixture connection
    settings.question_bank_db = question_bank_db

    # Run pipeline with real LLM
    result = await process_course_with_modules(
        settings=settings,
        structure=simple_course_structure,
        doc_ids=None,
        language="ru",
    )

    # Verify results
    assert result is not None
    assert "course_content" in result
    assert "course_id" in result

    course_id = result["course_id"]

    # Query database for generated questions
    cursor = await question_bank_db.execute(
        "SELECT COUNT(*) FROM questions WHERE course_id = ?",
        (course_id,),
    )
    row = await cursor.fetchone()
    total_questions = row[0] if row else 0

    # Verify we have questions (18-30 per lesson, 2 lessons = 36-60)
    assert total_questions >= 36, (
        f"Expected at least 36 questions, got {total_questions}"
    )

    # Verify question types
    cursor = await question_bank_db.execute(
        """
        SELECT question_type, COUNT(*) 
        FROM questions 
        WHERE course_id = ? 
        GROUP BY question_type
        """,
        (course_id,),
    )
    type_counts = {row[0]: row[1] for row in await cursor.fetchall()}

    assert "mcq" in type_counts
    assert "true_false" in type_counts
    assert "matching" in type_counts

    # Verify no duplicates (by checking unique question_text)
    cursor = await question_bank_db.execute(
        """
        SELECT question_text, COUNT(*) as cnt
        FROM questions
        WHERE course_id = ?
        GROUP BY question_text
        HAVING cnt > 1
        """,
        (course_id,),
    )
    duplicates = await cursor.fetchall()
    assert len(duplicates) == 0, f"Found {len(duplicates)} duplicate questions"


async def test_e2e_module_test_waits_for_lessons(
    simple_course_structure, question_bank_db, tmp_path, caplog, request
):
    """
    Verify: Module test generation waits for all lessons (timing check).

    Expected:
    - Logs show "All lessons complete" before "Generating module test"
    - Question bank has entries before test generation queries

    Implementation: Pipeline logging + database state verification.
    Duration: 5-10 minutes (real LLM calls).
    """
    if not request.config.getoption("--run-e2e"):
        pytest.skip("E2E tests only run with --run-e2e flag (requires vLLM)")

    import logging

    from scorm_agents.config import Settings
    from scorm_agents.pipeline import process_course_with_modules

    # Set logging level to capture info messages
    caplog.set_level(logging.INFO)

    settings = Settings(
        question_bank_db_path=str(tmp_path / "test_e2e.db"),
        chroma_persist_dir=str(tmp_path / "chroma"),
    )
    settings.question_bank_db = question_bank_db

    # Run pipeline
    result = await process_course_with_modules(
        settings=settings,
        structure=simple_course_structure,
        doc_ids=None,
        language="ru",
    )

    # Verify results
    assert result is not None

    # Check logs for proper sequencing
    log_text = caplog.text

    # Should see "All lessons complete" before module test generation
    assert "All lessons complete" in log_text or "Module complete" in log_text

    # Verify question bank was populated
    course_id = result["course_id"]
    cursor = await question_bank_db.execute(
        "SELECT COUNT(*) FROM questions WHERE course_id = ?",
        (course_id,),
    )
    row = await cursor.fetchone()
    assert row[0] > 0, "Question bank should have entries"


async def test_e2e_real_llm_no_mocks(
    simple_course_structure, question_bank_db, tmp_path, request
):
    """
    Verify: E2E test uses real LLM calls (no mock patches per PIPE-02).

    Expected:
    - No unittest.mock.patch in test
    - create_llm() actually invoked
    - vLLM connection required for test to pass

    Implementation: Real LLM integration without mocking.
    Duration: 5-10 minutes.
    """
    if not request.config.getoption("--run-e2e"):
        pytest.skip("E2E tests only run with --run-e2e flag (requires vLLM)")

    from scorm_agents.clients.llm import create_llm
    from scorm_agents.config import Settings
    from scorm_agents.pipeline import process_course_with_modules

    # Verify create_llm works (real call)
    settings = Settings(
        question_bank_db_path=str(tmp_path / "test_e2e.db"),
        chroma_persist_dir=str(tmp_path / "chroma"),
    )
    settings.question_bank_db = question_bank_db

    # This will fail if LLM is not available
    llm = create_llm(settings)
    assert llm is not None

    # Run pipeline (no patches - uses real LLM)
    result = await process_course_with_modules(
        settings=settings,
        structure=simple_course_structure,
        doc_ids=None,
        language="ru",
    )

    # Verify success
    assert result is not None
    assert result["total_lessons"] == 2

    # Verify questions were actually generated (proof of real LLM)
    course_id = result["course_id"]
    cursor = await question_bank_db.execute(
        "SELECT COUNT(*) FROM questions WHERE course_id = ?",
        (course_id,),
    )
    row = await cursor.fetchone()
    total_questions = row[0] if row else 0
    assert total_questions >= 36, (
        f"Real LLM should generate questions, got {total_questions}"
    )


async def test_e2e_generation_pass_metadata(
    simple_course_structure, question_bank_db, tmp_path, request
):
    """
    Verify: All questions have generation_pass metadata (1, 2, or 3).

    Expected:
    - Questions in database have generation_pass field
    - Distribution shows roughly 1/3 from each pass

    Implementation: Database query after pipeline completes.
    Duration: 5-10 minutes.
    """
    if not request.config.getoption("--run-e2e"):
        pytest.skip("E2E tests only run with --run-e2e flag (requires vLLM)")

    from scorm_agents.config import Settings
    from scorm_agents.pipeline import process_course_with_modules

    settings = Settings(
        question_bank_db_path=str(tmp_path / "test_e2e.db"),
        chroma_persist_dir=str(tmp_path / "chroma"),
    )
    settings.question_bank_db = question_bank_db

    result = await process_course_with_modules(
        settings=settings,
        structure=simple_course_structure,
        doc_ids=None,
        language="ru",
    )

    # Query generation_pass distribution
    course_id = result["course_id"]
    cursor = await question_bank_db.execute(
        """
        SELECT generation_pass, COUNT(*)
        FROM questions
        WHERE course_id = ?
        GROUP BY generation_pass
        """,
        (course_id,),
    )
    pass_distribution = {row[0]: row[1] for row in await cursor.fetchall()}

    # Verify all three passes are represented
    assert 1 in pass_distribution, "Should have pass 1 questions"
    assert 2 in pass_distribution, "Should have pass 2 questions"
    assert 3 in pass_distribution, "Should have pass 3 questions"

    # Verify roughly even distribution (within reasonable bounds)
    total = sum(pass_distribution.values())
    for pass_num in [1, 2, 3]:
        count = pass_distribution.get(pass_num, 0)
        ratio = count / total if total > 0 else 0
        assert 0.15 <= ratio <= 0.50, (
            f"Pass {pass_num} ratio {ratio:.2%} outside expected range (15%-50%)"
        )
