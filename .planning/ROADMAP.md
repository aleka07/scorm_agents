# Roadmap: SCORM Agents — Language & UX Enhancement

**Milestone:** v1.1 Language & UX  
**Target Completion:** 2025-04-14  
**Phases:** 5  
**Total Requirements:** 46  
**Testing Principle:** NO MOCK TESTS — Real tests only

---

## Phase 1: Project Cleanup & Language Detection
**Goal:** Clean project structure and implement manual language selection for Russian/Kazakh (no auto-detection per D-07)
**Requirements:** LANG-01 to LANG-05, ORG-01 to ORG-08, TEST-01 to TEST-08 (21 total)
**Plans:** 4 plans in 2 waves
**Status:** ✅ COMPLETE

**Plan List:**
- [x] 01-01-PLAN.md — Project cleanup: archive non-essential files, update README (ORG-01 to ORG-08)
- [x] 01-02-PLAN.md — Translation infrastructure: YAML files for Russian/Kazakh, loader module (LANG-04, LANG-05)
- [x] 01-03-PLAN.md — Bot integration: LanguageStates, keyboard, handlers, DB persistence (LANG-02, LANG-03)
- [x] 01-04-PLAN.md — Testing: Real documents in fixtures, test suite, bot registration (TEST-01, TEST-02, TEST-06, TEST-08)

**Success Criteria:**
1. ✅ Project structure is clean with all non-essential files moved to archive/
2. ✅ **Manual language selection works** for Russian and Kazakh (no auto-detection per D-07)
3. ✅ User explicitly selects language after document upload
4. ✅ All UI messages have Russian and Kazakh versions
5. ✅ Tests pass with REAL documents — 22 tests passing (no mocks)
6. ✅ Language router registered in bot main.py

**Completed Date:** 2026-03-31
**Summary:** See `.planning/phases/01-project-cleanup-language-detection/01-04-SUMMARY.md`

---

## Phase 2: Terminology & Anglicism Removal
**Goal:** Replace all English educational terms with proper Russian/Kazakh equivalents
**Requirements:** TERM-01 to TERM-11 (11 total)
**Plans:** 4 plans in 3 waves
**Status:** ✅ COMPLETE

**Plan List:**
- [x] 02-01-PLAN.md — Terminology glossary: Extend ru.yaml and kk.yaml with terminology section, add smart justification CSS (TERM-07, TERM-08)
- [x] 02-02-PLAN.md — Renderer localization: _prepare_ui_strings() for pre-translation, template updates, smart justification logic (TERM-04, TERM-11)
- [x] 02-03-PLAN.md — Agent prompts: Thread language through pipeline, dynamic terminology in assessment and architect prompts (TERM-01, TERM-02, TERM-03, TERM-05, TERM-06, TERM-09, TERM-10)
- [x] 02-04-PLAN.md — Test suite: Comprehensive terminology tests, bot integration verification, validation of all TERM requirements (TERM-01 to TERM-11)

**Success Criteria:**
1. All assessment types use localized terms
2. Course navigation uses native language
3. Terminology glossaries exist for both languages
4. Generated content has no anglicisms
5. User acceptance testing confirms natural language
6. Smart justification CSS works for long paragraphs

**Key Risks:**
- Context-appropriate term selection (some terms may need variation)
- Backward compatibility with existing courses

---

## Phase 3: Small Document Handling
**Goal:** Ensure complete content preservation for small compliance documents
**Requirements:** CONT-01 to CONT-06 (6 total)
**Plans:** 3 plans in 3 waves
**Status:** 📝 PLANNED

**Plan List:**
- [x] 03-01-PLAN.md — Configuration infrastructure: Add 4 Settings fields, detection functions, .env.example docs (CONT-04, CONT-05, CONT-01)
- [x] 03-02-PLAN.md — Pipeline integration: Wire detection into both remote/local paths, chunker parameters, skip heading filter (CONT-01, CONT-02, CONT-03, CONT-06)
- [x] 03-03-PLAN.md — Test suite: Comprehensive tests for all CONT requirements with real fixtures (CONT-01 to CONT-06)

**Success Criteria:****
1. Small documents (<10 pages) are detected automatically
2. Complete preservation mode captures 100% of content
3. Chunking strategy adapts based on document size
4. Configuration is flexible via environment variables
5. Safety instruction documents work correctly end-to-end

**Key Risks:**
- Performance impact of large chunks
- Edge cases in document size detection

---

