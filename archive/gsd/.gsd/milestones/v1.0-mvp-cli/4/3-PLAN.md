---
phase: 4
plan: 3
wave: 2
---

# Plan 4.3: LangGraph Pipeline & CLI Integration

## Objective
Wire Writer and Assessment agents into a LangGraph pipeline with parallel lesson processing via the `Send` API. Integrate into the CLI so `scorm-agents create` runs the full pipeline: Ingest → Architect → Write → Assess.

## Context
- .gsd/SPEC.md — REQ-16 (parallelism), full pipeline spec
- src/scorm_agents/writer/agent.py — `write_lesson()`, `write_course()`
- src/scorm_agents/assessment/agent.py — `generate_lesson_assessment()`, `generate_course_assessment()`
- src/scorm_agents/architect/schema.py — `CourseStructure`, `Lesson`, `Module`
- src/scorm_agents/cli.py — Existing `create` command with stages 1-2
- LangGraph `Send` API — `from langgraph.types import Send`

## Tasks

<task type="auto">
  <name>Build LangGraph pipeline with parallel lesson fan-out</name>
  <files>src/scorm_agents/pipeline.py</files>
  <action>
    Create `pipeline.py` — a LangGraph `StateGraph` that connects the full content generation pipeline:

    **State definition** (TypedDict):
    ```python
    class PipelineState(TypedDict):
        settings: Settings
        course_structure: CourseStructure
        doc_ids: list[str] | None
        lesson_results: Annotated[list[dict], operator.add]  # fan-in reducer
        course_content: CourseContent | None
        course_assessment: CourseAssessment | None
    ```

    **Graph structure**:
    1. `distribute_lessons` node: Extract all lessons from course_structure, return `[Send("process_lesson", {...})]` for each lesson with module_title, lesson data, settings, doc_ids
    2. `process_lesson` node: calls `write_lesson()` + `generate_lesson_assessment()` for one lesson, returns `{"lesson_results": [result_dict]}`
    3. `assemble` node: Collects all `lesson_results`, assembles into `CourseContent` + `CourseAssessment`

    **Edges**:
    - START → distribute_lessons
    - distribute_lessons → (conditional edges via Send) → process_lesson
    - process_lesson → assemble
    - assemble → END

    **`run_pipeline(settings, structure, doc_ids, on_progress) -> tuple[CourseContent, CourseAssessment]`**:
    - Compile and invoke the graph
    - Return the assembled results

    **Important**: The Send API handles parallelism — each `process_lesson` node runs concurrently (vLLM handles concurrent requests via continuous batching). Each lesson gets its own state copy, results merge via `operator.add` reducer.
  </action>
  <verify>python -c "from scorm_agents.pipeline import run_pipeline; print('Pipeline OK')"</verify>
  <done>LangGraph pipeline exists with parallel lesson fan-out via Send API. run_pipeline() returns CourseContent + CourseAssessment.</done>
</task>

<task type="auto">
  <name>Integrate pipeline into CLI create command</name>
  <files>src/scorm_agents/cli.py</files>
  <action>
    Update the `create` command in `cli.py`:

    After Stage 2 (Architect), add:

    **Stage 3: Content Generation & Assessment**
    ```
    typer.echo("\n═══ Stage 3: Content Generation & Assessment ═══")
    ```
    - Call `run_pipeline(settings, structure, doc_ids, on_progress=progress)`
    - Display progress for each lesson being processed
    - Save `CourseContent` to `output/course_content.json`
    - Save `CourseAssessment` to `output/course_assessment.json`

    Replace the `"🚧 Pipeline stages 3-4 not yet implemented"` line with actual pipeline invocation.

    Display summary:
    ```
    ✅ Content generated: X lessons across Y modules
    ✅ Assessments generated: N MCQ, M T/F, K matching questions
    💾 Saved to: output/course_content.json, output/course_assessment.json
    🚧 Stage 4 (SCORM Packaging) not yet implemented (Phase 5)
    ```
  </action>
  <verify>python -c "from scorm_agents.cli import app; print('CLI OK')"</verify>
  <done>CLI `create` command invokes full pipeline through Stage 3. Course content and assessments saved to output directory. Stage 4 placeholder added.</done>
</task>

## Success Criteria
- [ ] LangGraph pipeline compiles and runs with parallel lesson processing
- [ ] `Send` API fans out to all lessons concurrently
- [ ] `operator.add` reducer correctly merges lesson results
- [ ] CLI `create` command runs Stages 1-3 end to end
- [ ] Course content JSON and assessment JSON saved to output directory
- [ ] Progress display shows each lesson being processed
