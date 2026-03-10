"""Smoke test for SCORM packaging — synthetic course data → valid ZIP."""

import zipfile
from pathlib import Path

import pytest

from scorm_agents.architect.schema import (
    CourseStructure,
    Lesson,
    LearningObjective,
    Module,
)
from scorm_agents.assessment.schema import (
    CourseAssessment,
    LessonAssessment,
    MCQOption,
    MCQQuestion,
    MatchingPair,
    MatchingQuestion,
    TrueFalseQuestion,
)
from scorm_agents.scorm.packager import package_course
from scorm_agents.scorm.renderer import create_renderer
from scorm_agents.writer.schema import CourseContent, LessonContent, ModuleContent


# ── Test Fixtures ────────────────────────────────────────────────────────────


def _make_structure() -> CourseStructure:
    """Minimal course: 1 module, 2 lessons."""
    return CourseStructure(
        title="Test Course",
        description="A test course for smoke testing.",
        modules=[
            Module(
                title="Module One",
                lessons=[
                    Lesson(
                        title="Lesson 1: Basics",
                        objectives=[
                            LearningObjective(text="Understand the basics"),
                            LearningObjective(text="Apply fundamental concepts"),
                        ],
                    ),
                    Lesson(
                        title="Lesson 2: Advanced",
                        objectives=[
                            LearningObjective(text="Master advanced topics"),
                        ],
                    ),
                ],
            ),
        ],
    )


def _make_content() -> CourseContent:
    """Matching content for the test structure."""
    return CourseContent(
        title="Test Course",
        description="A test course",
        modules=[
            ModuleContent(
                title="Module One",
                lessons=[
                    LessonContent(
                        title="Lesson 1: Basics",
                        objectives=["Understand the basics", "Apply fundamental concepts"],
                        content="## Introduction\n\nThis is the **first lesson** with some content.\n\n- Point one\n- Point two\n\n> A blockquote for emphasis.",
                        source_chunks=["chunk_1", "chunk_2"],
                    ),
                    LessonContent(
                        title="Lesson 2: Advanced",
                        objectives=["Master advanced topics"],
                        content="## Deep Dive\n\nAdvanced material goes here.\n\n| Column A | Column B |\n|----------|----------|\n| Value 1  | Value 2  |",
                        source_chunks=["chunk_3"],
                    ),
                ],
            ),
        ],
    )


def _make_assessment() -> CourseAssessment:
    """1 MCQ + 1 T/F per lesson, plus a matching question in lesson 2."""
    return CourseAssessment(
        assessments=[
            LessonAssessment(
                lesson_title="Lesson 1: Basics",
                mcq=[
                    MCQQuestion(
                        question="What is the correct answer?",
                        options=[
                            MCQOption(text="Option A", is_correct=False),
                            MCQOption(text="Option B", is_correct=True),
                            MCQOption(text="Option C", is_correct=False),
                            MCQOption(text="Option D", is_correct=False),
                        ],
                        explanation="B is correct because it is.",
                    ),
                ],
                true_false=[
                    TrueFalseQuestion(
                        statement="The sky is blue.",
                        is_true=True,
                        explanation="Under normal conditions, yes.",
                    ),
                ],
            ),
            LessonAssessment(
                lesson_title="Lesson 2: Advanced",
                mcq=[
                    MCQQuestion(
                        question="Which is advanced?",
                        options=[
                            MCQOption(text="Basic", is_correct=False),
                            MCQOption(text="Intermediate", is_correct=False),
                            MCQOption(text="Advanced", is_correct=True),
                            MCQOption(text="None", is_correct=False),
                        ],
                        explanation="Advanced is advanced.",
                    ),
                ],
                true_false=[
                    TrueFalseQuestion(
                        statement="This is the second lesson.",
                        is_true=True,
                        explanation="Yes, it is.",
                    ),
                ],
                matching=[
                    MatchingQuestion(
                        instruction="Match the concepts:",
                        pairs=[
                            MatchingPair(left="Python", right="Programming"),
                            MatchingPair(left="HTML", right="Markup"),
                        ],
                    ),
                ],
            ),
        ],
    )


# ── Tests ────────────────────────────────────────────────────────────────────


def test_package_creates_valid_zip(tmp_path: Path) -> None:
    """Full smoke test: synthetic data → ZIP with correct structure."""
    structure = _make_structure()
    content = _make_content()
    assessment = _make_assessment()
    renderer = create_renderer()

    zip_path = package_course(
        output_dir=tmp_path,
        course_structure=structure,
        course_content=content,
        course_assessment=assessment,
        mastery_score=70,
        html_renderer=renderer,
    )

    # ZIP exists and is valid
    assert zip_path.exists()
    assert zip_path.suffix == ".zip"
    assert zipfile.is_zipfile(zip_path)

    # Check ZIP contents
    with zipfile.ZipFile(zip_path, "r") as zf:
        names = zf.namelist()

        # Required files
        assert "imsmanifest.xml" in names
        assert "scorm_api.js" in names
        assert "style.css" in names
        assert "m0_l0.html" in names
        assert "m0_l1.html" in names

        # Manifest has correct structure
        manifest = zf.read("imsmanifest.xml").decode("utf-8")
        assert "ADL SCORM" in manifest
        assert "1.2" in manifest
        # 2 items (lessons) + 1 module item
        assert manifest.count("identifierref") == 2  # 2 SCO items

        # HTML files reference SCORM assets
        html_l0 = zf.read("m0_l0.html").decode("utf-8")
        assert "scorm_api.js" in html_l0
        assert "style.css" in html_l0

        # HTML contains assessment question text
        assert "What is the correct answer?" in html_l0

        html_l1 = zf.read("m0_l1.html").decode("utf-8")
        assert "Which is advanced?" in html_l1
        assert "Match the concepts" in html_l1

        # Navigation: first lesson has no prev, has next
        assert "m0_l1.html" in html_l0  # next link
        assert "Previous Lesson" in html_l0  # disabled prev

        # Navigation: second lesson has prev, no next
        assert "m0_l0.html" in html_l1  # prev link
