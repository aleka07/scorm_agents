---
phase: 6
plan: 2
wave: 1
---

# Plan 6.2: README & Documentation

## Objective
Write a comprehensive README.md that covers project overview, infrastructure prerequisites, installation, configuration, usage examples, and architecture overview so that another developer can set up and run the tool.

## Context
- .gsd/SPEC.md
- .env.example
- pyproject.toml
- src/scorm_agents/cli.py
- src/scorm_agents/config.py

## Tasks

<task type="auto">
  <name>Write README.md</name>
  <files>README.md</files>
  <action>
    Create a comprehensive README with these sections:
    
    1. **Header** — Project name, one-line description, badges (Python 3.12+)
    2. **Overview** — What it does (corporate docs → SCORM 1.2 courses), key features
    3. **Architecture** — Pipeline diagram (text-based), component table matching SPEC.md
    4. **Prerequisites** — vLLM servers (3 instances: LLM, embedding, reranker), Python 3.12+, `uv`
    5. **Installation** — `git clone`, `uv sync`, copy `.env.example`
    6. **Configuration** — `.env` variables table (from .env.example), each service explained
    7. **Usage** — CLI commands:
       - `scorm-agents health` — verify connectivity
       - `scorm-agents create --docs ./docs/ --output ./output/` — full pipeline
       - `scorm-agents create --config course.yaml --docs ./docs/` — manual structure
       - `scorm-agents package --content ... --assessment ... --structure ...` — repackage
    8. **SCORM Output** — What's in the ZIP, how to upload to Chamilo
    9. **Development** — `uv run pytest`, project structure
    
    Use the existing `.env.example` content verbatim in the config section.
    Match the CLI interface exactly as implemented in `cli.py`.
    
    Do NOT invent features that don't exist.
    Do NOT include a contributing guide or license section (not applicable for MVP).
  </action>
  <verify>cat README.md | head -5</verify>
  <done>README.md has all sections, CLI commands match actual interface, .env vars documented</done>
</task>

## Success Criteria
- [ ] README.md exists and is non-empty
- [ ] All three CLI commands (`create`, `package`, `health`) documented
- [ ] Infrastructure requirements clearly listed (3 vLLM instances)
- [ ] `.env` configuration documented
- [ ] Installation steps use `uv`
