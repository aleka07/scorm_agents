# Requirements: SCORM Agents — Language & UX Enhancement

**Defined:** 2025-03-31
**Core Value:** Users can convert their corporate documents into complete, culturally-appropriate SCORM courses in Russian or Kazakh without anglicisms, with full content preservation for compliance/safety documents, and with user control over course structure.

## v1 Requirements

### Language Support

- [ ] **LANG-01**: System detects document language (ru/kk) automatically
- [ ] **LANG-02**: User can manually override language selection
- [ ] **LANG-03**: All generated course content is in detected/selected language
- [ ] **LANG-04**: UI messages and bot responses support ru/kk localization
- [ ] **LANG-05**: Error messages are localized

### Terminology & Anglicisms

- [ ] **TERM-01**: Replace "True/False" with "Верно/Неверно" (ru) / "Дұрыс/Қате" (kk)
- [ ] **TERM-02**: Replace "Knowledge check" with "Проверка знаний" (ru) / "Білімді тексеру" (kk)
- [ ] **TERM-03**: Replace "Matching" with "Сопоставление" (ru) / "Сәйкестендіру" (kk)
- [ ] **TERM-04**: Replace "Next lesson / Previous lesson" with "Следующий урок / Предыдущий урок" (ru) / "Келесі сабақ / Алдыңғы сабақ" (kk)
- [ ] **TERM-05**: Replace "Learner" with "Обучающийся" (ru) / "Оқушы" (kk)
- [ ] **TERM-06**: Replace "Learning objectives" with "Цели обучения" (ru) / "Оқу мақсаттары" (kk)
- [ ] **TERM-07**: Create terminology glossary file (YAML/JSON) for Russian
- [ ] **TERM-08**: Create terminology glossary file (YAML/JSON) for Kazakh
- [ ] **TERM-09**: Update assessment generation prompts to use glossary terms
- [ ] **TERM-10**: Update course structure prompts to use glossary terms
- [ ] **TERM-11**: Update UI template strings to use glossary terms

### Small Document Handling

- [x] **CONT-01**: Detect small documents (<10 pages or <5000 words)
- [x] **CONT-02**: For small documents: use larger chunks (min 1000 tokens) with 0 overlap
- [x] **CONT-03**: For small documents: include 100% of content in course
- [x] **CONT-04**: Add configuration flag `COMPLETE_PRESERVATION_MODE`
- [x] **CONT-05**: Document threshold is configurable via env var
- [x] **CONT-06**: Add logging for chunking strategy selection

### User Guidance Integration

- [x] **GUID-01**: Add bot command `/structure` for user to provide custom outline
- [x] **GUID-02**: Accept course outline as text, markdown, or file upload
- [x] **GUID-03**: Parse user outline into structured format (JSON)
- [ ] **GUID-04**: Use user outline as seed for Architect Agent (not replacement)
- [ ] **GUID-05**: Architect Agent presents proposal for user review/approval
- [ ] **GUID-06**: User can request modifications to proposed structure
- [ ] **GUID-07**: User can approve structure to proceed to generation
- [x] **GUID-08**: Store user-approved structure for content generation phase

### Project Reorganization

- [x] **ORG-01**: Audit all files in project root
- [x] **ORG-02**: Move non-essential files to `archive/` directory
- [x] **ORG-03**: Delete or archive files not referenced in codebase
- [x] **ORG-04**: Clean up `other_stuff/` directory (already created in checkpoint)
- [x] **ORG-05**: Update README.md with current project structure
- [x] **ORG-06**: Ensure all source code is under `src/`
- [x] **ORG-07**: Ensure tests are under `tests/`
- [ ] **ORG-08**: Remove unused scripts from root

## v2 Requirements

### Enhanced Language Support

- **LANG-06**: Support mixed-language documents
- **LANG-07**: Add Uzbek language support
- **LANG-08**: Language-specific formatting (dates, numbers)

### Advanced Guidance

- **GUID-09**: Visual course structure editor
- **GUID-10**: Template-based course creation
- **GUID-11**: Save/load user course templates

### Content Enhancements

- **CONT-07**: Smart content summarization for large documents (opposite of complete preservation)
- **CONT-08**: Content importance scoring
- **CONT-09**: Highlight critical sections that must be included

### Testing & Quality

- [ ] **TEST-01**: All tests use REAL documents (not mocks) — sample PDF/DOCX files in `tests/fixtures/`
- [ ] **TEST-02**: Language detection tested with real Russian and Kazakh documents
- [ ] **TEST-03**: Terminology verified by generating real SCORM packages and checking output
- [ ] **TEST-04**: Small document handling tested with real 3-5 page compliance documents
- [ ] **TEST-05**: End-to-end tests generate real courses and verify in Chamilo LMS
- [ ] **TEST-06**: NO mock LLM calls — all tests use actual vLLM endpoint
- [ ] **TEST-07**: Performance tests measure real generation times
- [ ] **TEST-08**: Integration tests use real ChromaDB, real Docling, real file system

## Out of Scope

| Feature | Reason |
|---------|--------|
| English optimization | Focus on ru/kk first, English works adequately |
| xAPI export | SCORM 1.2 sufficient for current users |
| Video generation | High complexity, not core to document-to-course value |
| Mobile app | Web-first approach, mobile later if needed |
| Real-time collaboration | Single-user workflow is current focus |
| Advanced analytics | SCORM tracking sufficient for v1 |
| OCR for scanned PDFs | Docling handles this, out of scope for this milestone |
| Multi-tenant SaaS | On-premise deployment is requirement |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| LANG-01 | Phase 1 | Pending |
| LANG-02 | Phase 1 | Pending |
| LANG-03 | Phase 1 | Pending |
| LANG-04 | Phase 1 | Pending |
| LANG-05 | Phase 1 | Pending |
| TERM-01 | Phase 2 | Pending |
| TERM-02 | Phase 2 | Pending |
| TERM-03 | Phase 2 | Pending |
| TERM-04 | Phase 2 | Pending |
| TERM-05 | Phase 2 | Pending |
| TERM-06 | Phase 2 | Pending |
| TERM-07 | Phase 2 | Pending |
| TERM-08 | Phase 2 | Pending |
| TERM-09 | Phase 2 | Pending |
| TERM-10 | Phase 2 | Pending |
| TERM-11 | Phase 2 | Pending |
| CONT-01 | Phase 3 | Complete |
| CONT-02 | Phase 3 | Complete |
| CONT-03 | Phase 3 | Complete |
| CONT-04 | Phase 3 | Complete |
| CONT-05 | Phase 3 | Complete |
| CONT-06 | Phase 3 | Complete |
| GUID-01 | Phase 4 | Complete |
| GUID-02 | Phase 4 | Complete |
| GUID-03 | Phase 4 | Complete |
| GUID-04 | Phase 4 | Pending |
| GUID-05 | Phase 4 | Pending |
| GUID-06 | Phase 4 | Pending |
| GUID-07 | Phase 4 | Pending |
| GUID-08 | Phase 4 | Complete |
| ORG-01 | Phase 1 | Complete |
| ORG-02 | Phase 1 | Complete |
| ORG-03 | Phase 1 | Complete |
| ORG-04 | Phase 1 | Complete |
| ORG-05 | Phase 1 | Complete |
| ORG-06 | Phase 1 | Complete |
| ORG-07 | Phase 1 | Complete |
| ORG-08 | Phase 1 | Pending |

**Coverage:**
- v1 requirements: 38 total
- Mapped to phases: 38
- Unmapped: 0 ✓

---
*Requirements defined: 2025-03-31*
*Last updated: 2025-03-31 after initialization*
