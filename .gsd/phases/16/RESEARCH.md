# Phase 16 Research: Docling Serve API Testing

> **Date**: 2026-03-16
> **Test file**: `input/lets-go.pdf` (6.8MB, Go programming book)
> **Server**: Docling Serve v1.14.3 at `http://192.168.0.196:5001`

## API Endpoints Tested

### Health Check
```
GET /health → {"status": "ok"}
```

### Sync Endpoint — ❌ Failed (timeout)
```
POST /v1/chunk/hybrid/file
```
- Returned HTTP 504 after 121.8s
- Error: `{"detail":"Conversion is taking too long. The maximum wait time is configure as DOCLING_SERVE_MAX_SYNC_WAIT=120."}`
- **Conclusion**: Sync endpoint unusable for large PDFs. Server-side limit, not curl timeout.

### Async Endpoint — ✅ Success
```
POST /v1/chunk/hybrid/file/async → task_id
GET /v1/status/poll/{task_id}?wait=60 → poll until success
GET /v1/result/{task_id} → full result JSON
```

#### Request Parameters Used
```
files=@input/lets-go.pdf
include_converted_doc=false
convert_from_formats=pdf
chunking_tokenizer=Qwen/Qwen3-Embedding-8B
chunking_max_tokens=2048
chunking_merge_peers=true
```

#### Response Summary
| Metric | Value |
|--------|-------|
| Total chunks | 306 |
| Processing time | 99.8s |
| Response JSON size | 585KB |
| Heading coverage | 305/306 (100%) |
| Unique headings | 297 |

#### Token Distribution
| Metric | Value |
|--------|-------|
| Min tokens | 12 |
| Max tokens | 1790 |
| Avg tokens | 346 |
| Median tokens | 227 |
| Chunks > 1500 tokens | 1 |
| Chunks < 100 tokens | 41 |

All chunks within `max_tokens=2048` ✅

## Response Format

Each chunk in the `chunks[]` array has these fields:
```json
{
  "filename": "lets-go.pdf",
  "chunk_index": 0,
  "text": "contextualized text with headings prepended",
  "raw_text": null,
  "num_tokens": 223,
  "headings": ["Introduction"],
  "captions": null,
  "doc_items": ["..."],
  "page_numbers": [1, 2],
  "metadata": null
}
```

### Mapping to our `DocumentChunk`
| Docling Serve field | Our `DocumentChunk` field | Notes |
|---------------------|--------------------------|-------|
| `text` | `text` | Already contextualized (headings prepended) |
| `filename` stem | `doc_id` | Extract with `Path(filename).stem` |
| `filename` | `doc_name` | Direct mapping |
| `chunk_index` | `chunk_index` | Direct mapping |
| `headings` | `headings` | Direct mapping (list of strings) |

### Sample Chunks

**Chunk 0** (no heading — book intro):
```
Let's Go teaches you step-by-step how to create fast, secure and maintainable
web applications using the fantastic programming language Go...
```

**Chunk 1** (Table of Contents):
```
headings: ["Contents"]
Contents
1. Introduction
2. 1.1. Prerequisites
2. Foundations ...
```

**Chunk 150** (mid-book):
```
headings: ["Common dynamic data"]
Common dynamic data
In some web applications there may be common dynamic data that you want to
include on more than one - or even every - webpage...
```

**Chunk 300** (near end):
```
headings: ["Profiling test coverage"]
Profiling test coverage
A great feature of the go test tool is the metrics and visualizations that
it provides for test coverage...
```

## Key Findings

### 1. Must Use Async Endpoint
The sync endpoint (`/v1/chunk/hybrid/file`) has a server-side `DOCLING_SERVE_MAX_SYNC_WAIT=120` limit. Any PDF that takes >120s to process will 504. The async flow (`/async` → poll → `/result`) has no such limit.

**Impact on ADR-015**: Must update to specify async endpoint, not sync.

### 2. Processing Time: ~98-100s (stable)
The 99.8s was not a first-run penalty — second run was 97.9s (1.0x, no speedup). This is the real GPU conversion speed for a 6.8MB PDF with OCR + table extraction.

| Run | Processing Time | Chunks | Notes |
|-----|----------------|--------|-------|
| 1st | 99.8s | 306 | First-time tokenizer load |
| 2nd | 97.9s | 306 | Cached tokenizer, same speed |

Compare: local Docling on CPU was ~50s per document (but without OCR). The GPU server adds OCR quality at the cost of ~2x time. For production with 400+ page PDFs, this trade-off is worth it.

### 3. OCR Enabled by Default
Server runs with `convert_do_ocr=true` (easyocr). This adds processing time but improves quality for scanned PDFs. We decided to keep it on (ADR-018).

### 4. Response is Fully Compatible
The `ChunkedDocumentResultItem` JSON maps directly to our `DocumentChunk` dataclass. No data loss. The `text` field is already contextualized (headings prepended), matching what our local `chunker.contextualize()` does.

### 5. `include_converted_doc=false` Saves Bandwidth
We don't need the full `DoclingDocument` in the response — we only need chunks. Setting this to `false` keeps the response at 585KB instead of potentially several MB.

## Implementation Notes for `/plan 16`

1. **Use async endpoint** with polling loop:
   - `POST /v1/chunk/hybrid/file/async` → get `task_id`
   - `GET /v1/status/poll/{task_id}?wait=30` → repeat until `task_status == "success"`
   - `GET /v1/result/{task_id}` → get chunks JSON
2. **httpx.AsyncClient** for native async HTTP
3. **Timeout**: Set generous httpx timeout (600s+) — the server-side processing is the bottleneck, not the network
4. **Error handling**: Check `task_status == "failure"` and `error_message`
5. **Pipeline integration**: Replace `_convert_and_chunk_sync()` + `asyncio.to_thread()` with async HTTP client
