# Milestones

## v1.3 Question Bank & Assessment SCOs (In Progress)

**Planned Phases:** 4 phases (5-8), 11 plans estimated
**Status:** Initialized 2026-04-03

**Key Goals:**

- Question Bank with 3-pass question generation per lesson
- Separate SCO types: LessonSCO, ModuleTestSCO, FinalTestSCO
- mastery_score=80% for all assessments
- Random question selection from bank with deduplication
- Updated SCORM manifest structure (lessons → module tests → final test)
- Navigation removal from lesson templates (LMS-provided)

**Open Questions:**

- Parallel vs sequential trade-offs for module test generation
- Deduplication strategy (semantic similarity threshold)
- Question quality scoring implementation
- RAG vs full-content context for generation

---

## v1.2 Language & UX Enhancement (Shipped: 2026-04-03)

**Phases completed:** 4 phases, 15+ plans, 83+ tests passing

**Key accomplishments:**

- Russian/Kazakh language selection with native terminology (19-key glossary)
- Small document detection with complete content preservation (CONT-01 to CONT-06)
- User guidance workflow for custom course structure (/structure command)
- Real document test infrastructure with async fixtures
- Smart justification CSS for Cyrillic typography
- 83+ passing tests with real documents (no mocks)
- Telegram bot with language persistence and structure review UI

---

*See .planning/milestones/v1.2-ROADMAP.md for full v1.2 archive*
*See .planning/PROJECT.md for current milestone details*
