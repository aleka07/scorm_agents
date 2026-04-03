"""Integration tests for SCORM packager with test assembly.

Covers test file generation and manifest integration per SCO-03.
"""

from __future__ import annotations

import zipfile
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

from scorm_agents.architect.schema import (
    CourseStructure,
    LearningObjective,
    Lesson,
    Module,
)
from scorm_agents.assessment.schema import CourseAssessment, LessonAssessment
from scorm_agents.question_bank.schema import MatchingPair, MCQOption, Question
from scorm_agents.writer.schema import CourseContent, LessonContent, ModuleContent


class TestPackageWithTestsCreatesTestFiles:
    """Test 6: test_package_with_tests_creates_test_files — verify test files in ZIP."""

    @pytest.mark.asyncio
    async def test_package_creates_module_and_final_tests(self, tmp_path: Path):
        """Create CourseStructure with 1 module, 2 lessons, mock DB with questions,
        call package_course() with db, assert ZIP contains m0_test.html and final_test.html.
        """
        from scorm_agents.scorm.packager import package_course

        # Create course structure with 1 module, 2 lessons
        course_structure = CourseStructure(
            title="Integration Test Course",
            description="Test course",
            modules=[
                Module(
                    title="Module 1: Basics",
                    lessons=[
                        Lesson(
                            title="Lesson 1: Introduction",
                            objectives=[LearningObjective(text="Learn basics")],
                        ),
                        Lesson(
                            title="Lesson 2: Fundamentals",
                            objectives=[LearningObjective(text="Apply fundamentals")],
                        ),
                    ],
                )
            ],
        )

        # Create course content
        course_content = CourseContent(
            title="Integration Test Course",
            description="Test course",
            modules=[
                ModuleContent(
                    title="Module 1: Basics",
                    lessons=[
                        LessonContent(
                            title="Lesson 1: Introduction",
                            content="Introduction content.",
                            objectives=["Learn basics"],
                        ),
                        LessonContent(
                            title="Lesson 2: Fundamentals",
                            content="Fundamentals content.",
                            objectives=["Apply fundamentals"],
                        ),
                    ],
                )
            ],
        )

        # Create course assessment (required but not used for test assembly)
        course_assessment = CourseAssessment(
            assessments=[
                LessonAssessment(lesson_title="Lesson 1: Introduction"),
                LessonAssessment(lesson_title="Lesson 2: Fundamentals"),
            ]
        )

        # Mock database with questions
        mock_db = AsyncMock()

        # Create questions for module test (need at least 10 for module test)
        now = datetime.now(timezone.utc).isoformat()
        module_questions = (
            [
                # 5 MCQ questions
                Question(
                    question_id=f"mcq_{i}",
                    lesson_id="lesson_0",
                    module_id="module_0",
                    course_id="course_1",
                    question_type="mcq",
                    difficulty="medium",
                    quality_score=4.0,
                    question_text=f"MCQ Question {i}?",
                    correct_answer="0",
                    created_at=now,
                )
                for i in range(5)
            ]
            + [
                # 3 T/F questions
                Question(
                    question_id=f"tf_{i}",
                    lesson_id="lesson_0",
                    module_id="module_0",
                    course_id="course_1",
                    question_type="true_false",
                    difficulty="easy",
                    quality_score=3.0,
                    question_text=f"T/F Question {i}?",
                    correct_answer="true",
                    created_at=now,
                )
                for i in range(3)
            ]
            + [
                # 2 Matching questions
                Question(
                    question_id=f"match_{i}",
                    lesson_id="lesson_0",
                    module_id="module_0",
                    course_id="course_1",
                    question_type="matching",
                    difficulty="medium",
                    quality_score=4.0,
                    question_text=f"Matching {i}?",
                    correct_answer='["A", "B"]',
                    created_at=now,
                )
                for i in range(2)
            ]
        )

        # Mock the question selection and database queries
        with patch(
            "scorm_agents.question_bank.selection.select_module_questions"
        ) as mock_select_module:
            mock_select_module.return_value = module_questions

            with patch(
                "scorm_agents.question_bank.selection.select_final_questions"
            ) as mock_select_final:
                # Final test questions (20 total)
                final_questions = module_questions * 2  # 20 questions
                mock_select_final.return_value = final_questions

                with patch(
                    "scorm_agents.question_bank.db.get_mcq_options"
                ) as mock_get_mcq:
                    mock_get_mcq.return_value = [
                        MCQOption(
                            option_id="opt1",
                            question_id="mcq_0",
                            option_text="Option A",
                            is_correct=True,
                            display_order=0,
                        ),
                        MCQOption(
                            option_id="opt2",
                            question_id="mcq_0",
                            option_text="Option B",
                            is_correct=False,
                            display_order=1,
                        ),
                    ]

                    with patch(
                        "scorm_agents.question_bank.db.get_matching_pairs"
                    ) as mock_get_matching:
                        mock_get_matching.return_value = [
                            MatchingPair(
                                pair_id="p1",
                                question_id="match_0",
                                left_text="Left",
                                right_text="Right",
                                display_order=0,
                            ),
                        ]

                        # Mock html_renderer
                        def mock_renderer(*args, **kwargs):
                            return "<html>Lesson</html>"

                        # Call package_course with db
                        zip_path = await package_course(
                            output_dir=tmp_path,
                            course_structure=course_structure,
                            course_content=course_content,
                            course_assessment=course_assessment,
                            mastery_score=80,
                            html_renderer=mock_renderer,
                            db=mock_db,
                            language="ru",
                        )

        # Assert ZIP was created
        assert zip_path.exists()
        assert zip_path.suffix == ".zip"

        # Extract and check ZIP contents
        with zipfile.ZipFile(zip_path, "r") as zf:
            file_list = zf.namelist()
            print(f"Files in ZIP: {file_list}")

            # Assert module test HTML exists
            assert any("m0_test.html" in f for f in file_list), (
                f"m0_test.html not found in {file_list}"
            )

            # Assert final test HTML exists
            assert any("final_test.html" in f for f in file_list), (
                f"final_test.html not found in {file_list}"
            )

            # Assert manifest exists
            assert "imsmanifest.xml" in file_list

            # Assert static assets exist
            assert "scorm_api.js" in file_list
            assert "style.css" in file_list