## Phase 4: User Guidance Integration
**Goal:** Add human-in-the-loop for course structure with custom outline support
**Requirements:** GUID-01 to GUID-08 (8 total)
**Plans:** 4 plans in 3 waves
**Status:** ✅ COMPLETE

**Plan List:**
- [x] 04-01-PLAN.md — Database and infrastructure: Migration #2 for jobs table, DB helper functions, settings configuration for guidance limits (GUID-03, GUID-08)
- [x] 04-02-PLAN.md — FSM states and guidance collection: StructureGuidanceStates FSM, guidance collection handlers via text/file upload, translation strings (GUID-01, GUID-02, GUID-03)
- [x] 04-03-PLAN.md — Review and modification workflow: Architect guidance parameter, LLM-powered modification agent, review/approve/modify handlers, action keyboards (GUID-04, GUID-05, GUID-06, GUID-07)
- [x] 04-04-PLAN.md — Integration and testing: Router registration, pipeline runner approval check, Architect timeout handling, end-to-end test suite (GUID-01, GUID-02, GUID-03, GUID-08)

**Wave Structure:**
- Wave 1: 04-01 (Database/Infrastructure)
- Wave 2: 04-02, 04-03 (FSM/Collection + Review/Modification in parallel)
- Wave 3: 04-04 (Integration/Testing, depends on all prior)

**Success Criteria:**
1. ✅ Users can provide custom course outline via bot
2. ✅ Architect Agent presents structure for approval
3. ✅ User can request modifications before proceeding
4. ✅ Approved structure is stored and used for generation
5. ✅ Workflow is intuitive for non-technical users

**Completed Date:** 2026-03-31
**Summary:** See `.planning/phases/04-user-guidance-integration/04-04-SUMMARY.md`

---

## Phase 5: Integration & Polish
**Goal:** Integrate all features, end-to-end testing, documentation
**Requirements:** None (integration phase)
**Plans:** 4 plans in 2 waves
**Status:** 📝 PLANNED

**Plan List:**
- [ ] 05-04-PLAN.md — Agent language respect fix: Update prompts to respect user-selected language (ru/kk) instead of source document language
- [ ] 05-01-PLAN.md — E2E integration testing: Russian/Kazakh documents with full feature integration (D-01 to D-04)
- [ ] 05-02-PLAN.md — Documentation updates: README.md, .env.example, known limitations (D-09 to D-12)
- [ ] 05-03-PLAN.md — Quality gates and final validation: test suite, translations, migrations, release readiness (D-13 to D-20)

**Wave Structure:**
- Wave 1: 05-04, 05-01, 05-02 (Language fix + E2E testing + Documentation in parallel)
- Wave 2: 05-03 (Quality gates, depends on Wave 1)

**Success Criteria:**
1. All v1 features work together seamlessly
2. End-to-end test passes for Russian and Kazakh documents
3. Documentation is updated (README, usage guides)
4. Performance benchmarks meet targets
5. Ready for user testing

---

## Requirement-to-Phase Mapping

| Phase | Requirements | Count |
|-------|-------------|-------|
| 1 | LANG-01-05, ORG-01-08, TEST-01-08 | 21 |
| 2 | TERM-01-11 | 11 |
| 3 | CONT-01-06 | 6 |
| 4 | GUID-01-08 | 8 |
| 5 | Integration | 0 |
| **Total** | | **46** |

---

## Timeline

```
Week 1: Phase 1 (Cleanup + Language Detection)
Week 2: Phase 2 (Terminology) + Phase 3 (Small docs)
Week 3: Phase 4 (Guidance) + Phase 5 (Integration)
```

---

## Critical Path

1. **ORG cleanup** → Unblocks all other work
2. **Language detection** → Required for all language features
3. **Terminology system** → Required for content generation
4. **Guidance workflow** → Final major UX change

---

## Definition of Done (Milestone)

- [ ] All 46 v1 requirements implemented
- [ ] All success criteria for each phase met
- [ ] **End-to-end tests use REAL data and REAL LLM calls** — NO mocks
- [ ] Documentation updated
- [ ] Code review completed
- [ ] User acceptance testing successful

**Testing Principle:** MOCK TESTS ARE FORBIDDEN. Every test must verify actual functionality with real documents, real database, real embeddings, and real vLLM calls. Tests must prove features work in production.

---

*Last updated: 2026-03-31 after Plan 05-04 creation — Critical language bug fix added to Phase 5*
