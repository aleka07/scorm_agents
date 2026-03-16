# Debug Session: RAG Pipeline Quality Failures

## Symptom

Two related failures observed in production traces:

1. **`get_chapter_text` returns "No chapters available"** — Architect Agent can't read chapter content
2. **Writer Agent receives garbage context** — 19/20 sources are irrelevant noise (metadata, bios, forewords)

**When:** Course generation for `digital_twin_book.pdf`
**Expected:** Relevant, focused source material for each lesson  
**Actual:** Lesson about "Практические кейсы в России" gets book metadata, author bios, and only 1 relevant source

---

## Evidence

### Trace 1 — `1_clean.json` (Architect Agent)

| Step | Tool | Result |
|------|------|--------|
| 1 | `list_documents` | ✅ Found `digital_twin_book` |
| 3 | `get_document_summary` | ✅ Educational profile (old `summary` fallback) |
| 3 | `get_document_toc` | ✅ TOC (old `toc` fallback) |
| 5 | `get_chapter_text` × 6 | ❌ All: "No chapters available" |

**Root cause:** `digital_twin_book.json` has old `map_reduce` format — missing `chapters` key entirely.

### Trace 2 — `2_clean.json` (Writer Agent — Lesson Generation)

Lesson: *"Практические кейсы в России"*  
Learning objectives:
- "Привести примеры успешных проектов внедрения ЦД в России"
- "Описать цели и результаты проекта «Умный рудник»"

**Source analysis (20 chunks returned by reranker):**

| Category | Sources | % |
|----------|---------|---|
| 🟢 Relevant Russian case | #12 (проект Кортеж) | 5% |
| 🟡 Tangentially related | #1,3,6,8,9,14,18,19,20 | 45% |
| 🔴 Pure noise (metadata, bios, forewords) | #4,5,7,10,11,13,15,16,17 | 45% |
| ⛔ "Умный рудник" content | ZERO | 0% |

**Critical paradox:** LLM told "write based ONLY on sources" + learning objective requires "Умный рудник" + zero sources about it = guaranteed hallucination or incomplete lesson.

---

## Root Causes (3 layers)

### Layer 1: Old-Format Summary (CONFIRMED)
`digital_twin_book.json` ingested with pre-Phase 12 `map_reduce` method → no `chapters` key → `get_chapter_text` fails → Architect can't deep-read chapters → course structure decisions based on TOC alone → learning objectives may reference topics not present in retrievable chunks.

### Layer 2: No Chunk Filtering at Ingestion (CONFIRMED)
ChromaDB stores ALL chunks including:
- Publishing metadata (УДК, ББК, тираж, типография)
- Author biographies  
- Forewords ("Приветственное слово", "Обращение к читателю")
- Table/figure captions without context

These chunks get high cosine similarity scores for broad queries and pollute the reranker input.

### Layer 3: Reranker Saturation (CONFIRMED)
`reranker_top_n=20` returns too many chunks. When only 1-2 genuinely relevant chunks exist in ChromaDB for a narrow topic, the remaining 18-19 slots fill with noise that passed the cosine similarity threshold.

---

## Resolution Map

| Issue | Fix | Phase 13 ADR | Status |
|-------|-----|--------------|--------|
| `get_chapter_text` fails on old docs | Re-ingest with new pipeline | — | **Needs re-ingestion** |
| Garbage chunks in ChromaDB | Filter noise at ingestion (metadata, bios, forewords) | — | **Not in any plan** |
| `reranker_top_n` too high | 20 → 15 | ADR-032 / Plan 13.1 | Planned, not executed |
| No `doc_id` routing per lesson | Add `source_doc_ids` to Lesson schema | ADR-030 / Plan 13.2 | Planned, not executed |
| No heading context in reranked chunks | Format chunks with heading breadcrumbs | ADR-033 / Plan 13.3 | Planned, not executed |
| Assessment uses source_chunks | Remove, use lesson text only | Plan 13.1 | Planned, not executed |

> [!IMPORTANT]
> The missing issue NOT covered by Phase 13 plans:
> 1. **Noise filtering at ingestion** — need to filter out book metadata, author bios, forewords before embedding.
>
> **NOTE on "Objectives grounding":** We previously suspected the Architect Agent might have hallucinated the "Умный рудник" learning objective because it couldn't read the chapter text. **This is FALSE.** Manual verification confirmed the exact text about "Умный рудник" (АО «Хиагда» – предприятие Уранового холдинга «АРМЗ») exists in the book. The Architect was 100% correct based on the TOC. The failure is entirely on the Retriever/Reranker failing to find the relevant text and drowning it in noise.
