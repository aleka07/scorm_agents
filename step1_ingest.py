"""
Шаг 1: PDF → Docling (конвертация + чанкинг) → Qwen3 Embedding → ChromaDB

Что делает:
  1. Отправляет PDF в Docling Hybrid Chunker (конвертация + умная нарезка)
  2. Сохраняет чанки в папку chunks/ как JSON (для инспекции)
  3. Встраивает каждый чанк через Qwen3 Embeddings (БЕЗ prefix!)
  4. Сохраняет в ChromaDB (отдельная коллекция на каждую книгу)

Запуск:
  python step1_ingest.py                              # дефолтный PDF
  python step1_ingest.py /path/to/my_document.pdf     # другой файл
"""

import sys
import os
import json
import time
import re
import requests
from openai import OpenAI
import chromadb

# ═══════════════════════════════════════════════════════════
# НАСТРОЙКИ
# ═══════════════════════════════════════════════════════════
DOCLING_URL = "http://10.66.66.8:5001"
EMBEDDING_URL = "http://10.66.66.7:8001/v1"
EMBEDDING_MODEL = "Qwen3-Embedding-8B"

# Пути (относительно корня проекта, не second_iteration/)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_PDF = os.path.join(PROJECT_ROOT, "digital_twin_book.pdf")
CHUNKS_DIR = os.path.join(PROJECT_ROOT, "chunks")
CHROMA_DIR = os.path.join(PROJECT_ROOT, "chroma_db")

BATCH_SIZE = 20  # Сколько чанков отправлять в embedding API за раз


def sanitize_collection_name(filename: str) -> str:
    """
    Превращает имя файла в валидное имя коллекции ChromaDB.
    ChromaDB требует: 3-63 символа, [a-zA-Z0-9_-], начинается с буквы.
    """
    name = os.path.splitext(os.path.basename(filename))[0]
    name = re.sub(r'[^a-zA-Z0-9_-]', '_', name)
    name = re.sub(r'_+', '_', name).strip('_')
    if not name or not name[0].isalpha():
        name = "doc_" + name
    return name[:63]


def chunk_with_docling(pdf_path: str) -> list[dict]:
    """
    Отправляет PDF в Docling Hybrid Chunker.
    
    Docling делает ВСЁ за один вызов:
      1. Конвертирует PDF → внутреннее представление
      2. Разбивает на чанки по структуре документа (заголовки, параграфы, таблицы)
      
    Результат: список чанков с текстом, заголовками и метаданными.
    """
    print(f"📤 Отправляем {os.path.basename(pdf_path)} в Docling Hybrid Chunker...")
    
    # ── Шаг 1: Отправляем файл (async, т.к. большие PDF долго обрабатываются) ──
    with open(pdf_path, "rb") as f:
        response = requests.post(
            f"{DOCLING_URL}/v1/chunk/hybrid/file/async",
            files={"files": (os.path.basename(pdf_path), f, "application/pdf")},
            data={
                "convert_pipeline": "standard",                       # Стандартный парсинг
                "convert_image_export_mode": "placeholder",
                "convert_do_ocr": "true",
                "convert_table_mode": "accurate",
                "convert_do_picture_description": "true",            # VLM описывает картинки текстом!
                "chunking_tokenizer": "Qwen/Qwen3-Embedding-0.6B",  # Токенайзер под Qwen3
                "chunking_max_tokens": "512",                        # 512 токенов на чанк
                "chunking_merge_peers": "true",                      # Сливать мелкие чанки
            },
            timeout=600,
        )
    
    response.raise_for_status()
    task_id = response.json()["task_id"]
    print(f"   Задача: {task_id}")
    
    # ── Шаг 2: Ждём завершения ──
    print("⏳ Ждём конвертации + чанкинга...")
    while True:
        status_resp = requests.get(
            f"{DOCLING_URL}/v1/status/poll/{task_id}",
            params={"wait": 10},
            timeout=30,
        )
        status_resp.raise_for_status()
        task_status = status_resp.json().get("task_status", "unknown")
        print(f"   Статус: {task_status}")
        
        if task_status in ("success", "failure", "partial_success"):
            break
        time.sleep(2)
    
    if task_status == "failure":
        raise RuntimeError(f"❌ Docling провалился: {status_resp.json()}")
    
    # ── Шаг 3: Забираем результат ──
    result_resp = requests.get(
        f"{DOCLING_URL}/v1/result/{task_id}",
        timeout=120,
    )
    result_resp.raise_for_status()
    result = result_resp.json()
    
    chunks = result.get("chunks", [])
    if not chunks:
        raise RuntimeError("❌ Docling не вернул чанки!")
    
    return chunks


def save_chunks(chunks: list[dict], pdf_path: str) -> str:
    """Сохраняет чанки в JSON для инспекции."""
    os.makedirs(CHUNKS_DIR, exist_ok=True)
    
    basename = os.path.splitext(os.path.basename(pdf_path))[0]
    chunks_file = os.path.join(CHUNKS_DIR, f"{basename}_chunks.json")
    
    with open(chunks_file, "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    
    return chunks_file


def embed_documents(client: OpenAI, texts: list[str]) -> list[list[float]]:
    """
    Эмбеддинг ДОКУМЕНТОВ — БЕЗ instruct-prefix!
    (Запросы встраиваются С prefix — это в step2/step3)
    """
    response = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=texts,
    )
    return [item.embedding for item in response.data]


