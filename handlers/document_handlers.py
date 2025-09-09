# handlers/document_handlers.py
import asyncio
import logging
import os
from aiogram import Router, Bot, F
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, Document

# УДАЛЕН импорт whisper
import fitz  # PyMuPDF для работы с PDF
import re # Регулярные выражения для очистки LaTeX

from config import MAX_FILE_SIZE_MB
from keyboards import get_lecture_actions_keyboard
from services.rag_service import create_rag_index

router = Router()

# --- ТЕРМИНАЛ-АРХИВАРИУС (PDF) ---
async def process_pdf(document: Document, bot: Bot) -> str:
    pdf_bytes = await bot.download(document)
    pdf_document = fitz.open(stream=pdf_bytes, filetype="pdf")
    text = ""
    for page in pdf_document:
        text += page.get_text()
    return text

async def process_latex(document: Document, bot: Bot) -> str:
    tex_file = await bot.download(document)
    text = tex_file.read().decode('utf-8')
    
    text = re.sub(r'\\documentclass\{.*?\}', '', text)
    text = re.sub(r'\\usepackage\{.*?\}', '', text)
    text = re.sub(r'\\(title|author|date|section|subsection|subsubsection|chapter|paragraph)\{.*?\}', '', text)
    text = re.sub(r'\\(begin|end)\{.*?\}', '', text)
    text = re.sub(r'\\[a-zA-Z]+', '', text)
    text = re.sub(r'[{}]', '', text)
    
    return text

# --- ЦЕНТРАЛЬНЫЙ ПРОЦЕССОР (БЕЗ ИЗМЕНЕНИЙ) ---
async def process_and_save_text(text: str, message: Message, state: FSMContext):
    processing_message = await message.answer("🧠 <b>Создаю нейронные связи (RAG-индекс)...</b> Это может занять некоторое время.")
    try:
        if not text or not text.strip():
            await processing_message.edit_text("❌ <b>Ошибка:</b> Не удалось извлечь текст из файла или файл пуст.")
            return

        result = await create_rag_index(text)
        
        if result is None:
            await processing_message.edit_text("❌ <b>Ошибка:</b> Не удалось обработать текст. Возможно, он слишком короткий.")
            return
        
        index_bytes, chunks = result
        await state.update_data(
            index_bytes=index_bytes, chunks=chunks, lecture_text=text, chat_history=[]
        )

        await processing_message.edit_text(
            "✅ <b>Материал загружен в мою оперативную память!</b>\n\nТеперь я готов творить магию. Что начнем?",
            reply_markup=get_lecture_actions_keyboard()
        )
    except Exception as e:
        logging.error(f"Критическая ошибка при финальной обработке текста: {e}", exc_info=True)
        await processing_message.edit_text("❌ <b>Критическая ошибка.</b> Что-то пошло не так при создании RAG-индекса.")


# --- ГЛАВНЫЙ МАРШРУТИЗАТОР (ОБНОВЛЕН) ---
@router.message(F.document)
async def handle_document(message: Message, state: FSMContext, bot: Bot):
    await state.clear()
    doc = message.document

    if doc.file_size > MAX_FILE_SIZE_MB * 1024 * 1024:
        await message.reply(f"🏋️‍♂️ Файл слишком тяжелый! Мой лимит — <b>{MAX_FILE_SIZE_MB} МБ.</b>")
        return

    file_name = doc.file_name.lower()
    text = None
    
    await message.reply(f"✅ <b>Файл '{doc.file_name}' принят!</b> Запускаю соответствующий терминал для обработки...")

    try:
        # Определяем, какой терминал использовать
        if file_name.endswith('.txt'):
            file_bytes = await bot.download(doc)
            text = file_bytes.read().decode('utf-8')

        elif file_name.endswith('.pdf'):
            text = await process_pdf(doc, bot)
            
        elif file_name.endswith('.tex'):
            text = await process_latex(doc, bot)

        # УДАЛЕНА ПРОВЕРКА НА АУДИОФАЙЛЫ
        else:
            # ОБНОВЛЕНО СООБЩЕНИЕ О ПОДДЕРЖИВАЕМЫХ ФОРМАТАХ
            await message.answer("😕 <b>Неизвестный формат файла.</b>\n\nЯ умею работать с:\n- Текстом (`.txt`)\n- PDF (`.pdf`)\n- LaTeX (`.tex`)")
            return
            
        if text:
            await process_and_save_text(text, message, state)

    except Exception as e:
        logging.error(f"Ошибка при обработке файла {file_name}: {e}", exc_info=True)
        await message.answer(f"❌ <b>Ошибка при обработке файла.</b> Убедитесь, что он не поврежден и соответствует своему формату.")