---
phase: 12
plan: 2
wave: 1
---

# Plan 12.2: Architect Tools — New Summary Format

## Objective
Update the Architect Agent's retrieval tools (`get_document_summary`, `get_document_toc`) to serve the new structured summary format. Ensure backward compatibility so existing summary files (plain text) still work, while new summary files serve the richer educational data.

## Context
- src/scorm_agents/architect/tools.py
- src/scorm_agents/ingestion/summarizer.py (after Plan 12.1)

## Tasks

<task type="auto">
  <name>Update architect tools to serve new summary format</name>
  <files>src/scorm_agents/architect/tools.py</files>
  <action>
    1. **Update `get_document_summary()` tool**:
       - Currently returns `data["summary"]` (plain string)
       - New behavior: if `data.get("educational_summary")` exists, format a rich response:
         ```
         ## Summary
         {data["summary"]}

         ## Educational Profile
         - Target Audience: {educational_summary["target_audience"]}
         - Core Topics: {", ".join(educational_summary["core_topics"])}
         - Extractable Skills: {", ".join(educational_summary["extractable_skills"])}
         - Key Definitions: {len(educational_summary.get("key_definitions", []))} terms
         ```
       - Fallback: if `educational_summary` not present, return `data["summary"]` as before

    2. **Update `get_document_toc()` tool**:
       - Currently returns `data.get("toc", "No TOC available.")` (markdown string)
       - New behavior: if `data.get("native_toc")` exists, format the hierarchical heading tree:
         - Recursively render: `"  " * (level-1) + "- " + title` for each heading
         - This gives a clean markdown list representation
       - Fallback: if `native_toc` not present, return `data.get("toc", "...")` as before
       - Add helper `_render_toc(headings: list[dict], indent: int = 0) -> str`

    What to avoid and WHY:
    - Do NOT change the tool signatures — the LangGraph agent calls them by name and argument schema
    - Do NOT remove backward compat — existing summary files must still work
    - Do NOT return raw JSON to the LLM — format as readable text for the agent's context window
  </action>
  <verify>uv run python -c "from scorm_agents.architect.tools import create_architect_tools; print('Architect tools import OK')"</verify>
  <done>get_document_summary returns educational profile when available, get_document_toc renders native_toc as hierarchical list, both fall back gracefully for old-format files</done>
</task>

## Success Criteria
- [ ] `get_document_summary()` returns educational profile when `educational_summary` present
- [ ] `get_document_toc()` renders `native_toc` as markdown heading list
- [ ] Old summary files (without new fields) still work correctly
- [ ] No changes to tool signatures (name, args)
