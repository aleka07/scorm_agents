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

    for s in result.summaries:
        typer.echo(f"  📋 {s.doc_name} ({s.method})")

    typer.echo("\n🚧 Pipeline stages 2-4 not yet implemented (Phase 3+)")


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
