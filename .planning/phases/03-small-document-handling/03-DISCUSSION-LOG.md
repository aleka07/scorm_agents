# Phase 3: Small Document Handling - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-03-31
**Phase:** 03-small-document-handling
**Areas discussed:** Document size detection, Chunking strategy parameters, Configuration approach, Logging observability

---

## Document Size Detection

| Option | Description | Selected |
|--------|-------------|----------|
| Только страницы | Page count only (PDF only) | |
| Только слова | Word count only (all formats) | |
| Гибридный подход | Pages when available, otherwise word count | ✓ |

**User's choice:** Гибридный подход (рекомендуется)
**Notes:** User preferred hybrid approach for reliability across all document formats

---

## Detection Thresholds

| Option | Description | Selected |
|--------|-------------|----------|
| Стандартные пороги | 10 pages / 5000 words | |
| Низкие пороги | 5 pages / 2500 words | |
| Высокие пороги | 20 pages / 10000 words | ✓ |
| Настраиваемые пороги | Custom values via config | |

**User's choice:** Высокие пороги (20 страниц / 10000 слов)
**Notes:** User selected high thresholds for aggressive preservation mode

---

## Chunking Strategy Parameters

| Option | Description | Selected |
|--------|-------------|----------|
| Простой вариант | Increase chunk size only | |
| Максимальное сохранение | Increase chunk + disable heading filter | ✓ |
| Агрессивный | Aggressive chunk merging | |

**User's choice:** Максимальное сохранение (рекомендуется)
**Notes:** After clarification, user chose maximum preservation: 1000 tokens, merge_peers=False, no heading filter

---

## Configuration Approach

| Option | Description | Selected |
|--------|-------------|----------|
| Минимальная конфигурация | Enable/disable toggle only | |
| Полная конфигурация | All thresholds and parameters configurable | ✓ |
| Без конфигурации | Fixed values in code | |

**User's choice:** Полная конфигурация (рекомендуется)
**Notes:** User wants full control via environment variables: page threshold, word threshold, chunk tokens, master toggle

---

## Logging Observability

| Option | Description | Selected |
|--------|-------------|----------|
| Простое логирование | Console logs only | |
| Структурированный результат | Metadata in IngestionResult | ✓ |
| Логи + результат | Both logs and structured data | |

**User's choice:** Структурированный результат (рекомендуется)
**Notes:** User prefers structured metadata in IngestionResult for testing and verification

---

## the agent's Discretion

No areas deferred to the agent — all decisions were explicitly made by user.

## Deferred Ideas

- Phase 4 (Guidance): Manual override via bot `/mode preservation`
- Phase 5 (Integration): End-to-end test with compliance document
- v2: Content importance scoring for critical sections

---

*Discussion completed: 2026-03-31*
