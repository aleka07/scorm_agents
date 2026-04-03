# SCORM Agents — Question Bank & Separate Assessment SCOs

## What This Is

AI-powered SCORM 1.2 course generator that transforms corporate documents into interactive e-learning packages. Supports document ingestion via Docling, AI-driven course structure design with Architect Agent, RAG-grounded content generation with Writer Agent, and assessment generation.

**This enhancement (v1.3) focuses on:** Multi-pass question generation with variation storage in a Question Bank, separate Assessment SCOs from lesson content SCOs, and improved SCORM 1.2 packaging with distinct Lesson, Module Test, and Final Test SCO types.

## Core Value

Users receive SCORM courses with comprehensive assessment coverage: each lesson feeds a Question Bank with multiple question variations, module tests provide formative assessment with randomized questions from lesson banks, and a final comprehensive test ensures mastery. Separate SCOs enable independent tracking and reporting in LMS systems.

## Requirements

### Validated (v1.2 Shipped)

- ✓ Document ingestion (PDF, DOCX, PPTX) via Docling — existing
- ✓ AI-driven course structure design (Architect Agent) — existing
- ✓ RAG-grounded content generation (Writer Agent) — existing
- ✓ Assessment generation (MCQ, True/False, Matching) — existing
- ✓ SCORM 1.2 packaging with HTML templates — existing
- ✓ Chamilo LMS compatibility — existing
- ✓ Parallel lesson generation via LangGraph — existing
- ✓ ChromaDB vector storage with embeddings — existing
- ✓ ORG-01 through ORG-07: Project reorganization — v1.2 Phase 01
- ✓ LANG-02 through LANG-05: Russian/Kazakh language support — v1.2 Phase 01
- ✓ TERM-01 through TERM-11: Terminology localization (no anglicisms) — v1.2 Phase 02
- ✓ CONT-01 through CONT-06: Small document handling with complete preservation — v1.2 Phase 03
- ✓ GUID-01 through GUID-08: User guidance collection and storage — v1.2 Phase 04

### Active (v1.3 Next Milestone)

- [ ] **QBANK-01**: Create Question Bank SQLite table schema for storing question variations
- [ ] **QBANK-02**: Implement 3-pass question generation per lesson with variation strategy
- [ ] **QBANK-03**: Store all question variations with metadata (lesson_id, module_id, difficulty, question_type)
- [ ] **QBANK-04**: Implement random question selection from bank for test generation
- [ ] **QBANK-05**: Add deduplication logic to avoid identical questions in same test

- [ ] **SCO-01**: Create LessonSCO type for content-only SCOs (no assessments)
- [ ] **SCO-02**: Create ModuleTestSCO type for module-level assessments
- [ ] **SCO-03**: Create FinalTestSCO type for comprehensive final exam
- [ ] **SCO-04**: Update manifest generator to output separate SCO items
- [ ] **SCO-05**: Update manifest structure: lessons → module tests → final test
- [ ] **SCO-06**: Set mastery_score=80% for all assessment SCOs

- [ ] **TMPL-01**: Remove navigation bar (prev/next lesson buttons) from lesson.html.j2
- [ ] **TMPL-02**: Create test.html.j2 template for assessment SCOs
- [ ] **TMPL-03**: Ensure lesson templates rely on LMS-provided navigation

- [ ] **PIPE-01**: Implement sequential generation: wait for all lessons in module before generating module questions
- [ ] **PIPE-02**: Ensure only real tests (no mocks) in question generation pipeline
- [ ] **PIPE-03**: Add question quality filtering (optional scoring mechanism)

- [ ] **TEST-09**: Real end-to-end tests with question bank verification
- [ ] **TEST-10**: Test random selection produces valid question sets
- [ ] **TEST-11**: Test separate SCOs load correctly in LMS

### Out of Scope