def main():
    pdf_path = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_PDF
    
    if not os.path.exists(pdf_path):
        print(f"❌ Файл не найден: {pdf_path}")
        sys.exit(1)
    
    collection_name = sanitize_collection_name(pdf_path)
    
    print("=" * 60)
    print("  Шаг 1: Ingestion — PDF → Чанки → Эмбеддинг → ChromaDB")
    print("=" * 60)
    print(f"  PDF:         {os.path.basename(pdf_path)}")
    print(f"  Коллекция:   {collection_name}")
    print(f"  Docling:     {DOCLING_URL}")
    print(f"  Embeddings:  {EMBEDDING_URL}")
    print(f"  ChromaDB:    {CHROMA_DIR}")
    print("=" * 60)
    
    # ── 1. Docling: конвертация + чанкинг ──
    chunks = chunk_with_docling(pdf_path)
    print(f"\n✅ Docling вернул {len(chunks)} чанков")
    
    # Извлекаем тексты из чанков
    chunk_texts = [c.get("text", "") for c in chunks]
    chunk_texts = [t for t in chunk_texts if t.strip()]  # убираем пустые
    
    # Показываем примеры
    print(f"\n📋 Примеры чанков:")
    for i, chunk in enumerate(chunks[:5]):
        text = chunk.get("text", "")[:120].replace("\n", "↵")
        headings = chunk.get("headings", [])
        tokens = chunk.get("num_tokens")
        heading_str = " > ".join(headings) if headings else "(без заголовка)"
        print(f"   [{i}] [{tokens or '?'} tok] {heading_str}")
        print(f"       «{text}...»")
    
    # ── 2. Сохраняем чанки в файл ──
    chunks_file = save_chunks(chunks, pdf_path)
    print(f"\n💾 Чанки сохранены: {chunks_file}")
    
    # ── 3. Эмбеддинг через Qwen3 ──
    print(f"\n🧠 Получаем эмбеддинги ({len(chunk_texts)} чанков)...")
    embed_client = OpenAI(base_url=EMBEDDING_URL, api_key="unused")
    
    all_embeddings = []
    for i in range(0, len(chunk_texts), BATCH_SIZE):
        batch = chunk_texts[i:i + BATCH_SIZE]
        print(f"   Батч {i // BATCH_SIZE + 1}/{(len(chunk_texts) - 1) // BATCH_SIZE + 1}: чанки {i}..{i + len(batch) - 1}")
        embeddings = embed_documents(embed_client, batch)
        all_embeddings.extend(embeddings)
    
    dim = len(all_embeddings[0])
    print(f"   ✅ {len(all_embeddings)} эмбеддингов, размерность: {dim}")
    
    # ── 4. Сохраняем в ChromaDB ──
    print(f"\n💾 Сохраняем в ChromaDB (коллекция: {collection_name})...")
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    
    # Удаляем старую коллекцию с тем же именем
    try:
        chroma_client.delete_collection(collection_name)
        print(f"   🗑  Старая коллекция '{collection_name}' удалена")
    except Exception:
        pass
    
    collection = chroma_client.create_collection(
        name=collection_name,
        metadata={"hnsw:space": "cosine"},
    )
    
    for i in range(0, len(chunk_texts), BATCH_SIZE):
        batch_texts = chunk_texts[i:i + BATCH_SIZE]
        batch_embeds = all_embeddings[i:i + BATCH_SIZE]
        batch_ids = [f"chunk_{j}" for j in range(i, i + len(batch_texts))]
        batch_meta = []
        for j, idx in enumerate(range(i, i + len(batch_texts))):
            meta = {
                "chunk_index": idx,
                "char_count": len(batch_texts[j]),
                "source": os.path.basename(pdf_path),
            }
            # Добавляем заголовки и номера страниц из Docling
            if idx < len(chunks):
                headings = chunks[idx].get("headings")
                if headings:
                    meta["headings"] = " > ".join(headings)
                pages = chunks[idx].get("page_numbers")
                if pages:
                    meta["pages"] = str(pages)
            batch_meta.append(meta)
        
        collection.add(
            ids=batch_ids,
            documents=batch_texts,
            embeddings=batch_embeds,
            metadatas=batch_meta,
        )
    
    print(f"   ✅ {collection.count()} документов в коллекции '{collection_name}'")
    
    print(f"\n{'=' * 60}")
    print(f"  ✅ Ingestion завершён!")
    print(f"  📊 {len(chunk_texts)} чанков → ChromaDB")
    print(f"  📂 Чанки сохранены: {chunks_file}")
    print(f"  💡 Следующий шаг:")
    print(f"     python step2_search.py {collection_name} \"Ваш вопрос\"")
    print(f"     python step3_query.py {collection_name} \"Ваш вопрос\"")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
