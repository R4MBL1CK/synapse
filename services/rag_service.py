# services/rag_service.py
import asyncio
import faiss
import numpy as np
import google.generativeai as genai
from typing import List, Tuple, Optional
import logging
import os
import tempfile # Импортируем библиотеки для работы с временными файлами

def _split_text_into_chunks(text: str, chunk_size=1000, chunk_overlap=150) -> List[str]:
    if not text: return []
    chunks = []
    start = 0
    while start < len(text):
        end = start + chunk_size
        chunks.append(text[start:end])
        start += chunk_size - chunk_overlap
    return chunks

async def create_rag_index(text: str) -> Optional[Tuple[bytes, List[str]]]:
    logging.info("--- Начинаю процесс создания RAG-индекса ---")
    
    chunks = _split_text_into_chunks(text)
    if not chunks: 
        logging.warning("Разбивка на чанки не дала результатов.")
        return None

    try:
        logging.info(f"Текст разбит на {len(chunks)} чанков. Отправляю запрос на создание эмбеддингов...")
        embeddings_list = await asyncio.to_thread(
            lambda: genai.embed_content(
                model="models/text-embedding-004",
                content=chunks,
                task_type="RETRIEVAL_DOCUMENT"
            )['embedding']
        )
        embeddings = np.array(embeddings_list, dtype='float32')
        logging.info("Эмбеддинги успешно получены!")
        
        index = faiss.IndexFlatL2(embeddings.shape[1])
        index.add(embeddings)
        logging.info("FAISS-индекс создан.")

        # --- УНИВЕРСАЛЬНЫЙ МЕТОД ЗАПИСИ ---
        # Создаем временный файл, чтобы сохранить в него индекс
        temp_file_path = os.path.join(tempfile.gettempdir(), "temp_faiss.index")
        try:
            faiss.write_index(index, temp_file_path)
            logging.info("Индекс временно сохранен на диск.")
            
            # Считываем байты из этого файла
            with open(temp_file_path, "rb") as f:
                index_bytes = f.read()
            logging.info("Байты индекса успешно считаны из файла.")
            
        finally:
            # Гарантированно удаляем временный файл
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
        
        return index_bytes, chunks
        # --- КОНЕЦ УНИВЕРСАЛЬНОГО МЕТОДА ---

    except Exception as e:
        logging.error(f"!!! КРИТИЧЕСКАЯ ОШИБКА ВНУТРИ create_rag_index: {e}", exc_info=True)
        return None

async def find_relevant_chunks(question: str, index_bytes: bytes, chunks: List[str], k=5) -> str:
    """Находит релевантные чанки в индексе по вопросу."""
    
    # --- УНИВЕРСАЛЬНЫЙ МЕТОД ЧТЕНИЯ ---
    temp_file_path = os.path.join(tempfile.gettempdir(), "temp_faiss_query.index")
    try:
        # Записываем байты во временный файл
        with open(temp_file_path, "wb") as f:
            f.write(index_bytes)
            
        # Считываем индекс из этого файла
        index = faiss.read_index(temp_file_path)
        
    finally:
        # Гарантированно удаляем временный файл
        if os.path.exists(temp_file_path):
            os.remove(temp_file_path)
    # --- КОНЕЦ УНИВЕРСАЛЬНОГО МЕТОДА ---

    def embed_and_search():
        question_embedding = np.array(genai.embed_content(
            model="models/text-embedding-004",
            content=question,
            task_type="RETRIEVAL_QUERY"
        )['embedding'], dtype='float32').reshape(1, -1)

        _, indices = index.search(question_embedding, k)
        return "\n---\n".join([chunks[i] for i in indices[0] if i < len(chunks)])

    context = await asyncio.to_thread(embed_and_search)
    return context