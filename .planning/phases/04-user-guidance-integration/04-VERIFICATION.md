---
phase: 04-user-guidance-integration
verified: 2026-03-31T16:55:00Z
status: passed
score: 8/8 must-haves verified
re_verification: false
gaps: []
human_verification: []
---

# Phase 04: User Guidance Integration Verification Report

**Phase Goal:** Enable users to provide optional guidance before Architect generates course structure, review proposed structure, modify it with natural language, and approve it before pipeline execution.

**Verified:** 2026-03-31T16:55:00Z
**Status:** PASSED
**Score:** 8/8 must-haves verified
**Re-verification:** No — initial verification

---

## Goal Achievement

### Observable Truths

| #   | Truth   | Status     | Evidence       |
| --- | ------- | ---------- | -------------- |
| 1 | Database can store user guidance text | ✓ VERIFIED | `user_guidance` column in jobs table via Migration #2 |
| 2 | Database can store proposed course structure JSON | ✓ VERIFIED | `proposed_structure` column in jobs table via Migration #2 |
| 3 | Database tracks structure approval status | ✓ VERIFIED | `structure_approved` boolean column in jobs table |
| 4 | Database tracks modification iteration count | ✓ VERIFIED | `structure_iteration` integer column in jobs table |
| 5 | Configuration allows customizing guidance limits | ✓ VERIFIED | `max_guidance_length`, `max_structure_iterations`, `structure_timeout` in Settings |
| 6 | FSM has states for collecting, reviewing, modifying structure | ✓ VERIFIED | `StructureGuidanceStates` with `collecting`, `reviewing`, `modifying` states |
| 7 | User can provide guidance via free text or file upload | ✓ VERIFIED | `on_guidance_text` and `on_guidance_document` handlers in structure.py |
| 8 | User can skip guidance (let AI decide) | ✓ VERIFIED | `cb_guidance_no` handler with auto-approve path |
| 9 | Architect Agent can receive guidance parameter | ✓ VERIFIED | `guidance: str \| None = None` parameter in `run_architect()` |
| 10 | Proposed structure is displayed in compact summary format | ✓ VERIFIED | `show_proposed_structure()` with module/lesson counts |
| 11 | User sees approve/modify/cancel action buttons | ✓ VERIFIED | `structure_review_keyboard()` with 3 action buttons |
| 12 | Modification requests are interpreted by LLM | ✓ VERIFIED | `modify_structure()` function with LLM prompt template |
| 13 | Up to 3 modification rounds are enforced | ✓ VERIFIED | `_MAX_MODIFICATION_ROUNDS = 3` and iteration check in `on_modification_text()` |
| 14 | User approval creates job and stores structure | ✓ VERIFIED | `cb_approve_structure()` updates DB and enqueues job |
| 15 | Structure router is registered in bot main.py | ✓ VERIFIED | `structure_router` imported and included in `dp.include_router()` chain |
| 16 | Pipeline runner checks for approved structure before calling Architect | ✓ VERIFIED | `if job.proposed_structure and job.structure_approved:` check in pipeline_runner.py |
| 17 | If approved structure exists, pipeline uses it directly | ✓ VERIFIED | `structure = CourseStructure.from_json(job.proposed_structure)` used when approved |
| 18 | If no approved structure, pipeline calls Architect with guidance | ✓ VERIFIED | `run_architect()` called with `guidance=job.user_guidance` parameter |

**Score:** 18/18 observable truths verified

---

### Required Artifacts

