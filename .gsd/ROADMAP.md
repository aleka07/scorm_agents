# ROADMAP.md

> **Current Milestone**: v1.1 — Observability & UX
> **Previous Milestone**: v1.0 — MVP CLI ✅ Complete (2026-03-11)

## Goal

Enhance the pipeline with observability, transparency, user guidance, and visual polish. After this milestone the user can steer course generation with learning goals, monitor every pipeline step in real-time, inspect full LLM traces in Langfuse, and deliver courses with a clean light theme suitable for corporate LMS environments.

## Must-Haves
- [x] Architect Agent accepts user-defined course goals / topic guidance (`--goal` flag or interactive prompt)
- [x] Langfuse tracing on all LLM calls, tool invocations, retrieval queries, and reranking steps
- [x] Light theme as default for generated SCORM HTML pages
- [x] Structured real-time progress output during pipeline execution

## Nice-to-Haves
- [ ] Langfuse cost tracking per pipeline run
- [ ] `--theme dark` flag to opt back into the dark theme
- [ ] Progress output as machine-readable JSON (for future web UI)
- [ ] Token usage summary at end of pipeline run

## Phases

### Phase 1: Pipeline Transparency / Progress Visibility
**Status**: ✅ Complete
**Objective**: Replace black-box CLI output with structured, real-time progress reporting. Each stage (ingestion → architect → writer → assessment → packaging) emits clear status updates including lesson name, stage, token usage, and timing. This is the foundation that all other phases benefit from.

### Phase 2: Langfuse Integration for Observability
**Status**: ✅ Complete
**Objective**: Integrate Langfuse as the tracing backend. Instrument every LLM call, retrieval, reranking, and tool invocation with Langfuse spans. Expose trace URLs in CLI output. Configure via `.env` variables (`LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY`, `LANGFUSE_HOST`).

### Phase 3: User-Defined Course Goals / Topic Guidance
**Status**: ✅ Complete
**Objective**: Add `--goal` CLI flag and interactive prompt for learning objectives. Pass goals to Architect Agent system prompt so it prioritizes relevant topics, scopes modules to stated objectives, and filters irrelevant document content. Validate that course structures reflect user intent.

### Phase 4: Light Theme for Generated SCORM Courses
**Status**: ✅ Complete
**Objective**: Redesign SCORM HTML templates to use a clean, professional light color scheme by default. Update `style.css` and Jinja2 templates. Ensure readability, accessibility (WCAG AA contrast), and corporate-appropriate aesthetics. Optionally support `--theme` flag for dark mode.

### Phase 5: Integration Testing & Verification
**Status**: ✅ Complete
**Objective**: End-to-end validation of all v1.1 features. Verified Langfuse traces appear in dashboard, progress output is correct, goal-guided architect produces focused structures, and light theme renders properly. Live E2E with `lets-go.pdf` passed all checks.
