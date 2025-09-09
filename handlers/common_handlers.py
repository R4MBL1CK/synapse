# handlers/common_handlers.py
from aiogram import Router
from aiogram.filters import CommandStart, Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

router = Router()

@router.message(CommandStart())
async def cmd_start(message: Message):
    """Обработчик команды /start."""
    await message.answer(
        "<b>Привет! Я — Синапс, твой личный AI-наставник. 🎓</b>\n\n"
        "Я превращаю горы текста в чистое знание.\n\n"
        "<i>Просто отправь мне текстовый файл (.txt) с лекцией.</i>"
    )

@router.message(Command("stop"))
async def cmd_stop(message: Message, state: FSMContext):
    """Обработчик команды /stop для выхода из режима Q&A."""
    await state.clear()
    await message.answer("✅ <b>Режим 'Вопросы и Ответы' деактивирован.</b>\n\nЖду новую лекцию для анализа! 🚀")