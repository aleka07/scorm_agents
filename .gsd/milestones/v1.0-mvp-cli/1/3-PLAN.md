---
phase: 1
plan: 3
wave: 2
---

# Plan 1.3: CLI Skeleton & Health Checks

## Objective
Create the CLI entrypoint using `typer` with the `create` command skeleton and a `health` command that verifies connectivity to all three model services. This gives users immediate feedback on whether their infrastructure is ready.

## Context
- .gsd/SPEC.md — CLI interface section (commands, flags)
- .gsd/DECISIONS.md — ADR-012 (service endpoints)
- .gsd/REQUIREMENTS.md — REQ-01 (project structure includes CLI)
- src/scorm_agents/config.py — Settings class (from Plan 1.1)
- src/scorm_agents/clients/ — Client wrappers (from Plan 1.2)

## Tasks

<task type="auto">
  <name>Create CLI with typer</name>
  <files>src/scorm_agents/cli.py, src/scorm_agents/__main__.py</files>
  <action>
    Create `src/scorm_agents/cli.py`:
    
    ```python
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
        mastery_score: int = typer.Option(70, "--mastery-score", help="Passing score (0-100)"),
    ):
        """Create a SCORM course from a folder of documents."""
        typer.echo(f"📄 Documents: {docs}")
        typer.echo(f"📦 Output: {output}")
        if config:
            typer.echo(f"⚙️  Config: {config}")
        typer.echo(f"🎯 Mastery: {mastery_score}%")
        typer.echo("\n🚧 Pipeline not yet implemented (Phase 2+)")
    
    @app.command()
    def health():
        """Check connectivity to all model services."""
        import asyncio
        asyncio.run(_health_check())
    
    async def _health_check():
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
    ```
    
    Create `src/scorm_agents/__main__.py`:
    ```python
    from scorm_agents.cli import app
    app()
    ```
    
    Add `[project.scripts]` to `pyproject.toml`:
    ```toml
    [project.scripts]
    scorm-agents = "scorm_agents.cli:app"
    ```
    
    Ensure `uv run scorm-agents --help` works after `uv sync`.
  </action>
  <verify>
    uv run scorm-agents --help
    uv run scorm-agents create --help
    uv run scorm-agents health --help
  </verify>
  <done>CLI shows help for all commands, `create` command accepts --docs/--output/--config/--mastery-score flags, `health` command exists</done>
</task>

<task type="checkpoint:human-verify">
  <name>Verify health check against live services</name>
  <files>N/A</files>
  <action>
    Run `uv run scorm-agents health` to verify connectivity to the model services.
    
    This requires that the vLLM services are running:
    - LLM on port 8000
    - Embedding on port 8001
    - Reranker on port 8002
    
    If services are not running, this is expected — the health check should report clear errors.
    
    User verifies the output makes sense.
  </action>
  <verify>uv run scorm-agents health</verify>
  <done>Health check runs, shows ✅ for available services and ❌ with clear message for unavailable ones</done>
</task>

## Success Criteria
- [ ] `uv run scorm-agents --help` displays app description
- [ ] `uv run scorm-agents create --help` shows all 4 options
- [ ] `uv run scorm-agents health` attempts connection to all 3 services
- [ ] CLI entrypoint registered in `pyproject.toml`
