---
phase: 11
plan: 2
completed_at: 2026-03-16T16:00:00Z
duration_minutes: 5
---

# Summary: Architect Constraints + Progressive Syllabus Display

## Results
- 2 tasks completed
- All verifications passed

## Tasks Completed
| Task | Description | Commit | Status |
|------|-------------|--------|--------|
| 1 | Add course_hours + num_sections to architect system prompt | a2dc859 | ✅ |
| 2 | Progressive syllabus display in Telegram after architect | a2dc859 | ✅ |

## Deviations Applied
None — executed as planned.

## Files Changed
- `src/scorm_agents/architect/agent.py` — Added `course_hours`/`num_sections` params to `build_system_prompt()` and `run_architect()`
- `src/scorm_agents/bot/pipeline_runner.py` — Added `_pluralize_lessons`, `_build_syllabus_compact`, `_build_module_detail` helpers; sends compact syllabus with module buttons after architect
- `src/scorm_agents/bot/handlers/syllabus.py` — [NEW] Module detail drill-down handler with back navigation
- `src/scorm_agents/bot/main.py` — Registered `syllabus_router`

## Verification
- Architect prompt constraints: ✅ Passed
- Russian pluralization: ✅ Passed
- Syllabus router importable: ✅ Passed
