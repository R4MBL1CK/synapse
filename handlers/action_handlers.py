# handlers/action_handlers.py
import logging
from aiogram import Router, F, Bot
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery

from keyboards import get_lecture_actions_keyboard
from states import UserMode
from services.gemini_service import get_summary, get_qna_answer
from services.rag_service import find_relevant_chunks
from utils.message_utils import send_long_message

router = Router()

@router.callback_query(F.data == "summarize_lecture")
async def cb_summarize(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки 'Создать конспект'."""
    await callback.message.edit_text("⏳ <b>Синапс генерирует конспект...</b> Это может занять до минуты.")
    user_id = callback.from_user.id
    bot = callback.bot
    
    data = await state.get_data()
    lecture_text = data.get("lecture_text")

    if not lecture_text:
        await callback.message.edit_text("❌ <b>Ошибка:</b> Не нашел лекцию в памяти. Пожалуйста, загрузите файл заново.")
        return

    try:
        summary = await get_summary(lecture_text)
        await callback.message.delete()
        await send_long_message(bot, user_id, summary)
        await bot.send_message(user_id, "Что-нибудь еще?", reply_markup=get_lecture_actions_keyboard())
    except Exception as e:
        logging.error(f"Ошибка при создании конспекта: {e}")
        await callback.message.edit_text("❌ <b>Ошибка генерации.</b> AI-модель не смогла обработать запрос. Попробуйте снова.")

@router.callback_query(F.data == "start_qna_session")
async def cb_start_qna(callback: CallbackQuery, state: FSMContext):
    """Обработчик кнопки 'Задать вопросы'."""
    await state.set_state(UserMode.QnA)
    await callback.message.edit_text(
        "💬 <b>Режим 'Вопросы и Ответы' активирован.</b>\n\n"
        "Спрашивай что угодно по тексту лекции. Я помню наш диалог.\n\n"
        "<i>Для выхода используй команду /stop.</i>"
    )

@router.message(UserMode.QnA)
async def handle_qna(message: Message, state: FSMContext):
    """Обрабатывает сообщения пользователя в режиме Q&A."""
    user_id = message.from_user.id
    bot = message.bot
    question = message.text
    
    await bot.send_chat_action(chat_id=user_id, action="typing")

    data = await state.get_data()
    if not data.get("index_bytes"):
        await message.answer("❌ <b>Ошибка:</b> Память пуста. Пожалуйста, загрузите файл лекции заново.")
        await state.clear()
        return

    context = await find_relevant_chunks(question, data['index_bytes'], data['chunks'])
    
    history_list = data.get("chat_history", [])
    chat_history_str = "\n".join([f"Пользователь: {h['q']}\nСинапс: {h['a']}" for h in history_list])

    try:
        answer = await get_qna_answer(question, context, chat_history_str)
        
        # Обновляем историю диалога в состоянии
        history_list.append({"q": question, "a": answer})
        if len(history_list) > 5:
            history_list.pop(0)
        await state.update_data(chat_history=history_list)

        await send_long_message(bot, user_id, answer)
    except Exception as e:
        logging.error(f"Ошибка при ответе на вопрос: {e}")
        await message.answer("❌ <b>Ошибка генерации ответа.</b> Попробуйте переформулировать вопрос.")