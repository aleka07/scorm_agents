# SCORM Agents — Language & UX Enhancement

## What This Is

AI-powered SCORM 1.2 course generator that transforms corporate documents into interactive e-learning packages. Currently supports document ingestion via Docling, AI-driven course structure design with Architect Agent, RAG-grounded content generation with Writer Agent, and assessment generation.

**This enhancement focuses on:** Multi-language support (Russian/Kazakh), removal of anglicisms from generated content, improved handling of small documents (complete content preservation), and user guidance integration for course customization.

## Core Value

Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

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
- ✓ GUID-01, GUID-02, GUID-03, GUID-08: User guidance collection and storage — v1.2 Phase 04

### Active (Next Milestone)

- [ ] LANG-01: Add Russian language support for all generated content
- [ ] CONT-01: Implement small document detection logic
- [ ] GUID-04 through GUID-07: Full review/approve/modify workflow (partial in v1.1)
- [ ] ORG-08: Remove unused scripts from root

### Out of Scope

- English language optimization — not priority, focus on ru/kk first
- xAPI support — defer to future milestone
- Video content generation — high complexity, not core to current value
- Mobile app — web-first, mobile later
- Real-time collaborative editing — not needed for current use case
- Advanced analytics/tracking beyond SCORM 1.2 — defer

## Context

**v1.2 Shipped:** 2026-04-03 (24 days, 13,854 LOC Python)

**Technical Environment:**
- Python 3.12 with LangGraph/LangChain agent framework
- Qwen models via vLLM (OpenAI-compatible API)
- ChromaDB for vector storage
- Docling for document processing
- Telegram Bot (aiogram) for user interaction
- SCORM 1.2 output format
- Russian and Kazakh language support with native terminology
- Complete preservation mode for small compliance documents
- Human-in-the-loop structure guidance workflow

**Shipped Features:**
1. Russian/Kazakh language selection with native terminology (no anglicisms)
2. 19-key terminology glossary integrated in all agent prompts
3. Small document detection with complete content preservation
4. User guidance workflow for custom course structure (/structure command)
5. Real document test infrastructure (22+ tests)
6. Smart justification CSS for Cyrillic typography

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
| Use native terminology instead of transliteration | Kazakh/Russian education uses established native terms, not anglicized loanwords | ✓ Validated — All UI and generated content uses native terms (Верно/Неверно, Дұрыс/Қате) |
| Threshold-based small document handling | Complete preservation for docs <10 pages balances thoroughness with performance | ✓ Validated — CONT-01 through CONT-06 implemented and tested |
| Human-in-the-loop for course structure | Users need control over training content for compliance accuracy | ✓ Validated — /structure command with review workflow implemented |
| Project cleanup before feature work | Technical debt slows development, clean slate enables faster iteration | ✓ Validated — All ORG requirements satisfied |
| Brownfield testing mandatory | Production has existing state (DB, configs) — test upgrade paths | ✓ Validated — Migration system with version tracking implemented |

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
*Last updated: 2026-04-03 after v1.2 milestone completion*  
*Milestone archive: .planning/milestones/v1.2-ROADMAP.md*  
*See also: [LESSONS.md](./LESSONS.md) — Quality gates and retrospective*