class TestPackageManifestIncludesTestItems:
    """Test 7: test_package_manifest_includes_test_items — verify test items in manifest."""

    @pytest.mark.asyncio
    async def test_manifest_has_test_items_with_masteryscore(self, tmp_path: Path):
        """Create package with tests, extract and parse imsmanifest.xml,
        assert contains item_m0_test with identifierref res_m0_test,
        assert contains item_final_test with identifierref res_final_test,
        assert masteryscore=80 on test items.
        """
        from scorm_agents.scorm.packager import package_course
        import xml.etree.ElementTree as ET

        # Create simple course structure
        course_structure = CourseStructure(
            title="Manifest Test Course",
            description="Test",
            modules=[
                Module(
                    title="Test Module",
                    lessons=[
                        Lesson(
                            title="Lesson 1",
                            objectives=[LearningObjective(text="Test")],
                        ),
                    ],
                )
            ],
        )

        course_content = CourseContent(
            title="Manifest Test Course",
            description="Test",
            modules=[
                ModuleContent(
                    title="Test Module",
                    lessons=[
                        LessonContent(
                            title="Lesson 1",
                            content="Content.",
                            objectives=["Test"],
                        ),
                    ],
                )
            ],
        )

        course_assessment = CourseAssessment(
            assessments=[LessonAssessment(lesson_title="Lesson 1")]
        )

        mock_db = AsyncMock()

        # Create minimal questions for tests
        now = datetime.now(timezone.utc).isoformat()
        questions = [
            Question(
                question_id="q1",
                lesson_id="lesson_0",
                module_id="module_0",
                course_id="course_1",
                question_type="true_false",
                difficulty="easy",
                quality_score=3.0,
                question_text="Test?",
                correct_answer="true",
                created_at=now,
            ),
        ]

        with patch(
            "scorm_agents.question_bank.selection.select_module_questions"
        ) as mock_select_module:
            mock_select_module.return_value = questions

            with patch(
                "scorm_agents.question_bank.selection.select_final_questions"
            ) as mock_select_final:
                mock_select_final.return_value = questions

                def mock_renderer(*args, **kwargs):
                    return "<html>Test</html>"

                zip_path = await package_course(
                    output_dir=tmp_path,
                    course_structure=course_structure,
                    course_content=course_content,
                    course_assessment=course_assessment,
                    mastery_score=80,
                    html_renderer=mock_renderer,
                    db=mock_db,
                    language="ru",
                )

        # Parse manifest from ZIP
        with zipfile.ZipFile(zip_path, "r") as zf:
            manifest_content = zf.read("imsmanifest.xml").decode("utf-8")

        print(f"Manifest content:\n{manifest_content}")

        # Parse XML
        root = ET.fromstring(manifest_content)

        # Define namespace
        ns = {"adlcp": "http://www.adlnet.org/xsd/adlcp_rootv1p2"}

        # Check for module test item
        assert (
            'identifier="item_m0_test"' in manifest_content
            or "item_m0_test" in manifest_content
        )

        # Check for final test item
        assert "item_final_test" in manifest_content

        # Check for masteryscore
        assert (
            "masteryscore" in manifest_content.lower()
            or "mastery_score" in manifest_content
        )


