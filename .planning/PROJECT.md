# SCORM Agents — Language & UX Enhancement

## What This Is

AI-powered SCORM 1.2 course generator that transforms corporate documents into interactive e-learning packages. Currently supports document ingestion via Docling, AI-driven course structure design with Architect Agent, RAG-grounded content generation with Writer Agent, and assessment generation.

**This enhancement focuses on:** Multi-language support (Russian/Kazakh), removal of anglicisms from generated content, improved handling of small documents (complete content preservation), and user guidance integration for course customization.

## Core Value

Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

## Requirements

### Validated

- ✓ Document ingestion (PDF, DOCX, PPTX) via Docling — existing
- ✓ AI-driven course structure design (Architect Agent) — existing
- ✓ RAG-grounded content generation (Writer Agent) — existing
- ✓ Assessment generation (MCQ, True/False, Matching) — existing
- ✓ SCORM 1.2 packaging with HTML templates — existing
- ✓ Chamilo LMS compatibility — existing
- ✓ Parallel lesson generation via LangGraph — existing
- ✓ ChromaDB vector storage with embeddings — existing
- ✓ ORG-01: Audit and reorganize project structure — validated in Phase 01
- ✓ ORG-02: Move non-relevant/experimental files to archive/ — validated in Phase 01
- ✓ ORG-03: Clean up root directory — validated in Phase 01
- ✓ ORG-04: Update documentation to reflect new structure — validated in Phase 01
- ✓ ORG-05: Create archive/ with organized subdirectories — validated in Phase 01
- ✓ ORG-06: Remove image.png and other artifacts from root — validated in Phase 01
- ✓ ORG-07: Ensure all source code remains under src/ — validated in Phase 01
- ✓ ORG-08: Ensure all tests remain under tests/ — validated in Phase 01
- ✓ LANG-02: Add Kazakh language support for bot messages — validated in Phase 01
- ✓ LANG-03: Create language detection and selection system — validated in Phase 01
- ✓ LANG-04: Localize UI strings and bot messages (ru/kk) — validated in Phase 01
- ✓ LANG-05: Error messages are localized — validated in Phase 01
- ✓ TERM-02: Create terminology glossary for Russian education domain — validated in Phase 02
- ✓ TERM-03: Create terminology glossary for Kazakh education domain — validated in Phase 02
- ✓ TERM-04: Update assessment types to use localized terms — validated in Phase 02
- ✓ TERM-01: Replace anglicisms with native terms (True/False → Верно/Неверно) — validated in Phase 02
- ✓ TERM-05: Replace "Learner" with native equivalents — validated in Phase 02
- ✓ TERM-06: Replace "Learning objectives" in prompts — validated in Phase 02
- ✓ TERM-07: Create terminology glossary (Russian) — validated in Phase 02
- ✓ TERM-08: Create terminology glossary (Kazakh) — validated in Phase 02
- ✓ TERM-09: Assessment prompts use glossary terms — validated in Phase 02
- ✓ TERM-10: Architect prompts use glossary terms — validated in Phase 02
- ✓ TERM-11: Renderer uses localized terminology — validated in Phase 02

### Active

- [ ] LANG-01: Add Russian language support for all generated content
- [ ] CONT-01: Implement small document detection logic
- [ ] CONT-02: Ensure 100% content inclusion for documents under threshold (e.g., <10 pages or <5000 words)
- [ ] CONT-03: Adjust chunking strategy for small documents (larger chunks, no overlap)
- [ ] CONT-04: Add configuration option for "complete preservation mode"
- [ ] GUID-01: Add user input flow for course structure guidance
- [ ] GUID-02: Allow users to provide custom course outline via bot
- [ ] GUID-03: Support "review and approve" workflow for Architect Agent proposals
- [ ] GUID-04: Enable editing of generated course structure before content generation

### Out of Scope

- English language optimization — not priority, focus on ru/kk first
- xAPI support — defer to future milestone
- Video content generation — high complexity, not core to current value
- Mobile app — web-first, mobile later
- Real-time collaborative editing — not needed for current use case
- Advanced analytics/tracking beyond SCORM 1.2 — defer

## Context

**Technical Environment:**
- Python 3.12 with LangGraph/LangChain agent framework
- Qwen models via vLLM (OpenAI-compatible API)
- ChromaDB for vector storage
- Docling for document processing
- Telegram Bot (aiogram) for user interaction
- SCORM 1.2 output format

**Current Pain Points:**
1. Generated content uses English educational terminology ("True/False", "Learning objectives") which is inappropriate for Russian/Kazakh corporate training
2. Small compliance documents (safety instructions, regulations) may lose critical information due to aggressive chunking
3. Users have no way to guide course structure — Architect Agent decides autonomously
4. Project structure has accumulated technical debt and unused files

**User Base:**
- Corporate trainers in Kazakhstan
- HR departments creating compliance training
- Small-medium businesses needing quick course generation
- Education sector (schools, universities)

**Prior Work:**
- Original system designed for English content
- Chunking optimized for large documents (50+ pages)
- Architect Agent uses autonomous ReAct pattern without human-in-the-loop

## Constraints

- **Tech Stack:** Must use existing Qwen models via vLLM — cannot switch to GPT-4 or other APIs for cost reasons
- **Timeline:** Target completion within 2-3 weeks for v1 enhancements
- **Compatibility:** Must maintain Chamilo LMS compatibility
- **Dependencies:** LangGraph, Docling, ChromaDB versions must remain stable
- **Performance:** Language detection/processing should not increase generation time by >20%
- **Data Privacy:** All processing stays on-premise (vLLM local), no external translation APIs
- **Testing:** NO MOCK TESTS — only real end-to-end tests that verify actual functionality with real documents and real LLM calls. Tests must prove features work in production conditions.
- **Brownfield Testing:** All infrastructure changes (DB schema, config formats) must test both fresh installs AND upgrade paths from existing deployments

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| Use native terminology instead of transliteration | Kazakh/Russian education uses established native terms, not anglicized loanwords | ✓ Validated in Phase 02 — Terminology glossary integrated in all agent prompts and renderer |
| Threshold-based small document handling | Complete preservation for docs <10 pages balances thoroughness with performance | — Pending |
| Human-in-the-loop for course structure | Users need control over training content for compliance accuracy | — Pending |
| Project cleanup before feature work | Technical debt slows development, clean slate enables faster iteration | ✓ Validated in Phase 01 |
| Brownfield testing mandatory | Production has existing state (DB, configs) — test upgrade paths, not just fresh installs | ✓ Validated in Phase 01 — see LESSONS.md |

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
*Last updated: 2026-03-31 after Phase 02 completion*  
*See also: [LESSONS.md](./LESSONS.md) — Quality gates and retrospective*
