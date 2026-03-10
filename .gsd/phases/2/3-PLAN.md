---
phase: 2
plan: 3
wave: 2
---

# Plan 2.3: Adaptive Summarization

## Objective
Implement the adaptive summarization system that generates per-document summaries and TOCs. Small documents get single-shot summarization; large documents use map-reduce. Summaries are critical for the Architect Agent's document exploration tools (Phase 3).

## Context
- .gsd/SPEC.md — RAG Strategy: adaptive summarization (≤50 pages single-shot, >50 pages map-reduce)
- .gsd/phases/2/RESEARCH.md — Summarization strategy
- src/scorm_agents/clients/llm.py — `create_llm()` returns `ChatOpenAI`
- src/scorm_agents/config.py — LLM settings (max_tokens=8192)

## Tasks

<task type="auto">
  <name>Implement adaptive summarizer</name>
  <files>src/scorm_agents/ingestion/summarizer.py</files>
  <action>
    Create `summarizer.py` with adaptive summarization logic:
    
    ```python
    import asyncio
    from dataclasses import dataclass
    from langchain_openai import ChatOpenAI
    from langchain_core.messages import SystemMessage, HumanMessage
    
    # Rough estimate: 1 token ≈ 4 characters for multilingual (conservative)
    CHARS_PER_TOKEN = 4
    MAX_CONTEXT_TOKENS = 100_000  # leave headroom from 131K limit
    SINGLE_SHOT_THRESHOLD = MAX_CONTEXT_TOKENS  # ~400K chars
    
    @dataclass
    class DocumentSummary:
        """Summary and TOC for a single document."""
        doc_id: str
        doc_name: str
        summary: str
        toc: str  # table of contents as markdown
        method: str  # "single_shot" or "map_reduce"
    
    SUMMARY_SYSTEM_PROMPT = """You are a document analyst. Generate a comprehensive summary of the provided document.

    Output format:
    ## Summary
    [2-4 paragraph summary covering the main topics, key points, and purpose of the document]

    ## Table of Contents
    [Hierarchical TOC extracted from the document structure, using markdown list format]
    
    Write in the SAME LANGUAGE as the source document."""
    
    SECTION_SUMMARY_PROMPT = """Summarize this section of a document concisely in 1-2 paragraphs. 
    Preserve key facts, names, numbers, and requirements. 
    Write in the SAME LANGUAGE as the source text."""
    
    REDUCE_PROMPT = """You are given section summaries from a large document titled "{doc_name}".
    Synthesize these into a single comprehensive document summary.

    Output format:
    ## Summary
    [2-4 paragraph summary covering the main topics, key points, and purpose of the document]

    ## Table of Contents
    [Reconstruct hierarchical TOC from the sections, using markdown list format]
    
    Write in the SAME LANGUAGE as the source sections."""
    
    async def summarize_document(
        llm: ChatOpenAI,
        doc_id: str,
        doc_name: str,
        full_text: str,
        sections: list[str] | None = None,
    ) -> DocumentSummary:
        """Adaptively summarize a document.
        
        Uses single-shot for small docs, map-reduce for large docs.
        
        Args:
            llm: Configured ChatOpenAI instance
            doc_id: Document identifier
            doc_name: Original filename
            full_text: The complete document text (for small docs)
            sections: Optional list of section texts (for map-reduce; from Docling headings)
        """
        char_count = len(full_text)
        token_estimate = char_count // CHARS_PER_TOKEN
        
        if token_estimate <= SINGLE_SHOT_THRESHOLD:
            return await _single_shot_summary(llm, doc_id, doc_name, full_text)
        else:
            # Use sections if provided, otherwise split by rough chunks
            if not sections:
                sections = _split_by_size(full_text, MAX_CONTEXT_TOKENS * CHARS_PER_TOKEN // 2)
            return await _map_reduce_summary(llm, doc_id, doc_name, sections)
    
    async def _single_shot_summary(
        llm: ChatOpenAI, doc_id: str, doc_name: str, text: str
    ) -> DocumentSummary:
        messages = [
            SystemMessage(content=SUMMARY_SYSTEM_PROMPT),
            HumanMessage(content=text),
        ]
        response = await llm.ainvoke(messages)
        summary_text, toc_text = _parse_summary_response(response.content)
        return DocumentSummary(
            doc_id=doc_id, doc_name=doc_name,
            summary=summary_text, toc=toc_text, method="single_shot",
        )
    
    async def _map_reduce_summary(
        llm: ChatOpenAI, doc_id: str, doc_name: str, sections: list[str]
    ) -> DocumentSummary:
        # Map: summarize each section in parallel
        tasks = [
            llm.ainvoke([
                SystemMessage(content=SECTION_SUMMARY_PROMPT),
                HumanMessage(content=section),
            ])
            for section in sections
        ]
        section_summaries = await asyncio.gather(*tasks)
        
        # Reduce: merge section summaries
        combined = "\n\n---\n\n".join(
            f"### Section {i+1}\n{resp.content}"
            for i, resp in enumerate(section_summaries)
        )
        
        reduce_messages = [
            SystemMessage(content=REDUCE_PROMPT.format(doc_name=doc_name)),
            HumanMessage(content=combined),
        ]
        final = await llm.ainvoke(reduce_messages)
        summary_text, toc_text = _parse_summary_response(final.content)
        
        return DocumentSummary(
            doc_id=doc_id, doc_name=doc_name,
            summary=summary_text, toc=toc_text, method="map_reduce",
        )
    
    def _parse_summary_response(content: str) -> tuple[str, str]:
        """Parse LLM response into (summary, toc) parts."""
        # Split on "## Table of Contents" header
        parts = content.split("## Table of Contents")
        summary = parts[0].replace("## Summary", "").strip()
        toc = parts[1].strip() if len(parts) > 1 else ""
        return summary, toc
    
    def _split_by_size(text: str, max_chars: int) -> list[str]:
        """Split text into roughly equal sections by character count."""
        sections = []
        for i in range(0, len(text), max_chars):
            sections.append(text[i:i + max_chars])
        return sections
    ```
    
    Key constraints:
    - Language preservation: output must match input language (critical for Russian docs)
    - Map phase runs ALL sections in parallel via `asyncio.gather` (vLLM handles batching)
    - Token estimation is conservative (4 chars/token); safe for multilingual text
    - `_parse_summary_response` splits on markdown headers — keep format strict
    - `DocumentSummary` stores method used for debugging/logging
  </action>
  <verify>uv run python -c "from scorm_agents.ingestion.summarizer import DocumentSummary, summarize_document, SINGLE_SHOT_THRESHOLD; print(f'Threshold: {SINGLE_SHOT_THRESHOLD} tokens'); print('Summarizer OK')"</verify>
  <done>summarizer.py has adaptive summarization with single-shot and map-reduce paths, DocumentSummary dataclass with doc_id/summary/toc/method</done>
</task>

## Success Criteria
- [ ] `DocumentSummary` dataclass captures doc_id, summary, TOC, and method
- [ ] `summarize_document()` auto-selects single-shot vs map-reduce based on size
- [ ] Map-reduce runs section summaries in parallel via `asyncio.gather`  
- [ ] Prompts instruct LLM to preserve source document language
- [ ] Response parsing extracts summary and TOC from structured output
