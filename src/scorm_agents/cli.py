"""CLI interface for SCORM Agents."""

import typer
from pathlib import Path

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
) -> None:
    """Create a SCORM course from a folder of documents."""
    import asyncio

    from scorm_agents.config import get_settings
    from scorm_agents.ingestion import ingest_documents
    from scorm_agents.ingestion.converter import discover_documents

    if not docs.exists():
        typer.echo(f"❌ Documents directory not found: {docs}")
        raise typer.Exit(code=1)

    settings = get_settings()

    typer.echo(f"📄 Documents: {docs}")
    typer.echo(f"📦 Output: {output}")
    typer.echo(f"🎯 Mastery: {mastery_score}%\n")

    def progress(msg: str) -> None:
        typer.echo(f"  {msg}")

    typer.echo("═══ Stage 1: Document Ingestion ═══")
    result = asyncio.run(ingest_documents(docs, settings, on_progress=progress))
    typer.echo(
        f"\n✅ Ingestion complete: {result.total_documents} docs, {result.total_chunks} chunks"
    )

    # Derive scoped doc_ids from the docs folder
    doc_ids = [f.stem for f in discover_documents(docs)]

    for s in result.summaries:
        typer.echo(f"  📋 {s.doc_name} ({s.method})")

    # --- Stage 2: Architect Agent ---
    typer.echo("\n═══ Stage 2: Course Structure Design ═══")

    from scorm_agents.architect.schema import CourseStructure

    if config:
        # YAML override — skip agent entirely
        typer.echo(f"📋 Loading course structure from: {config}")
        structure = CourseStructure.from_yaml(config)
        _display_structure(structure)
    else:
        # Run Architect Agent with interactive review
        from scorm_agents.architect.agent import run_architect

        structure = _interactive_architect_loop(settings, progress, doc_ids=doc_ids)

    # Save approved structure
    output.mkdir(parents=True, exist_ok=True)
    structure_path = output / "course_structure.json"
    structure_path.write_text(structure.to_json(), encoding="utf-8")

    total_lessons = sum(len(m.lessons) for m in structure.modules)
    typer.echo(
        f"\n✅ Course structure approved: {len(structure.modules)} modules, "
        f"{total_lessons} lessons"
    )
    typer.echo(f"💾 Saved to: {structure_path}")

    # --- Stage 3: Content Generation & Assessment ---
    typer.echo("\n═══ Stage 3: Content Generation & Assessment ═══")

    from scorm_agents.pipeline import run_pipeline

    course_content, course_assessment = asyncio.run(
        run_pipeline(settings, structure, doc_ids=doc_ids, on_progress=progress)
    )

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
    typer.echo(f"💾 Saved to: {content_path}, {assessment_path}")

    typer.echo("\n🚧 Stage 4 (SCORM Packaging) not yet implemented (Phase 5)")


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
