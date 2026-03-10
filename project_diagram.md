# SCORM Course Agent System — Progress & Architecture

## Progress

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
 GSD ► PROGRESS
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Project: SCORM Course Agent System
Milestone: v1.0 — MVP CLI

───────────────────────────────────────────────────────

PHASES

🔄 Phase 1: Project Foundation & Infrastructure  ← CURRENT
⬜ Phase 2: Document Ingestion & RAG Pipeline
⬜ Phase 3: Architect Agent (Interactive Course Design)
⬜ Phase 4: Writer & Assessment Agents
⬜ Phase 5: SCORM Packaging & HTML Templates
⬜ Phase 6: Integration, CLI & End-to-End Testing

Progress: 0/6 (0%)  |  Phase 1 planned, awaiting /execute 1

───────────────────────────────────────────────────────

CURRENT TASK

Phase 1 planning complete (3 plans, 2 waves):
  • 1.1: Project Scaffold & Config (wave 1)
  • 1.2: LLM, Embedding & Reranker Clients (wave 1)
  • 1.3: CLI Skeleton & Health Checks (wave 2)

───────────────────────────────────────────────────────

BLOCKERS: None

▶ NEXT UP: /execute 1

───────────────────────────────────────────────────────
```

---

## Full Pipeline Architecture

```mermaid
flowchart TB
    subgraph INPUT["📁 Input"]
        DOCS["Company Documents<br/>(PDF, DOCX, PPTX)"]
    end

    subgraph PHASE1["Phase 1 — Foundation 🔄"]
        CFG["⚙️ Config System<br/>(endpoints, paths)"]
        LLM_C["🤖 LLM Client<br/>Qwen3.5-122B"]
        EMB_C["📐 Embedding Client<br/>Qwen3-Embedding-8B"]
        RR_C["🎯 Reranker Client<br/>Qwen3-Reranker-8B"]
        CLI["💻 CLI Skeleton<br/>(click/typer)"]
    end

    subgraph PHASE2["Phase 2 — Ingestion & RAG ⬜"]
        DOCLING["📄 Docling<br/>DocumentConverter"]
        CHUNK["✂️ HierarchicalChunker<br/>(metadata preserved)"]
        EMBED["📐 Batch Embedding"]
        CHROMA["🗄️ ChromaDB<br/>(persistent vector store)"]
        SUMM["📝 Adaptive Summarization<br/>(single-shot / map-reduce)"]
    end

    subgraph PHASE3["Phase 3 — Architect Agent ⬜"]
        ARCH["🏗️ Architect Agent<br/>(LangGraph ReAct)"]
        TOOLS["🔧 Tools:<br/>list_documents()<br/>get_summary()<br/>get_toc()<br/>search_documents()"]
        STRUCT["📋 Course Structure<br/>(modules → lessons → LOs)"]
        USER_REVIEW["👤 Interactive<br/>User Approval"]
    end

    subgraph PHASE4["Phase 4 — Content Generation ⬜"]
        WRITER["✍️ Writer Agent<br/>(parallel via Send API)"]
        MQ_RAG["🔍 Multi-Query RAG<br/>(3-5 variations)"]
        RERANK["🎯 Reranker<br/>(top-50 → top-10)"]
        ASSESS["📊 Assessment Agent<br/>(MCQ, T/F, Matching)"]
    end

    subgraph PHASE5["Phase 5 — SCORM Packaging ⬜"]
        JINJA["🎨 Jinja2 Templates<br/>(premium HTML/CSS)"]
        SCORM_JS["📜 scorm_api.js<br/>(SCORM 1.2 wrapper)"]
        MANIFEST["📋 imsmanifest.xml"]
        ZIP["📦 ZIP Packager"]
    end

    subgraph OUTPUT["🎓 Output"]
        SCORM_ZIP["course_scorm.zip<br/>Ready for Chamilo LMS"]
    end

    %% Flow
    DOCS --> DOCLING
    CLI --> DOCLING

    DOCLING --> CHUNK
    CHUNK --> EMBED
    EMBED --> CHROMA
    CHUNK --> SUMM

    CHROMA --> TOOLS
    SUMM --> TOOLS
    TOOLS --> ARCH
    ARCH --> STRUCT
    STRUCT --> USER_REVIEW
    USER_REVIEW -->|Approved| WRITER

    STRUCT --> WRITER
    CHROMA --> MQ_RAG
    MQ_RAG --> RERANK
    RERANK --> WRITER
    WRITER --> ASSESS
    CHROMA --> ASSESS

    WRITER --> JINJA
    ASSESS --> JINJA
    JINJA --> SCORM_JS
    JINJA --> MANIFEST
    SCORM_JS --> ZIP
    MANIFEST --> ZIP
    JINJA --> ZIP

    ZIP --> SCORM_ZIP

    %% Client connections
    CFG -.->|configures| LLM_C
    CFG -.->|configures| EMB_C
    CFG -.->|configures| RR_C
    LLM_C -.->|powers| ARCH
    LLM_C -.->|powers| WRITER
    LLM_C -.->|powers| ASSESS
    LLM_C -.->|powers| SUMM
    EMB_C -.->|powers| EMBED
    EMB_C -.->|powers| MQ_RAG
    RR_C -.->|powers| RERANK

    %% Styling
    classDef current fill:#fbbf24,stroke:#b45309,color:#000,stroke-width:2px
    classDef notstarted fill:#374151,stroke:#6b7280,color:#d1d5db
    classDef input fill:#3b82f6,stroke:#1d4ed8,color:#fff
    classDef output fill:#10b981,stroke:#059669,color:#fff

    class CFG,LLM_C,EMB_C,RR_C,CLI current
    class DOCLING,CHUNK,EMBED,CHROMA,SUMM,ARCH,TOOLS,STRUCT,USER_REVIEW,WRITER,MQ_RAG,RERANK,ASSESS,JINJA,SCORM_JS,MANIFEST,ZIP notstarted
    class DOCS input
    class SCORM_ZIP output
```

---

## Parallelism Map

```mermaid
flowchart LR
    subgraph SEQ["Sequential"]
        direction TB
        S1["Architect Agent<br/>🧑‍💻 Interactive"]
        S2["ZIP Assembly<br/>📦 Fast"]
    end

    subgraph PAR["Parallel (asyncio)"]
        direction TB
        P1["Document Processing<br/>📄 Docling (I/O)"]
        P2["Batch Embedding<br/>📐 vLLM native"]
        P3["Map-Reduce Summaries<br/>📝 Concurrent"]
        P4["Writer Agent<br/>✍️ LangGraph Send"]
        P5["Assessment Agent<br/>📊 Per-lesson"]
        P6["HTML Rendering<br/>🎨 Jinja2"]
    end

    P1 --> S1
    S1 --> P4
    P4 --> P5
    P5 --> P6
    P6 --> S2
```

---

## Tech Stack

```mermaid
graph LR
    subgraph INFRA["🖥️ Infrastructure"]
        VLLM1["vLLM — Qwen3.5-122B<br/>192.168.8.7:8000"]
        VLLM2["vLLM — Qwen3-Embedding-8B"]
        VLLM3["vLLM — Qwen3-Reranker-8B"]
    end

    subgraph APP["🐍 Python App"]
        LC["LangChain + LangGraph"]
        DOC["Docling"]
        CDB["ChromaDB"]
        J2["Jinja2"]
        TY["click / typer"]
    end

    subgraph OUT["📦 Output"]
        SCORM["SCORM 1.2 ZIP"]
        CHAM["Chamilo LMS"]
    end

    APP --> INFRA
    APP --> OUT
    SCORM --> CHAM
```
