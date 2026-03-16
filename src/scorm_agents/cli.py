"""CLI interface for SCORM Agents."""

import logging
import time
import typer
from pathlib import Path

from scorm_agents.progress import ConsoleReporter, StageType, create_stage_tracker, _format_elapsed

app = typer.Typer(
    name="scorm-agents",
    help="AI-powered SCORM course generator from corporate documents",
)



@app.command()
def create(
    docs: Path = typer.Option(..., "--docs", help="Path to documents folder"),
    output: Path = typer.Option("./output", "--output", help="Output directory"),
    config: Path | None = typer.Option(None, "--config", help="Course config YAML"),
    mastery_score: int = typer.Option(
        70, "--mastery-score", help="Passing score (0-100)"
    ),
    verbose: bool = typer.Option(False, "--verbose", help="Enable debug logging"),
    langfuse: bool | None = typer.Option(
        None, "--langfuse/--no-langfuse", help="Enable/disable Langfuse tracing"
    ),
    goal: list[str] | None = typer.Option(None, "--goal", help="Learning goal(s) to guide the architect (repeatable)"),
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
    from scorm_agents.pipeline import run_pipeline
    from scorm_agents.scorm.packager import package_course

    # Configure logging
    if verbose:
        logging.basicConfig(level=logging.DEBUG, format="%(name)s %(levelname)s %(message)s")
    else:
        logging.basicConfig(level=logging.WARNING)

    # Suppress noisy third-party loggers (harmless warnings that obscure output)
    for _noisy in (
        "rapidocr_onnxruntime",       # empty OCR results on non-image pages
        "rapidocr",                    # same family
        "docling.pipeline",            # verbose pipeline internals
        "asyncio",                     # "Event loop is closed" on shutdown
        "httpx",                       # connection lifecycle noise
        "httpcore",                    # low-level HTTP noise
    ):
        logging.getLogger(_noisy).setLevel(logging.ERROR)

    if not docs.exists():
        typer.echo(f"❌ Documents directory not found: {docs}")
        raise typer.Exit(code=1)

    settings = get_settings()
    reporter = ConsoleReporter()

    typer.echo(f"📄 Documents: {docs}")
    typer.echo(f"📦 Output: {output}")
    typer.echo(f"🎯 Mastery: {mastery_score}%")
    if goal:
        typer.echo(f"🎯 Goals: {', '.join(goal)}")

    # Langfuse tracing setup
    from scorm_agents.tracing import get_langfuse_handler, get_trace_url

    if langfuse is not None:
        settings.langfuse_enabled = langfuse
    handler = get_langfuse_handler(settings)
    callbacks = [handler] if handler else None
    if handler:
        typer.echo("🔍 Langfuse tracing: enabled")

    pipeline_start = time.time()

    # --- Stage 1: Document Ingestion ---
    try:
        result = asyncio.run(ingest_documents(docs, settings, on_progress=reporter, callbacks=callbacks))
    except IngestionError as e:
        tracker = create_stage_tracker(StageType.INGESTION, reporter)
        tracker.error(f"Ingestion failed: {e}")
        raise typer.Exit(code=1)

    # Derive scoped doc_ids from the docs folder
    doc_ids = [f.stem for f in discover_documents(docs)]

    for s in result.summaries:
        typer.echo(f"  📋 {s.doc_name} ({s.method})")

    # --- Interactive Goal Collection ---
    if not goal and not config:
        typer.echo("\n📋 Enter learning goals to guide the course structure.")
        typer.echo("   (Enter one per line, blank line to finish, or press Enter to skip)\n")
        collected_goals: list[str] = []
        while True:
            line = typer.prompt("  Goal", default="", show_default=False)
            if not line:
                break
            collected_goals.append(line)
        if collected_goals:
            goal = collected_goals
            typer.echo(f"\n🎯 Goals: {', '.join(goal)}")

    # --- Stage 2: Architect Agent ---
    try:
        arch_tracker = create_stage_tracker(StageType.ARCHITECT, reporter)

        from scorm_agents.architect.schema import CourseStructure

        if config:
            # YAML override — skip agent entirely
            arch_tracker.start(f"Loading course structure from: {config}")
            structure = CourseStructure.from_yaml(config)
            _display_structure(structure)
        else:
            # Run Architect Agent with interactive review
            arch_tracker.start("Architect Agent analyzing documents...")
            structure = _interactive_architect_loop(settings, reporter, doc_ids=doc_ids, callbacks=callbacks, goals=goal)

        # Save approved structure
        output.mkdir(parents=True, exist_ok=True)
        structure_path = output / "course_structure.json"
        structure_path.write_text(structure.to_json(), encoding="utf-8")

        total_lessons = sum(len(m.lessons) for m in structure.modules)
        arch_tracker.complete(
            f"Course structure approved — {len(structure.modules)} modules, {total_lessons} lessons",
            detail={"modules": len(structure.modules), "lessons": total_lessons},
        )
        typer.echo(f"💾 Saved to: {structure_path}")
    except LLMError as e:
        arch_tracker.error(f"Architect Agent failed (LLM connection issue): {e}")
        raise typer.Exit(code=1)

    # --- Stage 3: Content Generation & Assessment ---
    try:
        course_content, course_assessment = asyncio.run(
            run_pipeline(settings, structure, doc_ids=doc_ids, on_progress=reporter, callbacks=callbacks)
        )

        # Save outputs
        content_path = output / "course_content.json"
        content_path.write_text(course_content.to_json(), encoding="utf-8")

        assessment_path = output / "course_assessment.json"
        assessment_path.write_text(course_assessment.to_json(), encoding="utf-8")
    except LLMError as e:
        tracker = create_stage_tracker(StageType.CONTENT_GENERATION, reporter)
        tracker.error(f"Content generation failed (LLM error): {e}")
        raise typer.Exit(code=1)

    # --- Stage 4: SCORM Packaging ---
    try:
        from scorm_agents.scorm.renderer import create_renderer

        renderer = create_renderer()
        zip_path = package_course(
            output_dir=output,
            course_structure=structure,
            course_content=course_content,
            course_assessment=course_assessment,
            mastery_score=mastery_score,
            html_renderer=renderer,
            on_progress=reporter,
        )
    except PackagingError as e:
        tracker = create_stage_tracker(StageType.PACKAGING, reporter)
        tracker.error(f"Packaging failed: {e}")
        raise typer.Exit(code=1)
    except Exception as e:
        tracker = create_stage_tracker(StageType.PACKAGING, reporter)
        tracker.error(f"Packaging failed (unexpected): {e}")
        raise typer.Exit(code=1)

    total_elapsed = time.time() - pipeline_start

    # Langfuse: print trace URL and flush
    if handler:
        trace_url = get_trace_url(handler, settings)
        if trace_url:
            typer.echo(f"🔗 Langfuse trace: {trace_url}")
        # Langfuse v4: flush via the underlying client if available
        flush_fn = getattr(handler, "flush", None) or getattr(
            getattr(handler, "_langfuse_client", None), "flush", None
        )
        if flush_fn:
            flush_fn()

    reporter.summary()
    typer.echo(f"🎉 Done! Upload {zip_path.name} to your LMS.")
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


def _interactive_architect_loop(settings, on_progress, doc_ids: list[str] | None = None, callbacks: list | None = None, goals: list[str] | None = None) -> "CourseStructure":
    """Run the Architect Agent and let the user approve/modify the result."""
    import asyncio

    from scorm_agents.architect.agent import run_architect

    while True:
        typer.echo(f"\n🤖 Architect Agent is analyzing documents...\n")
        # Architect's on_message expects Callable[[str], None], not ProgressCallback.
        # Wrap string messages as ProgressEvents for the ConsoleReporter.
        from scorm_agents.progress import ProgressEvent, StageType
        def _architect_msg_adapter(msg: str) -> None:
            if on_progress:
                on_progress(ProgressEvent(
                    stage=StageType.ARCHITECT,
                    status="progress",
                    message=msg,
                ))
        structure = asyncio.run(run_architect(settings, on_message=_architect_msg_adapter, doc_ids=doc_ids, callbacks=callbacks, goals=goals))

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
    """Verify all services are reachable."""
    import httpx
    from scorm_agents.config import get_settings

    settings = get_settings()

    services = {
        "LLM": f"{settings.llm_base_url}/models",
        "Embedding": f"{settings.embedding_base_url}/models",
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

        # Reranker: conditional (ADR-038)
        if settings.reranker_enabled:
            url = f"{settings.reranker_base_url}/models"
            try:
                response = await client.get(url)
                response.raise_for_status()
                models = response.json().get("data", [])
                model_name = models[0]["id"] if models else "unknown"
                typer.echo(f"✅ Reranker: {model_name}")
            except Exception as e:
                typer.echo(f"❌ Reranker: {e}")
        else:
            typer.echo("⏭ Reranker: Disabled")
