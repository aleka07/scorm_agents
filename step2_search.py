"""
Шаг 2: Только поиск (retrieval) — без LLM.
Показывает полный текст найденных чанков с метаданными.

Запуск:
  python step2_search.py digital_twin_book "Какие решения Siemens?"
  python step2_search.py digital_twin_book "Что такое цифровой двойник?" 10
"""

import sys
import os
from openai import OpenAI
import chromadb

# ═══════════════════════════════════════════════════════════
# НАСТРОЙКИ
# ═══════════════════════════════════════════════════════════
EMBEDDING_URL = "http://10.66.66.7:8001/v1"
EMBEDDING_MODEL = "Qwen3-Embedding-8B"

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHROMA_DIR = os.path.join(PROJECT_ROOT, "chroma_db")

# Instruct-prefix для ЗАПРОСОВ (ВСЕГДА на английском!)
EMBED_TASK = "Given a user question, retrieve relevant document passages that answer it"


def embed_query(client: OpenAI, query: str) -> list[float]:
    """
    Эмбеддинг ЗАПРОСА — С instruct-prefix!
    Разница с документами (step1): документы БЕЗ prefix, запросы С prefix.
    """
    formatted = f"Instruct: {EMBED_TASK}\nQuery:{query}"
    response = client.embeddings.create(model=EMBEDDING_MODEL, input=formatted)
    return response.data[0].embedding


def main():
    if len(sys.argv) < 3:
        print("Использование: python step2_search.py <имя_коллекции> \"вопрос\" [top_k]")
        print("Пример:        python step2_search.py digital_twin_book \"Что такое цифровой двойник?\"")
        
        # Показать доступные коллекции
        try:
            client = chromadb.PersistentClient(path=CHROMA_DIR)
            collections = client.list_collections()
            if collections:
                print(f"\nДоступные коллекции:")
                for c in collections:
                    print(f"  - {c.name} ({c.count()} документов)")
        except Exception:
            pass
        sys.exit(1)
    
    collection_name = sys.argv[1]
    query = sys.argv[2]
    top_k = int(sys.argv[3]) if len(sys.argv) > 3 else 5
    
    print("=" * 60)
    print("  Шаг 2: Retrieval — только поиск, без LLM")
    print("=" * 60)
    print(f"  Коллекция: {collection_name}")
    print(f"  Вопрос:    {query}")
    print(f"  Top-K:     {top_k}")
    print("=" * 60)
    
    # Подключаемся к ChromaDB
    chroma_client = chromadb.PersistentClient(path=CHROMA_DIR)
    collection = chroma_client.get_collection(name=collection_name)
    print(f"\n📂 Коллекция '{collection_name}': {collection.count()} документов")
    
    # Встраиваем запрос
    print("🧠 Встраиваем запрос...")
    embed_client = OpenAI(base_url=EMBEDDING_URL, api_key="unused")
    query_embedding = embed_query(embed_client, query)
    
    # Ищем
    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k,
        include=["documents", "distances", "metadatas"],
    )
    
    # Выводим полный текст каждого чанка
    print(f"\n🔍 Найдено {len(results['ids'][0])} фрагментов:\n")
    
    for i in range(len(results["ids"][0])):
        chunk_id = results["ids"][0][i]
        dist = results["distances"][0][i]
        text = results["documents"][0][i]
        meta = results["metadatas"][0][i]
        
        headings = meta.get("headings", "")
        pages = meta.get("pages", "")
        chars = meta.get("char_count", "?")
        
        print(f"{'='*60}")
        print(f"  #{i+1}  |  {chunk_id}  |  cosine: {dist:.4f}  |  {chars} симв.")
        if headings:
            print(f"  📑 Раздел: {headings}")
        if pages:
            print(f"  📄 Страницы: {pages}")
        print(f"{'='*60}")
        print(text)
        print()


if __name__ == "__main__":
    main()
