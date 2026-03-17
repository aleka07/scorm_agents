---
phase: 2
plan: 2
wave: 1
---

# Plan 2.2: Writer Citation Format + Full source_chunks Storage

## Objective
Add inline citation instructions to the writer system prompt so generated content references `[Source N]`, and remove the 500-char truncation of `source_chunks` so full chunks are preserved for traceability and debugging.

## Context
- .gsd/SPEC.md
- .gsd/phases/2/RESEARCH.md
- src/scorm_agents/writer/agent.py (lines 211-254)

## Tasks

<task type="auto">
  <name>Add citation instruction to writer system_prompt</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    In `write_lesson()`, modify the `system_prompt` string (line ~218) to add a citation guideline.

    Add this line to the Guidelines section:
    ```
    - When using information from a source, cite it inline as [Source N] where N matches the source number provided in the Source Material
    ```

    Place it after the "Maintain a professional, educational tone" line.

    Do NOT change the source label format in `sources_text` (line 213) — it already uses `[Source {i+1}]`.
  </action>
  <verify>grep -A20 "system_prompt" src/scorm_agents/writer/agent.py | grep -i "source n\|cite"</verify>
  <done>system_prompt contains citation instruction mentioning `[Source N]`</done>
</task>

<task type="auto">
  <name>Remove source_chunks 500-char truncation</name>
  <files>src/scorm_agents/writer/agent.py</files>
  <action>
    In `write_lesson()`, line 254:
    Change: `source_chunks=[c[:500] for c in source_chunks],  # Store truncated citations`
    To: `source_chunks=source_chunks,`

    This stores full chunk text for traceability. Memory impact is negligible (~15KB per lesson per the research).
  </action>
  <verify>grep -n "\[:500\]" src/scorm_agents/writer/agent.py; echo "Exit: $?"</verify>
  <done>`[:500]` no longer appears in writer/agent.py (exit code 1 from grep = no match)</done>
</task>

## Success Criteria
- [ ] Writer system_prompt includes citation instruction with `[Source N]` format
- [ ] `source_chunks` stored without `[:500]` truncation
- [ ] Source labels in user_prompt still use `[Source {i+1}]` format (unchanged)