| Artifact | Expected    | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/scorm_agents/bot/migrations.py` | Migration #2 with guidance columns | ✓ VERIFIED | `_migration_002_add_guidance_columns()` adds 4 columns with idempotent checks |
| `src/scorm_agents/bot/models.py` | Extended Job model with guidance fields | ✓ VERIFIED | `user_guidance`, `proposed_structure`, `structure_approved`, `structure_iteration` fields |
| `src/scorm_agents/bot/db.py` | CRUD functions for proposed structures | ✓ VERIFIED | `update_job_proposed_structure()`, `get_job_proposed_structure()`, `_row_to_job()` updated |
| `src/scorm_agents/config.py` | Settings with guidance limit fields | ✓ VERIFIED | `max_guidance_length=2000`, `max_structure_iterations=3`, `structure_timeout=60` |
| `.env.example` | Environment variable documentation | ✓ VERIFIED | `SCORM_MAX_GUIDANCE_LENGTH`, `SCORM_MAX_STRUCTURE_ITERATIONS`, `SCORM_STRUCTURE_TIMEOUT` |
| `src/scorm_agents/bot/states.py` | StructureGuidanceStates FSM group | ✓ VERIFIED | `collecting`, `reviewing`, `modifying` states with docstring |
| `src/scorm_agents/bot/handlers/structure.py` | Guidance collection handlers | ✓ VERIFIED | `cb_sections_with_guidance`, `cb_guidance_yes`, `cb_guidance_no`, `on_guidance_text`, `on_guidance_document` |
| `src/scorm_agents/translations/ru.yaml` | Russian guidance strings | ✓ VERIFIED | 7 guidance keys + 16 review/modification keys |
| `src/scorm_agents/translations/kk.yaml` | Kazakh guidance strings | ✓ VERIFIED | Matching Russian keys with Kazakh translations |
| `src/scorm_agents/bot/handlers/upload.py` | Integration hook for guidance flow | ✓ VERIFIED | `cb_config_sections` redirects to `StructureGuidanceStates.collecting` |
| `src/scorm_agents/architect/agent.py` | Guidance parameter support | ✓ VERIFIED | `guidance` parameter in `run_architect()` and `_build_system_prompt()` |
| `src/scorm_agents/bot/modification.py` | LLM-powered structure modification agent | ✓ VERIFIED | `modify_structure()` with MODIFICATION_PROMPT template |
| `src/scorm_agents/bot/keyboards.py` | Review action keyboards | ✓ VERIFIED | `structure_review_keyboard()`, `structure_modification_keyboard()` |
| `src/scorm_agents/bot/handlers/structure.py` | Review and approval handlers | ✓ VERIFIED | `cb_approve_structure`, `cb_modify_structure`, `cb_cancel_structure`, `on_modification_text` |
| `src/scorm_agents/bot/main.py` | Structure router registration | ✓ VERIFIED | `structure_router` included after `upload_router` in dispatcher chain |
| `src/scorm_agents/bot/pipeline_runner.py` | Structure approval check | ✓ VERIFIED | Checks `job.proposed_structure` and `job.structure_approved` before calling Architect |
| `tests/bot/test_structure.py` | GUID requirement tests | ✓ VERIFIED | 25 tests covering GUID-01 through GUID-08, all passing |

---

### Key Link Verification

| From | To  | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `upload.py:cb_config_sections` | `structure.py:cb_sections_with_guidance` | FSM state transition to `StructureGuidanceStates.collecting` | ✓ WIRED | Redirects to guidance flow after sections selection |
| `structure.py:on_guidance_text` | `architect/agent.py:run_architect` | Function call with `guidance` parameter | ✓ WIRED | Calls Architect with timeout handling (60s) |
| `structure.py:show_proposed_structure` | `keyboards.py:structure_review_keyboard` | Keyboard builder call | ✓ WIRED | Displays approve/modify/cancel buttons |
| `structure.py:on_modification_text` | `modification.py:modify_structure` | Function call with LLM | ✓ WIRED | LLM-powered modification with iteration tracking |
| `structure.py:cb_approve_structure` | `pipeline_runner.py:run_pipeline_job` | Job enqueue and pipeline execution | ✓ WIRED | Updates DB and enqueues job for processing |
| `pipeline_runner.py` | `architect/agent.py:run_architect` | Function call with `guidance` parameter | ✓ WIRED | Conditional Architect call based on approval status |

---

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| **GUID-01** | 04-02, 04-04 | Structure router and FSM states | ✓ SATISFIED | `StructureGuidanceStates` with 3 states, `structure_router` registered in main.py |
| **GUID-02** | 04-02 | Guidance collection (free text/file upload) | ✓ SATISFIED | `on_guidance_text` and `on_guidance_document` handlers, TXT/MD/DOCX support |
| **GUID-03** | 04-01, 04-02 | Guidance parsing and storage | ✓ SATISFIED | `update_job_proposed_structure()` stores guidance, `get_job_proposed_structure()` retrieves |
| **GUID-04** | 04-03, 04-04 | Architect guidance parameter | ✓ SATISFIED | `guidance` parameter in `run_architect()`, injected into system prompt as seed/recommendation |
| **GUID-05** | 04-03 | Review UI with approve/modify/cancel | ✓ SATISFIED | `structure_review_keyboard()` with 3 buttons, `show_proposed_structure()` displays compact summary |
| **GUID-06** | 04-03 | Modification with 3-round limit | ✓ SATISFIED | `modify_structure()` LLM agent, `_MAX_MODIFICATION_ROUNDS = 3` enforced |
| **GUID-07** | 04-03, 04-04 | Approval creates job and enqueues | ✓ SATISFIED | `cb_approve_structure()` updates DB, sets `structure_approved=True`, enqueues job |
| **GUID-08** | 04-01, 04-04 | Approved structure used in pipeline | ✓ SATISFIED | Pipeline checks `job.proposed_structure` and `job.structure_approved`, uses pre-approved structure |

---

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `structure.py` | 998 | `# TODO: Delete proposed structure from DB if needed` | ℹ️ Info | Non-blocking cleanup optimization for cancelled workflows. State is cleared; job may remain in DB with pending status but doesn't affect functionality. |