| Feature | Reason |
|---------|--------|
| xAPI support | SCORM 1.2 sufficient for current users, xAPI in future milestone |
| Adaptive/personalized questioning | Complex algorithm, defer to v1.4 |
| Question difficulty calibration | Manual curation needed, out of scope |
| Manual question editing UI | Bot-only interface for now |
| Export question bank to external formats | Internal storage only |
| Real-time question analytics | LMS provides tracking, no additional analytics layer |
| Video-based questions | High complexity, text-only for v1.3 |
| Gamification elements (badges, points) | Out of scope for assessment focus |

## Context

**v1.2 Shipped:** 2026-04-03 (24 days, 83+ tests, 4 phases complete)

**Technical Environment:**
- Python 3.12 with LangGraph/LangChain agent framework
- Qwen models via vLLM (OpenAI-compatible API)
- ChromaDB for vector storage
- Docling for document processing
- Telegram Bot (aiogram) for user interaction
- SCORM 1.2 output format
- Russian and Kazakh language support with native terminology
- SQLite for persistence (jobs table exists from v1.2)

**Shipped Features (v1.2):**
1. Russian/Kazakh language selection with native terminology (19-key glossary)
2. 19-key terminology glossary integrated in all agent prompts
3. Small document detection with complete content preservation
4. User guidance workflow for custom course structure (/structure command)
5. Real document test infrastructure (83+ tests)
6. Smart justification CSS for Cyrillic typography
7. Jobs table for async job queue with SQLite

## Constraints

- **Tech Stack:** Must use existing Qwen models via vLLM — cannot switch to GPT-4 or other APIs for cost reasons
- **Timeline:** Target completion within 2-3 weeks for v1.3 enhancements
- **Compatibility:** Must maintain Chamilo LMS compatibility (SCORM 1.2)
- **Dependencies:** LangGraph, Docling, ChromaDB versions must remain stable
- **Performance:** Question generation should not increase course generation time by >30% (3-pass overhead)
- **Data Privacy:** All processing stays on-premise (vLLM local), no external APIs for question generation
- **Testing:** NO MOCK TESTS — only real end-to-end tests that verify actual functionality
- **Brownfield Testing:** All database schema changes must test both fresh installs AND upgrade paths
- **Assessment Mix:** Module tests: 10 questions (5 MCQ, 3 True/False, 2 Matching), Final test: 20 questions

## Key Decisions

| Decision | Rationale | Status |
|----------|-----------|--------|
| Separate SCOs for assessments | Enables independent tracking in LMS, per SCORM best practices | 📝 Planned — SCO-01 to SCO-06 |
| Question Bank with 3-pass generation | Ensures coverage and variety, reduces duplicate content | 📝 Planned — QBANK-01 to QBANK-05 |
| Sequential module question generation | Must wait for all lessons to complete to access full question bank | 📝 Planned — PIPE-01 |
| Remove internal lesson navigation | LMS provides navigation, reduces template complexity | 📝 Planned — TMPL-01 |
| mastery_score=80% for all tests | Standard competency threshold for corporate training | 📝 Planned — SCO-06 |
| SQLite for question bank storage | Existing infrastructure, no new dependencies needed | 📝 Planned — QBANK-01 |

## Open Questions (For Phase Planning Discussion)

**Parallel vs Sequential Trade-offs:**
- Current pipeline is parallel per-lesson — how to coordinate sequential module test generation?
- Proposal: Module test generation as separate pipeline stage after lesson completion

**Deduplication Strategy:**
- Semantic similarity threshold vs exact text matching?
- Per-module deduplication or global deduplication?
- Default: Semantic similarity with 0.85 threshold, per-module scope

**Question Quality Scoring/Filtering:**
- LLM-based quality score (1-5) for each generated question?
- Filter questions below threshold (e.g., score < 3) from selection pool?
- Default: Quality score stored but not filtered initially

**RAG vs Full-Content Context for Question Generation:**
- Use RAG chunks (current) vs full lesson content (more context, slower)?
- Hybrid: RAG for efficiency, full-content for small documents

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-04-03 — v1.3 milestone initialization*
