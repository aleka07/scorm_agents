#!/usr/bin/env python3
"""RAG test with ChromaDB: ingest Docling chunks → search → LLM answer."""

import json
import requests
import time
import sys
import os
import chromadb

# --- Config ---
EMBEDDING_URL = "http://192.168.0.129:8001/v1/embeddings"
EMBEDDING_MODEL = "/root/.cache/huggingface/hub/Qwen3-Embedding-8B"
LLM_URL = "http://192.168.0.129:8000/v1/chat/completions"
LLM_MODEL = "/root/.cache/huggingface/hub/Qwen3.5-122B-A10B-NVFP4"

CHUNKS_FILE = "/home/gx10-5/projects/scorm_agents/Docling_test/output_chunks/digital_twin_book_chunks.json"
CHROMA_DIR = "/home/gx10-5/projects/scorm_agents/Docling_test/chroma_db"
COLLECTION_NAME = "digital_twin_book"
TOP_K = 10
QUERY = "Что такое цифровой двойник? Определение, эволюция термина, отличие от цифровой тени и цифрового мастера."


# --- Embedding via OpenAI-compatible API ---
def embed_batch(texts, batch_size=64):
    """Embed texts in batches via OpenAI-compatible API."""
    all_embeddings = []
    for i in range(0, len(texts), batch_size):
        batch = texts[i:i+batch_size]
        resp = requests.post(EMBEDDING_URL, json={
            "model": EMBEDDING_MODEL,
            "input": batch,
        }, timeout=120)
        resp.raise_for_status()
        data = resp.json()["data"]
        data.sort(key=lambda x: x["index"])
        all_embeddings.extend([d["embedding"] for d in data])
        print(f"  Embedded {min(i+batch_size, len(texts))}/{len(texts)}", end="\r")
    print()
    return all_embeddings


def prepend_heading(chunk):
    """Prepend heading context to chunk text for better embedding."""
    text = chunk.get("text", "")
    headings = chunk.get("headings") or []
    if headings and not text.startswith(headings[0]):
        return f"[Контекст: {headings[0]}]\n{text}"
    return text


def llm_generate(query, context_chunks):
    """Generate answer grounded in retrieved chunks. Thinking disabled."""
    context = "\n\n---\n\n".join(
        f"[Источник {i+1}, стр. {c['page']}] {c['heading']}\n{c['text']}"
        for i, c in enumerate(context_chunks)
    )

    messages = [
        {"role": "system", "content": "Ты — эксперт по цифровым двойникам. Отвечай ТОЛЬКО на основе предоставленных источников. Цитируй номера источников [Источник N]. /no_think"},
        {"role": "user", "content": f"Источники:\n{context}\n\n---\nВопрос: {query}"}
    ]

    resp = requests.post(LLM_URL, json={
        "model": LLM_MODEL,
        "messages": messages,
        "max_tokens": 2048,
        "temperature": 0.3,
        "chat_template_kwargs": {"enable_thinking": False},
    }, timeout=300)
    resp.raise_for_status()
    return resp.json()["choices"][0]["message"]["content"]


# --- Main ---
if __name__ == "__main__":
    print("=" * 60)
    print(f"QUERY: {QUERY}")
    print("=" * 60)

    # 1. Init ChromaDB
    client = chromadb.PersistentClient(path=CHROMA_DIR)

    # Check if collection already exists with data
    try:
        collection = client.get_collection(COLLECTION_NAME)
        count = collection.count()
        print(f"\n✅ Collection '{COLLECTION_NAME}' exists with {count} documents")
        need_ingest = (count == 0)
    except Exception:
        collection = client.create_collection(
            name=COLLECTION_NAME,
            metadata={"hnsw:space": "cosine"},
        )
        need_ingest = True
        print(f"\n📦 Created new collection '{COLLECTION_NAME}'")

    # 2. Ingest if needed
    if need_ingest:
        with open(CHUNKS_FILE) as f:
            chunks = json.load(f)
        print(f"Loaded {len(chunks)} chunks from file")

        # Prepare texts with heading context
        texts = [prepend_heading(c) for c in chunks]

        # Embed all
        print(f"Embedding {len(texts)} chunks...")
        t0 = time.time()
        embeddings = embed_batch(texts)
        print(f"Embedding took {time.time()-t0:.1f}s")

        # Prepare metadata & IDs
        ids = [f"chunk_{i}" for i in range(len(chunks))]
        metadatas = []
        for c in chunks:
            headings = c.get("headings") or []
            pages = c.get("page_numbers") or []
            metadatas.append({
                "heading": headings[0] if headings else "",
                "page": pages[0] if pages else 0,
                "filename": c.get("filename", ""),
                "chunk_index": c.get("chunk_index", 0),
            })

        # Add in batches (Chroma max ~5000 per add)
        BATCH = 500
        for i in range(0, len(chunks), BATCH):
            end = min(i + BATCH, len(chunks))
            collection.add(
                ids=ids[i:end],
                documents=texts[i:end],
                embeddings=embeddings[i:end],
                metadatas=metadatas[i:end],
            )
            print(f"  Ingested {end}/{len(chunks)}")

        print(f"✅ Ingested {len(chunks)} chunks into ChromaDB")
    else:
        print("⏩ Using existing embeddings from ChromaDB")

    # 3. Query
    print(f"\nQuerying '{QUERY[:60]}...'")
    t0 = time.time()
    query_emb = embed_batch([QUERY])[0]

    results = collection.query(
        query_embeddings=[query_emb],
        n_results=TOP_K,
        include=["documents", "metadatas", "distances"],
    )
    search_time = time.time() - t0

    print(f"Search took {search_time:.2f}s\n")
    print(f"{'='*60}")
    print(f"TOP {TOP_K} RESULTS")
    print(f"{'='*60}")

    context_chunks = []
    for rank in range(len(results["ids"][0])):
        doc = results["documents"][0][rank]
        meta = results["metadatas"][0][rank]
        dist = results["distances"][0][rank]
        score = 1 - dist  # cosine distance → similarity

        print(f"\n#{rank+1} [sim={score:.4f}] page={meta.get('page')} heading='{meta.get('heading', '')}'")
        print(f"  {doc[:200]}...")

        context_chunks.append({
            "text": doc,
            "heading": meta.get("heading", ""),
            "page": meta.get("page", "?"),
        })

    # 4. Generate answer
    print(f"\n{'='*60}")
    print("GENERATING ANSWER...")
    print(f"{'='*60}")
    t0 = time.time()
    answer = llm_generate(QUERY, context_chunks)
    gen_time = time.time() - t0
    print(f"Generation took {gen_time:.1f}s\n")
    print(answer)

    # Save results
    output = {
        "query": QUERY,
        "top_k": TOP_K,
        "search_time_s": round(search_time, 2),
        "generation_time_s": round(gen_time, 1),
        "results": [
            {
                "rank": i+1,
                "similarity": round(1 - results["distances"][0][i], 4),
                "heading": results["metadatas"][0][i].get("heading", ""),
                "page": results["metadatas"][0][i].get("page"),
                "text": results["documents"][0][i][:300],
            }
            for i in range(len(results["ids"][0]))
        ],
        "answer": answer,
    }
    out_path = "/home/gx10-5/projects/scorm_agents/Docling_test/output/rag_test_result.json"
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, ensure_ascii=False)
    print(f"\n📄 Results saved to {out_path}")
