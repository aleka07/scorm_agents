---
phase: 3
plan: 3
wave: 2
---

# Plan 3.3: Interactive CLI Loop & YAML Config Override

## Objective
Wire the Architect Agent into the CLI with an interactive review loop (user approves/modifies the proposed course structure) and support for manual YAML config override that skips the agent entirely.

## Context
- .gsd/SPEC.md (REQ-11: interactive approval, YAML config)
- src/scorm_agents/cli.py (existing `create` command)
- src/scorm_agents/architect/agent.py (`run_architect()` from Plan 3.2)
- src/scorm_agents/architect/schema.py (`CourseStructure.from_yaml()` from Plan 3.1)

## Tasks

<task type="auto">
  <name>Interactive CLI review loop</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    Extend the `create` command to add Stage 2 (Architect Agent) after ingestion:

    **If `--config` is provided:**
    - Load `CourseStructure.from_yaml(config)` directly
    - Skip the Architect Agent entirely
    - Display loaded structure to user

    **If `--config` is NOT provided:**
    - Run `await run_architect(settings, on_message=progress)`
    - Display proposed structure in a readable format:
      ```
      📚 Module 1: [title]
        📖 Lesson 1.1: [title]
          🎯 [objective 1]
          🎯 [objective 2]
        📖 Lesson 1.2: [title]
          ...
      ```
    - **Interactive loop:**
      - Prompt: `"\n✅ Approve (y), 🔄 Regenerate (r), or ✏️ Edit title (e)? [y/r/e]: "`
      - `y` → accept and proceed
      - `r` → re-run the Architect Agent (full re-generation)
      - `e` → prompt for new course title, update structure, re-display

    **After approval:**
    - Save structure to `output/course_structure.json`
    - Display: `"✅ Course structure approved: {n} modules, {m} lessons"`
    - Placeholder for Stage 3+ (Writer/Assessment agents)

    AVOID: Don't over-engineer the edit flow. Title edit is enough for MVP. Full lesson editing is out of scope (user can use YAML config for exact control).
  </action>
  <verify>Run `scorm-agents create --help` and verify the command still works. Check --config flag exists.</verify>
  <done>CLI create command has Stage 2 with interactive review loop; --config bypasses agent; structure saved to JSON</done>
</task>

<task type="checkpoint:human-verify">
  <name>End-to-end verification with real documents</name>
  <files>N/A</files>
  <action>
    Test the full pipeline with real documents in `data/docs/`:
    1. Ensure ingestion data exists (from Phase 2 testing)
    2. Run `scorm-agents create --docs ./data/docs/ --output ./output/`
    3. Verify:
       - Ingestion completes (or uses existing data)
       - Architect Agent runs, calls tools, proposes course structure
       - Structure is displayed in CLI
       - Interactive prompt works (test approve and regenerate)
       - `output/course_structure.json` is saved
    4. Test YAML override: `scorm-agents create --docs ./data/docs/ --config test_config.yaml`
  </action>
  <verify>Manual testing — observe CLI output and verify course_structure.json contents</verify>
  <done>Full Stage 1+2 pipeline runs end-to-end with real documents; interactive review works; YAML override works</done>
</task>

## Success Criteria
- [ ] `--config` flag loads YAML and skips agent
- [ ] Without `--config`, Architect Agent proposes course structure
- [ ] Interactive loop allows approve/regenerate/edit-title
- [ ] Approved structure saved to `output/course_structure.json`
- [ ] Pipeline continues to display "Phase 3+ not yet implemented" after structure approval