---

### Human Verification Required

None. All automated checks passed. The workflow is fully implemented with:
- FSM state transitions (collecting → reviewing → modifying loop → approved/cancelled)
- LLM-powered modification agent with 3-round limit
- Proper database persistence of guidance and proposed structures
- Pipeline integration with approval checks
- Comprehensive test coverage (25 tests, 100% passing)

---

### Gaps Summary

No gaps found. All 8 GUID requirements are implemented and verified.

---

### Test Results

```
tests/bot/test_structure.py::test_structure_router_registered PASSED
tests/bot/test_structure.py::test_structure_command_integration PASSED
tests/bot/test_structure.py::test_guidance_file_upload_extensions PASSED
tests/bot/test_structure.py::test_guidance_file_max_length PASSED
tests/bot/test_structure.py::test_guidance_parsing PASSED
tests/bot/test_structure.py::test_guidance_text_length_validation PASSED
tests/bot/test_structure.py::test_architect_guidance_parameter PASSED
tests/bot/test_structure.py::test_architect_structure_from_json PASSED
tests/bot/test_structure.py::test_review_keyboard_layout PASSED
tests/bot/test_structure.py::test_structure_review_display PASSED
tests/bot/test_structure.py::test_structure_modification_keyboard PASSED
tests/bot/test_structure.py::test_modification_function_signature PASSED
tests/bot/test_structure.py::test_iteration_limit PASSED
tests/bot/test_structure.py::test_approval_updates_job_status PASSED
tests/bot/test_structure.py::test_approved_structure_in_pipeline PASSED
tests/bot/test_structure.py::test_guidance_yes_handler PASSED
tests/bot/test_structure.py::test_guidance_no_handler PASSED
tests/bot/test_structure.py::test_cancel_clears_state PASSED
tests/bot/test_structure.py::test_job_creation_helpers PASSED
tests/bot/test_structure.py::test_pipeline_checks_approved_structure PASSED
tests/bot/test_structure.py::test_pipeline_uses_guidance_when_no_approved_structure PASSED
tests/bot/test_structure.py::test_course_structure_serialization PASSED
tests/bot/test_structure.py::test_fsm_state_transitions PASSED
tests/bot/test_structure.py::test_state_data_persistence PASSED
tests/bot/test_structure.py::test_job_proposed_structure_fields PASSED

============================== 25 passed in 3.76s ==============================
```

---

### Implementation Highlights

**04-01 Database & Infrastructure:**
- Migration #2 adds 4 columns to jobs table (user_guidance, proposed_structure, structure_approved, structure_iteration)
- Job model extended with Pydantic fields with proper defaults
- Database helper functions for CRUD operations
- Settings configuration with environment variable aliases

**04-02 FSM States & Guidance Collection:**
- StructureGuidanceStates FSM group with collecting, reviewing, modifying states
- 14 translation keys added to both Russian and Kazakh
- Guidance collection handlers for text and file upload (TXT, Markdown, DOCX)
- Integration hook in upload.py redirects to guidance flow

**04-03 Review & Modification Workflow:**
- Architect Agent accepts guidance parameter and injects into system prompt as seed/recommendation
- LLM-powered modification agent with MODIFICATION_PROMPT template
- Review and modification keyboards with bilingual support
- Review handlers with approve/modify/cancel actions
- 3-round modification limit enforced

**04-04 Integration & Testing:**
- Structure router registered in bot main.py dispatcher chain
- Pipeline runner checks for pre-approved structure before calling Architect
- Timeout handling (60s) with "Still working..." message
- 25 comprehensive tests covering all GUID requirements

---

_Verified: 2026-03-31T16:55:00Z_
_Verifier: the agent (gsd-verifier)_
