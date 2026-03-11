# Plan 1.3 Summary: CLI Skeleton & Health Checks

## Completed
- `src/scorm_agents/cli.py` — Typer app with `create` (stub) and `health` (live) commands
- `src/scorm_agents/__main__.py` — `python -m scorm_agents` support
- `[project.scripts]` in `pyproject.toml` — `scorm-agents = "scorm_agents.cli:app"`

## Verification
```
$ uv run scorm-agents --help
 Usage: scorm-agents [OPTIONS] COMMAND [ARGS]...
 AI-powered SCORM course generator from corporate documents
╭─ Commands ───────────────────────╮
│ create  Create a SCORM course... │
│ health  Check connectivity...    │
╰──────────────────────────────────╯

$ uv run scorm-agents create --help
 --docs          PATH     Path to documents folder [required]
 --output        PATH     Output directory [default: ./output]
 --config        PATH     Course config YAML
 --mastery-score INTEGER  Passing score (0-100) [default: 70]

$ uv run scorm-agents health
✅ LLM: /root/.cache/huggingface/hub/Qwen3.5-122B-A10B-NVFP4
✅ Embedding: /root/.cache/huggingface/hub/Qwen3-Embedding-8B
✅ Reranker: /root/.cache/huggingface/hub/Qwen3-Reranker-8B
```
