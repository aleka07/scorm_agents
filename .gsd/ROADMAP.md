# ROADMAP.md

> **Current Milestone**: v3.0 — Smart Pipeline & Interactive Syllabus
> **Goal**: Transform the SCORM pipeline from a basic summarize-and-generate tool into an intelligent, production-ready system: (1) package the bot as a background service, (2) let users interactively configure and edit the course syllabus before generation, (3) replace naive summarization with Docling-native TOC extraction + educational Map-Reduce, (4) isolate RAG context so tests match lessons and searches target the right document, (5) handle 400+ page PDFs without splitting mid-sentence.
> **Previous Milestone**: v2.0 — Telegram Bot Client ✅ Complete (2026-03-12)

## Must-Haves
- [ ] systemd service unit for running the bot as a background daemon (auto-restart, journal logging)
- [ ] Interactive syllabus configuration — user answers questions about course preferences (# modules, # lessons, learning goals) or lets AI decide
- [ ] Syllabus review & natural-language editing — user sees the generated syllabus and can request changes in free text before generation starts
- [ ] Docling-native TOC extraction — hierarchical headings from DoclingDocument, no LLM hallucination
- [ ] Educational Map-Reduce summarization — split by chapters (H1), extract concepts/skills/terms per chapter, then reduce to global educational profile
- [ ] Structured JSON summary output — `summary.json` with `native_toc`, `educational_summary` (target_audience, core_topics, extractable_skills)
- [ ] Assessment grounded in lesson text only — remove raw source_chunks from assessment prompt
- [ ] Per-lesson doc_id routing — Architect specifies source_doc_ids per lesson, Writer filters ChromaDB accordingly
- [ ] Reranker top_n reduced from 20 to 15 (default, configurable via env) — focused LLM context
- [ ] Heading context in reranked chunks — `[Контекст: {headings}]\n{text}` format

## Nice-to-Haves
- [ ] Structured Outputs (Pydantic schemas) for assessment and architect JSON — deferred (ADR-031), needs vLLM/Qwen testing first
- [ ] Markdown export from Docling for summarization instead of joining chunks
- [ ] Kazakh language interface improvements

## Phases

*No active phases. Run `/new-milestone` to define v4.0.*

