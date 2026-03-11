"""SCORM 1.2 ZIP packager — assembles the final SCORM deliverable."""

from __future__ import annotations

import shutil
import tempfile
import zipfile
from pathlib import Path
from typing import Callable

from scorm_agents.progress import ProgressCallback, StageType, create_stage_tracker

from scorm_agents.architect.schema import CourseStructure
from scorm_agents.assessment.schema import CourseAssessment, LessonAssessment
from scorm_agents.scorm.manifest import generate_manifest
from scorm_agents.writer.schema import CourseContent, LessonContent


# Type alias for the HTML renderer callable
HtmlRenderer = Callable[
    [
        LessonContent,     # lesson_content
        LessonAssessment,  # lesson_assessment
        int,               # lesson_index (within module, 0-based)
        int,               # module_index (0-based)
        str,               # course_title
        int,               # mastery_score
        int,               # total_lessons
        str | None,        # prev_lesson filename (or None)
        str | None,        # next_lesson filename (or None)
    ],
    str,  # returns HTML string
]

# Path to the static assets shipped with this package
_STATIC_DIR = Path(__file__).parent / "static"


def package_course(
    output_dir: Path | str,
    course_structure: CourseStructure,
    course_content: CourseContent,
    course_assessment: CourseAssessment,
    mastery_score: int,
    html_renderer: HtmlRenderer,
    on_progress: ProgressCallback | None = None,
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

    # Work in a temp directory, then zip
    with tempfile.TemporaryDirectory() as tmpdir:
        tmp = Path(tmpdir)

        # 1. Generate imsmanifest.xml
        tracker.update("📦 Generating imsmanifest.xml")
        manifest_xml = generate_manifest(course_structure, mastery_score)
        (tmp / "imsmanifest.xml").write_text(manifest_xml, encoding="utf-8")

        # 2. Copy static assets
        shutil.copy2(_STATIC_DIR / "scorm_api.js", tmp / "scorm_api.js")
        shutil.copy2(_STATIC_DIR / "style.css", tmp / "style.css")

        # 3. Render lesson HTML files
        tracker.update(f"🎨 Rendering {total_lessons} lesson pages...")
        for idx, (mi, li, filename) in enumerate(lesson_files):
            prev_file = lesson_files[idx - 1][2] if idx > 0 else None
            next_file = lesson_files[idx + 1][2] if idx < total_lessons - 1 else None

            lesson_content = content_flat[idx]
            lesson_assessment = assessment_flat[idx] if idx < len(assessment_flat) else LessonAssessment(lesson_title="")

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

        # 4. Create ZIP
        tracker.update("📦 Creating ZIP...")
        safe_title = "".join(
            c if c.isalnum() or c in "-_ " else "_"
            for c in course_structure.title
        ).strip().replace(" ", "_")
        zip_name = f"{safe_title}.zip"
        zip_path = output_dir / zip_name

        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for file in sorted(tmp.iterdir()):
                if file.is_file():
                    zf.write(file, file.name)

    zip_size_mb = zip_path.stat().st_size / (1024 * 1024)
    tracker.complete(
        f"Package complete — {zip_path.name} ({zip_size_mb:.2f} MB)",
        detail={"zip_path": str(zip_path), "size_mb": zip_size_mb, "total_scos": total_lessons},
    )
    return zip_path
