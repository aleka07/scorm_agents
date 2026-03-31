# Phase 4: User Guidance Integration - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-31
**Phase:** 04-User Guidance Integration
**Areas discussed:** Outline Input Format, Workflow Integration Point, Review Presentation Style, Modification Interface, Approval Flow Design

---

## Outline Input Format

| Option | Description | Selected |
|--------|-------------|----------|
| Free text only | Plain text description | |
| Simple markup | Structured text format | |
| JSON structure | YAML/JSON format | |
| Hybrid approach | Free text default + file upload option | ✓ |

**User's choice:** Гибридный подход (Hybrid approach)
**Notes:** User selected hybrid - free text as default, file upload for complex cases. User also confirmed: "Да, несколько форматов" for file upload support.

---

## File Upload Support

| Option | Description | Selected |
|--------|-------------|----------|
| No file upload | Text only in message | |
| Yes, multiple formats | TXT, Markdown, DOCX | ✓ |

**User's choice:** Yes, multiple formats (TXT, Markdown, DOCX)
**Notes:** Supported formats: TXT, Markdown, DOCX with structure description

---

## Workflow Integration Point

| Option | Description | Selected |
|--------|-------------|----------|
| Replace syllabus config | Replace hours/sections with structure | |
| Optional step after config | Ask after hours/sections selection | ✓ |
| Separate command | /structure command independent of flow | |
| Mandatory review | Always show structure before generating | |

**User's choice:** Опциональный шаг после config (Optional step after config)
**Notes:** After syllabus config (hours/sections), ask "Want to describe structure?"

---

## Architect Agent Behavior

| Option | Description | Selected |
|--------|-------------|----------|
| Strict following | Use user structure exactly without changes | |
| Architect supplements | Use as seed, Architect can adapt | ✓ |
| Ignore guidance | Only show after generation | |

**User's choice:** Да но не сильно (Yes but not strictly)
**Notes:** Architect uses guidance as recommendation/seed, but can improve/adapt. User confirmed new flow: guidance BEFORE Architect call, not review after.

---

## Review Presentation Style

| Option | Description | Selected |
|--------|-------------|----------|
| Compact summary | High-level stats only | ✓ |
| Detailed list | All modules/lessons shown | |
| Hierarchy + drill-down | Expandable sections | |

**User's choice:** Компактная сводка (Compact summary)
**Notes:** Show: "Course Title (N modules, M lessons, ~X hours)" with Approve/Modify/Cancel buttons

---

## Modification Interface

| Option | Description | Selected |
|--------|-------------|----------|
| Free text only | Natural language requests | |
| Structured buttons | Add/Remove/Rename buttons | |
| Combined | Buttons + LLM-powered text | ✓ |

**User's choice:** Комбинированный (Combined)
**Notes:** Action buttons for simple edits + free text for complex changes. User clarified: use LLM (not NLP) for text interpretation.

---

## Approval Flow Design

| Option | Description | Selected |
|--------|-------------|----------|
| One round only | Single review cycle | |
| Unlimited rounds | Multiple iterations until satisfied | |
| Limited iterations | Up to N rounds | ✓ |

**User's choice:** Ограниченные итерации (Limited iterations)
**Notes:** Up to 3 rounds of modifications, then force approve/cancel decision

---

## Summary of Key Decisions

1. **Hybrid input:** Free text default + file upload (TXT/MD/DOCX) option
2. **Pre-generation guidance:** Collect structure input BEFORE calling Architect, use as seed
3. **Optional workflow:** Ask after syllabus config, user can skip
4. **Compact review:** High-level summary with action buttons
5. **Combined modifications:** Button actions + LLM-interpreted free text
6. **Limited iterations:** Max 3 modification rounds

---

## the agent's Discretion Areas

- Exact button labels and emoji choices
- Message formatting for compact summary  
- LLM prompt engineering for modification interpretation
- Error message phrasing for unclear requests

---

## Deferred Ideas

- Visual structure editor with drag-and-drop (v2)
- Structure template saving for reuse (v2)
- Collaborative structure editing (v2)

