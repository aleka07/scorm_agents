"""SCORM 1.2 ZIP packager — assembles the final SCORM deliverable."""

from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import TYPE_CHECKING, Callable

from scorm_agents.progress import ProgressCallback, StageType, create_stage_tracker

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.assessment.schema import CourseAssessment, LessonAssessment
from scorm_agents.scorm.manifest import generate_manifest
from scorm_agents.writer.schema import CourseContent, LessonContent

if TYPE_CHECKING:
    import aiosqlite


# Type alias for the HTML renderer callable
HtmlRenderer = Callable[
    [
        LessonContent,  # lesson_content
        LessonAssessment,  # lesson_assessment
        int,  # lesson_index (within module, 0-based)
        int,  # module_index (0-based)
        str,  # course_title
        int,  # mastery_score
        int,  # total_lessons
        str | None,  # prev_lesson filename (or None)
        str | None,  # next_lesson filename (or None)
    ],
    str,  # returns HTML string
]

# Path to the static assets shipped with this package
_STATIC_DIR = Path(__file__).parent / "static"


async def package_course(
    output_dir: Path | str,
    course_structure: CourseStructure,
    course_content: CourseContent,
    course_assessment: CourseAssessment,
    mastery_score: int,
    html_renderer: HtmlRenderer,
    on_progress: ProgressCallback | None = None,
    db: "aiosqlite.Connection | None" = None,
    language: str = "en",
    course_id: str | None = None,
) -> Path:
    """Assemble a SCORM 1.2 ZIP package.

    Args:
        output_dir: Directory where the ZIP file will be written.
        course_structure: Course modules → lessons structure.
        course_content: Generated lesson content (markdown + citations).
        course_assessment: Generated assessments per lesson.
        mastery_score: Passing score (0-100).
        html_renderer: Callable that renders a lesson to HTML string.
        on_progress: Optional callback for structured progress events.
        db: Optional database connection for test assembly from Question Bank.
        language: Language code ('en', 'ru', or 'kk'), defaults to 'en'.
        course_id: Course identifier used to scope question selection. The bank is
            shared across jobs and module_id is reused per course, so this MUST be
            passed to keep tests from mixing in another course's questions.

    Returns:
        Path to the final ZIP file.
    """
    tracker = create_stage_tracker(StageType.PACKAGING, on_progress)
    tracker.start("Beginning SCORM packaging")
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    # Build a flat list of (module_index, lesson_index, filename) for navigation
    lesson_files: list[tuple[int, int, str]] = []
    for mi, module in enumerate(course_structure.modules):
        for li, _lesson in enumerate(module.lessons):
            lesson_files.append((mi, li, f"m{mi}_l{li}.html"))

    total_lessons = len(lesson_files)

    # Build content/assessment lookup: (mi, li) → objects
    # Content and assessment are stored as flat lists matching lesson order
    content_flat: list[LessonContent] = []
    for mc in course_content.modules:
        content_flat.extend(mc.lessons)

    assessment_flat: list[LessonAssessment] = list(course_assessment.assessments)

    # Test files tracking for manifest
    test_files: list[tuple[str, str]] = []  # (filename, title)

    # Work in a temp directory, then zip
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 1. Generate imsmanifest.xml
        tracker.update("📦 Generating imsmanifest.xml")

        # 2. Copy static assets
        shutil.copy2(_STATIC_DIR / "scorm_api.js", tmp / "scorm_api.js")
        shutil.copy2(_STATIC_DIR / "style.css", tmp / "style.css")

        # 3. Render lesson HTML files
        tracker.update(f"🎨 Rendering {total_lessons} lesson pages...")
        for idx, (mi, li, filename) in enumerate(lesson_files):
            prev_file = lesson_files[idx - 1][2] if idx > 0 else None
            next_file = lesson_files[idx + 1][2] if idx < total_lessons - 1 else None

            lesson_content = content_flat[idx]
            lesson_assessment = (
                assessment_flat[idx]
                if idx < len(assessment_flat)
                else LessonAssessment(lesson_title="")
            )

            html = html_renderer(
                lesson_content,
                lesson_assessment,
                li,
                mi,
                course_structure.title,
                mastery_score,
                total_lessons,
                prev_file,
                next_file,
            )

            (tmp / filename).write_text(html, encoding="utf-8")

        # 3.5. Render module test and final test HTML files (if db provided)
        if db:
            from scorm_agents.config import get_settings
            from scorm_agents.question_bank.selection import (
                get_seed,
                select_final_questions,
                select_module_questions,
            )
            from scorm_agents.scorm.renderer import render_test

            settings = get_settings()
            seed = get_seed(settings.question_seed, course_structure.title)

            # Render module tests
            tracker.update("📝 Assembling module tests...")

            for mi, module in enumerate(course_structure.modules):
                module_id = f"module_{mi}"

                # Select questions for this module, scoped to this course + language
                questions = await select_module_questions(
                    db, module_id, seed, language=language, course_id=course_id
                )

                if questions:  # Only create test if questions available
                    # Render test HTML
                    from scorm_agents.translations import get_text
                    module_test_label = get_text("assessment_test.module_test_title", lang=language)
                    test_title = f"{module.title} — {module_test_label}"
                    test_html = await render_test(
                        questions=questions,
                        test_title=test_title,
                        course_title=course_structure.title,
                        db=db,
                        mastery_score=mastery_score,
                        language=language,
                        test_type="module",
                    )

                    test_filename = f"m{mi}_test.html"
                    (tmp / test_filename).write_text(test_html, encoding="utf-8")
                    test_files.append((test_filename, test_title))
                else:
                    tracker.update(f"⚠️ No questions for module {mi} test, skipping")

            # Render final test
            tracker.update("📝 Assembling final test...")
            final_questions = await select_final_questions(
                db, course_structure, seed, language=language, course_id=course_id
            )

            if final_questions:
                from scorm_agents.translations import get_text
                final_test_label = get_text("assessment_test.final_test_title", lang=language)
                final_html = await render_test(
                    questions=final_questions,
                    test_title=final_test_label,
                    course_title=course_structure.title,
                    db=db,
                    mastery_score=mastery_score,
                    language=language,
                    test_type="final",
                )
                (tmp / "final_test.html").write_text(final_html, encoding="utf-8")
                test_files.append(("final_test.html", final_test_label))

        # Generate manifest with test flags
        has_module_tests = len(test_files) > 0 and any(
            f[0].startswith("m") and f[0].endswith("_test.html") for f in test_files
        )
        has_final_test = any(f[0] == "final_test.html" for f in test_files)

        manifest_xml = generate_manifest(
            course_structure,
            mastery_score=mastery_score,
            has_module_tests=has_module_tests,
            has_final_test=has_final_test,
        )
        (tmp / "imsmanifest.xml").write_text(manifest_xml, encoding="utf-8")

        # 4. Create ZIP
        tracker.update("📦 Creating ZIP...")
        safe_title = (
            "".join(
                c if c.isalnum() or c in "-_ " else "_" for c in course_structure.title
            )
            .strip()
            .replace(" ", "_")
        )
        # Filesystems cap a single name at 255 bytes. Non-Latin titles are
        # 2-3 bytes/char in UTF-8, so a long Cyrillic title easily overflows.
        # Truncate by byte length (leaving room for ".zip"), without slicing
        # through a multibyte char.
        max_name_bytes = 200
        truncated = safe_title.encode("utf-8")[:max_name_bytes]
        safe_title = truncated.decode("utf-8", errors="ignore").rstrip("_") or "course"
        zip_name = f"{safe_title}.zip"
        zip_path = output_dir / zip_name

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in sorted(tmp.iterdir()):
                if file.is_file():
                    zf.write(file, file.name)

    zip_size_mb = zip_path.stat().st_size / (1024 * 1024)
    total_scos = total_lessons + len(test_files)
    tracker.complete(
        f"Package complete — {zip_path.name} ({zip_size_mb:.2f} MB)",
        detail={
            "zip_path": str(zip_path),
            "size_mb": zip_size_mb,
            "total_scos": total_scos,
        },
    )
    return zip_path