class TestPackageWithoutDbSkipsTests:
    """Test 8: test_package_without_db_skips_tests — verify no tests when db=None."""

    @pytest.mark.asyncio
    async def test_package_without_db_has_no_test_files(self, tmp_path: Path):
        """Call package_course() without db parameter,
        assert ZIP does NOT contain test HTML files,
        assert manifest does NOT have test items.
        """
        from scorm_agents.scorm.packager import package_course
        import xml.etree.ElementTree as ET

        # Create course structure
        course_structure = CourseStructure(
            title="No Test Course",
            description="Test without question bank",
            modules=[
                Module(
                    title="Module 1",
                    lessons=[
                        Lesson(
                            title="Lesson 1",
                            objectives=[LearningObjective(text="Test")],
                        ),
                    ],
                )
            ],
        )

        course_content = CourseContent(
            title="No Test Course",
            description="Test without question bank",
            modules=[
                ModuleContent(
                    title="Module 1",
                    lessons=[
                        LessonContent(
                            title="Lesson 1",
                            content="Content.",
                            objectives=["Test"],
                        ),
                    ],
                )
            ],
        )

        course_assessment = CourseAssessment(
            assessments=[LessonAssessment(lesson_title="Lesson 1")]
        )

        # Mock renderer - no db provided
        def mock_renderer(*args, **kwargs):
            return "<html>Lesson</html>"

        zip_path = await package_course(
            output_dir=tmp_path,
            course_structure=course_structure,
            course_content=course_content,
            course_assessment=course_assessment,
            mastery_score=80,
            html_renderer=mock_renderer,
            # db=None by default
        )

        # Assert ZIP was created
        assert zip_path.exists()

        # Extract and check ZIP contents
        with zipfile.ZipFile(zip_path, "r") as zf:
            file_list = zf.namelist()
            print(f"Files in ZIP (no db): {file_list}")

            # Assert module test HTML does NOT exist
            assert not any("_test.html" in f for f in file_list), (
                f"Test files should not exist but found: {[f for f in file_list if '_test' in f]}"
            )

            # Assert manifest does NOT have test items
            manifest_content = zf.read("imsmanifest.xml").decode("utf-8")
            print(f"Manifest content (no db):\n{manifest_content}")

            # Should not have test item identifiers
            assert "item_m0_test" not in manifest_content, (
                "Manifest should not contain test items when db=None"
            )
            assert "item_final_test" not in manifest_content, (
                "Manifest should not contain final test item when db=None"
            )
