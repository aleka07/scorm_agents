# Plan 16.1 Summary: Config + Client + Pipeline Integration

## Completed
- Added `docling_serve_url: str = ""` to `Settings` class in `config.py`
- Added `SCORM_DOCLING_SERVE_URL=http://192.168.0.196:5001` to `deploy/scorm-agents.env.example`
- Created `docling_client.py` with `DoclingServeClient`:
  - `health_check()` — GET /health
  - `convert_and_chunk()` — async flow: POST /async → poll /status → GET /result
  - Maps API response to `DocumentChunk` dataclass
- Updated `pipeline.py` `ingest_documents()`:
  - When `docling_serve_url` set and healthy → GPU-accelerated async path
  - When empty or unhealthy → local CPU path via `asyncio.to_thread()`
  - Both paths produce identical `list[DocumentChunk]`
- Exported `DoclingServeClient` from `ingestion/__init__.py`

## Key Decision
- Removed `convert_from_formats` and `chunking_tokenizer` from form data — server defaults work correctly and including them caused 422 errors
- Added `application/octet-stream` MIME type to fix multipart upload
