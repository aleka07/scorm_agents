# Phase 1: Project Cleanup & Language Detection - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2025-03-31
**Phase:** 01-Project Cleanup & Language Detection
**Areas discussed:** Project Cleanup Strategy, Language Detection Approach, Language Selection UX, Test Fixtures Location, Translation System, Error Localization, Bot Flow, Translation Format

---

## Project Cleanup Strategy

| Option | Description | Selected |
|--------|-------------|----------|
| Archive JSON files | Move `1_clean.json`, `2_clean.json` to archive/ | ✓ |
| Delete JSON files | Delete evaluation outputs permanently | |
| Keep JSON files | Keep in root, may be referenced | |

**User's choice:** Archive JSON files to `archive/`
**Notes:** User confirmed these are evaluation outputs that should be preserved but not in root.

---

## Cleanup Directories

| Option | Description | Selected |
|--------|-------------|----------|
| Delete dot-directories | Delete `.agent/` and `.gemini/` entirely | |
| Archive dot-directories | Move to `archive/dotdirs/` | ✓ |
| Keep dot-directories | Keep as they may have active configs | |

**User's choice:** Archive `.agent/` and `.gemini/` to `archive/dotdirs/`
**Notes:** These are tooling artifacts from previous IDE sessions.

---

## Configuration Files

| Option | Description | Selected |
|--------|-------------|----------|
| Keep model_capabilities.yaml | Keep in root - active configuration | ✓ |
| Move model_capabilities.yaml | Move to config/ or adapters/ | |
| Delete model_capabilities.yaml | Delete - config should be in pyproject.toml | |

**User's choice:** Keep `model_capabilities.yaml` in root (active configuration used by system)

---

## Image Asset

| Option | Description | Selected |
|--------|-------------|----------|
| Move image.png | Move to docs/ or assets/ directory | |
| Delete image.png | Not referenced anywhere in codebase | ✓ |
| Keep image.png | May be project logo or diagram | |

**User's choice:** Delete `image.png` (unreferenced asset in root)

---

## Test Directory

| Option | Description | Selected |
|--------|-------------|----------|
| Keep Docling_test/ | Still used for Docling testing | |
| Move to tests/fixtures/ | Move contents and delete directory | |
| Archive Docling_test/ | Superseded by newer test setup | ✓ |

**User's choice:** Archive `Docling_test/` directory

---

## Language Detection Approach

| Option | Description | Selected |
|--------|-------------|----------|
| Heuristic detection | Fast character frequency analysis | |
| LLM-based detection | Use vLLM to classify (more accurate) | |
| Hybrid approach | Heuristic first, LLM fallback | |
| **NO auto-detection** | Skip detection entirely | ✓ |

**User's choice:** **NO automatic language detection** — user explicitly selects language
**Notes:** User clarified: "мы принимаем любые доки на любых языках, задача САМ КУРС НАПИСАТЬ НА ЗАДАДНОМ языке" (we accept docs in any language, the task is to write the course in the given language)

---

## Detection Granularity

| Option | Description | Selected |
|--------|-------------|----------|
| Document-level only | Detect once per document | |
| Detect per-chunk | Granular detection for mixed docs | |
| **Skip detection** | No detection at all | ✓ |

**User's choice:** Skip detection entirely

---

## Language Override UX

| Option | Description | Selected |
|--------|-------------|----------|
| Bot confirmation flow | Bot asks to confirm/change after detection | |
| CLI flag override | `--language=ru\|kk` flag | |
| **Bot selection flow** | User selects via bot after upload | ✓ |
| Both interfaces | Support both bot and CLI | |

**User's choice:** Telegram bot flow: Upload → Language selection → Processing

---

## Language Lock Point

| Option | Description | Selected |
|--------|-------------|----------|
| Lock at pipeline start | Fixed for entire generation | |
| Allow per-module changes | Flexible but complex | |
| **Lock after structure approval** | After Architect Agent approval | ✓ |

**User's choice:** Lock language after Architect Agent generates structure and user approves it

---

## Test Fixtures Location

| Option | Description | Selected |
|--------|-------------|----------|
| **tests/fixtures/ with subdirs** | `tests/fixtures/ru/` and `tests/fixtures/kk/` | ✓ |
| tests/fixtures/ flat | Flat with naming convention | |
| tests/fixtures/lang/ subdirs | More explicit path | |

**User's choice:** Create `tests/fixtures/ru/` and `tests/fixtures/kk/` subdirectories

---

## UI Messages Organization

| Option | Description | Selected |
|--------|-------------|----------|
| **External translation files** | JSON/YAML files with keys | ✓ |
| Python code constants | Enum/dataclass with strings | |
| Standard gettext i18n | .po/.mo files | |

**User's choice:** External YAML translation files

---

## Error Localization

| Option | Description | Selected |
|--------|-------------|----------|
| English errors only | Technical errors stay in English | ✓ |
| User errors localized | Only user-facing errors translated | |
| All errors localized | Including technical/debug | |

**User's choice:** Technical/debug error messages stay in English, only user-facing messages in bot/UI are localized

---

## Bot Flow

| Option | Description | Selected |
|--------|-------------|----------|
| **Upload then language selection** | After document upload ask for language | ✓ |
| Global language setting | /settings command sets default | |
| Per-course with memory | Ask per course, remember last choice | |

**User's choice:** After document upload, bot asks: "Which language? 🇷🇺 Russian / 🇰🇿 Kazakh"

---

## Translation Format

| Option | Description | Selected |
|--------|-------------|----------|
| **YAML format** | Readable, supports comments, nested | ✓ |
| JSON format | Strict parsing, standard | |
| Python modules | Type-safe, IDE autocomplete | |

**User's choice:** YAML format (after explanation of options)
**Notes:** User initially didn't understand the question ("тут не понял"), asked for recommendation. Agent recommended YAML based on existing codebase patterns. User agreed.

---

## the agent's Discretion

**Areas where user deferred to the agent:**
- Translation file loading mechanism (cache at startup or lazy load)
- Specific YAML key nesting structure
- Fallback strategy for missing translation keys

---

## Deferred Ideas

**Ideas mentioned but noted for future phases:**
- None — discussion stayed strictly within Phase 1 scope

---

## Key Clarifications

**Language vs Document Language:**
User clarified that input document language does NOT determine output course language. The system accepts documents in ANY language, and the user explicitly selects what language the course should be generated in (Russian or Kazakh).

This means:
- NO auto-detection needed
- User uploads English PDF → selects Russian → course is in Russian
- User uploads Kazakh DOCX → selects Russian → course is in Russian
- User uploads Russian PDF → selects Kazakh → course is in Kazakh

**Testing Principle:**
Per requirements TEST-01 through TEST-08, all tests must use:
- REAL documents (not mocks)
- REAL vLLM endpoint (not mocked LLM calls)
- REAL ChromaDB, Docling, file system

---

*Discussion concluded: 2025-03-31*
