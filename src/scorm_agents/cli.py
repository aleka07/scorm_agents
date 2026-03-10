"""CLI interface for SCORM Agents."""

import logging
import time
import typer
from pathlib import Path

app = typer.Typer(
    name="scorm-agents",
    help="AI-powered SCORM course generator from corporate documents",
)


def _format_elapsed(seconds: float) -> str:
    """Format elapsed seconds as a human-readable string."""
    if seconds < 60:
        return f"{seconds:.1f}s"
    minutes = int(seconds) // 60
    secs = seconds - minutes * 60
    return f"{minutes}m {secs:.0f}s"


@app.command()
def create(
    docs: Path = typer.Option(..., "--docs", help="Path to documents folder"),
    output: Path = typer.Option("./output", "--output", help="Output directory"),
    config: Path | None = typer.Option(None, "--config", help="Course config YAML"),
    mastery_score: int = typer.Option(
        70, "--mastery-score", help="Passing score (0-100)"
    ),
    verbose: bool = typer.Option(False, "--verbose", help="Enable debug logging"),
) -> None:
    """Create a SCORM course from a folder of documents."""
    import asyncio

    from scorm_agents.config import get_settings
    from scorm_agents.errors import (
        IngestionError,
        LLMError,
        PackagingError,
        ScormAgentsError,
    )
    from scorm_agents.ingestion import ingest_documents
    from scorm_agents.ingestion.converter import discover_documents

    # Configure logging
    if verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(name)s %(levelname)s %(message)s")
    else:
        logging.basicConfig(level=logging.WARNING)

    if not docs.exists():
        typer.echo(f"❌ Documents directory not found: {docs}")
        raise typer.Exit(code=1)

    settings = get_settings()

    typer.echo(f"📄 Documents: {docs}")
    typer.echo(f"📦 Output: {output}")
    typer.echo(f"🎯 Mastery: {mastery_score}%\n")

    def progress(msg: str) -> None:
        typer.echo(f"  {msg}")

    pipeline_start = time.time()

    # --- Stage 1: Document Ingestion ---
    try:
        typer.echo("═══ Stage 1: Document Ingestion ═══")
        stage_start = time.time()
        result = asyncio.run(ingest_documents(docs, settings, on_progress=progress))
        stage_elapsed = time.time() - stage_start
        typer.echo(
            f"\n✅ Ingestion complete: {result.total_documents} docs, {result.total_chunks} chunks "
            f"({_format_elapsed(stage_elapsed)})"
        )
    except IngestionError as e:
        typer.echo(f"\n❌ Ingestion failed: {e}")
        raise typer.Exit(code=1)

    # Derive scoped doc_ids from the docs folder
    doc_ids = [f.stem for f in discover_documents(docs)]

    for s in result.summaries:
        typer.echo(f"  📋 {s.doc_name} ({s.method})")

    # --- Stage 2: Architect Agent ---
    try:
        typer.echo("\n═══ Stage 2: Course Structure Design ═══")
        stage_start = time.time()

        from scorm_agents.architect.schema import CourseStructure

        if config:
            # YAML override — skip agent entirely
            typer.echo(f"📋 Loading course structure from: {config}")
            structure = CourseStructure.from_yaml(config)
            _display_structure(structure)
        else:
            # Run Architect Agent with interactive review
            structure = _interactive_architect_loop(settings, progress, doc_ids=doc_ids)

        stage_elapsed = time.time() - stage_start

        # Save approved structure
        output.mkdir(parents=True, exist_ok=True)
        structure_path = output / "course_structure.json"
        structure_path.write_text(structure.to_json(), encoding="utf-8")

        total_lessons = sum(len(m.lessons) for m in structure.modules)
        typer.echo(
            f"\n✅ Course structure approved: {len(structure.modules)} modules, "
            f"{total_lessons} lessons ({_format_elapsed(stage_elapsed)})"
        )
        typer.echo(f"💾 Saved to: {structure_path}")
    except LLMError as e:
        typer.echo(f"\n❌ Architect Agent failed (LLM connection issue): {e}")
        raise typer.Exit(code=1)

    # --- Stage 3: Content Generation & Assessment ---
    try:
        typer.echo("\n═══ Stage 3: Content Generation & Assessment ═══")
        stage_start = time.time()

        from scorm_agents.pipeline import run_pipeline

        course_content, course_assessment = asyncio.run(
            run_pipeline(settings, structure, doc_ids=doc_ids, on_progress=progress)
        )

        stage_elapsed = time.time() - stage_start

        # Save outputs
        content_path = output / "course_content.json"
        content_path.write_text(course_content.to_json(), encoding="utf-8")

        assessment_path = output / "course_assessment.json"
        assessment_path.write_text(course_assessment.to_json(), encoding="utf-8")

        total_mcq = sum(len(a.mcq) for a in course_assessment.assessments)
        total_tf = sum(len(a.true_false) for a in course_assessment.assessments)
        total_match = sum(len(a.matching) for a in course_assessment.assessments)

        typer.echo(f"\n✅ Content generated: {total_lessons} lessons across {len(structure.modules)} modules")
        typer.echo(f"✅ Assessments generated: {total_mcq} MCQ, {total_tf} T/F, {total_match} matching questions")
        typer.echo(f"   ({_format_elapsed(stage_elapsed)})")
    except LLMError as e:
        typer.echo(f"\n❌ Content generation failed (LLM error): {e}")
        raise typer.Exit(code=1)

    # --- Stage 4: SCORM Packaging ---
    try:
        typer.echo("\n═══ Stage 4: SCORM Packaging ═══")
        stage_start = time.time()

        from scorm_agents.scorm.packager import package_course
        from scorm_agents.scorm.renderer import create_renderer

        renderer = create_renderer()
        zip_path = package_course(
            output_dir=output,
            course_structure=structure,
            course_content=course_content,
            course_assessment=course_assessment,
            mastery_score=mastery_score,
            html_renderer=renderer,
        )

        stage_elapsed = time.time() - stage_start

        zip_size_mb = zip_path.stat().st_size / (1024 * 1024)
        typer.echo(f"\n✅ SCORM package created: {total_lessons} SCOs ({_format_elapsed(stage_elapsed)})")
        typer.echo(f"📦 ZIP: {zip_path} ({zip_size_mb:.2f} MB)")
    except PackagingError as e:
        typer.echo(f"\n❌ Packaging failed: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        typer.echo(f"\n❌ Packaging failed (unexpected): {e}")
        raise typer.Exit(code=1)

    total_elapsed = time.time() - pipeline_start
    typer.echo(f"\n🎉 Done! Upload {zip_path.name} to your LMS.")
    typer.echo(f"⏱️  Total pipeline time: {_format_elapsed(total_elapsed)}")


@app.command()
def package(
    content: Path = typer.Option(..., "--content", help="Path to course_content.json"),
    assessment: Path = typer.Option(..., "--assessment", help="Path to course_assessment.json"),
    structure: Path = typer.Option(..., "--structure", help="Path to course_structure.json"),
    output: Path = typer.Option("./output", "--output", help="Output directory"),
    mastery_score: int = typer.Option(
        70, "--mastery-score", help="Passing score (0-100)"
    ),
) -> None:
    """Package a SCORM course from previously saved JSON files."""
    from scorm_agents.architect.schema import CourseStructure
    from scorm_agents.assessment.schema import CourseAssessment
    from scorm_agents.scorm.packager import package_course
    from scorm_agents.scorm.renderer import create_renderer
    from scorm_agents.writer.schema import CourseContent

    for path, label in [(content, "Content"), (assessment, "Assessment"), (structure, "Structure")]:
        if not path.exists():
            typer.echo(f"❌ {label} file not found: {path}")
            raise typer.Exit(code=1)

    typer.echo("📦 Packaging SCORM course from saved JSON…\n")

    course_structure = CourseStructure.from_json(structure.read_text(encoding="utf-8"))
    course_content = CourseContent.from_json(content.read_text(encoding="utf-8"))
    course_assessment = CourseAssessment.from_json(assessment.read_text(encoding="utf-8"))

    renderer = create_renderer()
    zip_path = package_course(
        output_dir=output,
        course_structure=course_structure,
        course_content=course_content,
        course_assessment=course_assessment,
        mastery_score=mastery_score,
        html_renderer=renderer,
    )

    total_lessons = sum(len(m.lessons) for m in course_structure.modules)
    zip_size_mb = zip_path.stat().st_size / (1024 * 1024)
    typer.echo(f"✅ SCORM package created: {total_lessons} SCOs")
    typer.echo(f"📦 ZIP: {zip_path} ({zip_size_mb:.2f} MB)")
    typer.echo(f"\n🎉 Done! Upload {zip_path.name} to your LMS.")


def _interactive_architect_loop(settings, progress, doc_ids: list[str] | None = None) -> "CourseStructure":
    """Run the Architect Agent and let the user approve/modify the result."""
    import asyncio

    from scorm_agents.architect.agent import run_architect

    while True:
        typer.echo("\n🤖 Architect Agent is analyzing documents...\n")
        structure = asyncio.run(run_architect(settings, on_message=progress, doc_ids=doc_ids))

        typer.echo("\n── Proposed Course Structure ──")
        _display_structure(structure)

        while True:
            choice = typer.prompt(
                "\n✅ Approve (y), 🔄 Regenerate (r), or ✏️ Edit title (e)?",
                default="y",
            )
            choice = choice.strip().lower()

            if choice == "y":
                return structure
            elif choice == "r":
                typer.echo("🔄 Regenerating course structure...")
                break  # break inner loop, re-run outer
            elif choice == "e":
                new_title = typer.prompt("📝 New course title", default=structure.title)
                structure.title = new_title
                typer.echo("\n── Updated Course Structure ──")
                _display_structure(structure)
            else:
                typer.echo("  Please enter y, r, or e.")


def _display_structure(structure: "CourseStructure") -> None:
    """Pretty-print a course structure to the terminal."""
    typer.echo(f"\n📚 {structure.title}")
    if structure.description:
        typer.echo(f"   {structure.description}\n")
    else:
        typer.echo()

    for mi, module in enumerate(structure.modules, 1):
        typer.echo(f"  📦 Module {mi}: {module.title}")
        for li, lesson in enumerate(module.lessons, 1):
            typer.echo(f"    📖 Lesson {mi}.{li}: {lesson.title}")
            for obj in lesson.objectives:
                typer.echo(f"      🎯 {obj.text}")


@app.command()
def health() -> None:
    """Check connectivity to all model services."""
    import asyncio

    asyncio.run(_health_check())


async def _health_check() -> None:
    """Verify all three services are reachable."""
    import httpx
    from scorm_agents.config import get_settings

    settings = get_settings()

    services = {
        "LLM": f"{settings.llm_base_url}/models",
        "Embedding": f"{settings.embedding_base_url}/models",
        "Reranker": f"{settings.reranker_base_url}/models",
    }

    async with httpx.AsyncClient(timeout=10.0) as client:
        for name, url in services.items():
            try:
                response = await client.get(url)
                response.raise_for_status()
                models = response.json().get("data", [])
                model_name = models[0]["id"] if models else "unknown"
                typer.echo(f"✅ {name}: {model_name}")
            except Exception as e:
                typer.echo(f"❌ {name}: {e}")
