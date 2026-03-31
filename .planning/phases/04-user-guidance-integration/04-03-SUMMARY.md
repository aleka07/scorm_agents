---
phase: 04-user-guidance-integration
plan: 04-03
type: execute
subsystem: bot
tags: [guidance, review, modification, workflow]
dependency_graph:
  requires: [04-01, 04-02]
  provides: [04-04]
  affects: [src/scorm_agents/architect/agent.py, src/scorm_agents/bot/]
tech_stack:
  added: []
  patterns:
    - ReAct Agent with guidance parameter injection
    - LLM-powered structure modification
    - FSM-based review workflow with iteration limits
    - Compact summary display pattern
key_files:
  created:
    - src/scorm_agents/bot/modification.py
  modified:
    - src/scorm_agents/architect/agent.py
    - src/scorm_agents/bot/keyboards.py
    - src/scorm_agents/bot/handlers/structure.py
    - src/scorm_agents/translations/ru.yaml
    - src/scorm_agents/translations/kk.yaml
decisions:
  - D-10: Compact summary format "Course 'Title' (N modules, M lessons)"
  - D-12: Action buttons Approve/Modify/Cancel
  - D-14: Quick action buttons + free text option
  - D-16: LLM interprets modification requests
  - D-17: Max 3 modification rounds enforced
  - D-18: After 3 rounds or approval → proceed to generation
metrics:
  duration: 30 minutes
  completed_date: "2026-03-31"
  task_count: 5
  commits: 5
---

# Phase 04 Plan 03: Review and Modification Workflow

**One-liner:** Implemented human-in-the-loop course structure review with approve/modify/cancel workflow, LLM-powered modification agent, and 3-round iteration limit.

## What Was Delivered

The complete review and modification workflow that enables users to control Architect-generated course structures before content generation.

### Key Features

- **Guidance Parameter Support:** Architect Agent now accepts optional guidance parameter that injects user preferences into system prompt as seed/recommendation (not strict requirement)
- **Compact Summary Display:** Shows "Course 'Title' (N modules, M lessons)" with approve/modify/cancel action buttons
- **LLM-Powered Modification:** Natural language modification requests ("Add emergency module, remove section 2") interpreted by LLM and applied to structure
- **Iteration Limit:** Maximum 3 modification rounds enforced per D-17; auto-approval after limit
- **Bilingual Support:** All UI elements translated to Russian and Kazakh with no anglicisms

### Implementation Summary

**Task 1: Architect Agent Guidance Parameter**
- Extended `run_architect()` signature with `guidance: str | None = None`
- Updated `_build_system_prompt()` to inject guidance section when provided
- Guidance treated as seed/recommendation with flexibility: "You are NOT required to follow this exactly"

**Task 2: LLM-Powered Modification Agent**
- Created `src/scorm_agents/bot/modification.py` with `modify_structure()` function
- Prompt template with rules: preserve unmodified content, logical positioning, sequential renumbering
- JSON extraction pattern matching `_parse_course_structure()` in architect/agent.py
- Raises `ValueError` with descriptive message on parse failure

**Task 3: Review and Modification Keyboards**
- `structure_review_keyboard(lang, iteration)` — approve/modify/cancel with iteration counter
- `structure_modification_keyboard(lang)` — quick actions (add/remove/rename/add_lesson) + free text option
- Compact callback data format: `struct_{action}` to stay under 64 bytes
- Bilingual labels: Russian (Утвердить/Изменить/Отменить) and Kazakh (Бекіту/Өзгерту/Бас тарту)

**Task 4: Review and Approval Handlers**
- `show_proposed_structure()` — compact summary with stats
- `cb_approve_structure()` — mark approved, clear FSM, proceed to generation
- `cb_modify_structure()` — enter modification state, show action keyboard
- `cb_structure_action()` — handle quick action buttons (directs to free text for now)
- `on_modification_text()` — LLM modification with iteration increment
- `cb_cancel_structure()` — abort, clear state, return to main menu
- FSM state management: `StructureGuidanceStates.reviewing` and `modifying`

**Task 5: Translation Strings**
- 16 new keys added to both ru.yaml and kk.yaml
- Review keys: structure_review_title, structure_approve, structure_modify, structure_cancel, structure_iteration
- Modification keys: structure_modifying_prompt, structure_add_module, structure_remove_module, structure_rename, structure_add_lesson, structure_describe_change, structure_back
- Status keys: structure_approved, structure_cancelled, structure_modification_failed, structure_generating, structure_timeout

## Deviations from Plan

None — plan executed exactly as written. All acceptance criteria met.

## Known Stubs

- `cb_structure_action` quick actions (add_module, remove_module, rename, add_lesson) direct users to free text option with "coming soon" message. Full implementations can be added in future enhancement.
- Architect is called synchronously in handlers (with "Generating..." message). Async/background processing with timeout handling will be addressed in 04-04.

## Verification

All success criteria satisfied:

```bash
# Architect guidance parameter
python -c "import inspect; from scorm_agents.architect.agent import run_architect; assert 'guidance' in inspect.signature(run_architect).parameters"

# Modification agent importable
python -c "from scorm_agents.bot.modification import modify_structure"

# Keyboards importable
python -c "from scorm_agents.bot.keyboards import structure_review_keyboard, structure_modification_keyboard"

# Review handlers importable
python -c "from scorm_agents.bot.handlers.structure import cb_approve_structure"

# Translations load
python -c "from scorm_agents.translations import get_text; assert get_text('bot.structure_approve', 'ru')"
```

## Commits

| Hash | Message |
|------|---------|
| 12630ca | feat(04-03): add guidance parameter to Architect Agent |
| d53b508 | feat(04-03): create LLM-powered structure modification agent |
| fa3d20e | feat(04-03): add keyboard builders for review and modification |
| 0b57bbe | feat(04-03): add review and approval handlers |
| dd54280 | feat(04-03): add review/modification translation strings |

## Self-Check: PASSED

- [x] All files created/modified exist
- [x] All commits present in git log
- [x] No syntax errors in modified files
- [x] Translation keys accessible in both languages

## Requirements Satisfied

- GUID-04: Enable editing of generated course structure before content generation
- GUID-05: Support "review and approve" workflow for Architect Agent proposals
- GUID-06: Allow users to provide custom course outline via bot
- GUID-07: Add user input flow for course structure guidance
