import asyncio
import json
from pathlib import Path
from scorm_agents.ingestion.docling_client import DoclingServeClient
from scorm_agents.ingestion.chunker import chunk_document

DOCLING_SERVE_URL = "http://10.66.66.8:5001"
# Note: User provided http://10.66.66.8:5001/docs, which means base is http://10.66.66.8:5001

async def main():
    input_file = Path("input/digital_twin_book.pdf")
    output_dir = Path("output/test_chunking")
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"🚀 Starting extraction for {input_file} using {DOCLING_SERVE_URL}...")
    
    async with DoclingServeClient(DOCLING_SERVE_URL) as client:
        # Convert and chunk via Docling Serve (GPU accelerated)
        result = await client.convert_and_chunk(
            input_file,
            max_tokens=1024,
            merge_peers=True,
        )
        
        print(f"✅ Extracted {len(result.chunks)} chunks.")
        
        # Save chunks to disk
        for i, chunk in enumerate(result.chunks):
            chunk_data = {
                "text": chunk.text,
                "doc_id": chunk.doc_id,
                "doc_name": chunk.doc_name,
                "chunk_index": chunk.chunk_index,
                "headings": chunk.headings,
            }
            output_file = output_dir / f"chunk_{i:04d}.json"
            output_file.write_text(json.dumps(chunk_data, ensure_ascii=False, indent=2), encoding="utf-8")
        
        print(f"📁 All chunks saved to {output_dir}")

if __name__ == "__main__":
    asyncio.run(main())
