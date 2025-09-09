# keyboards.py
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

def get_lecture_actions_keyboard() -> InlineKeyboardMarkup:
    """Возвращает клавиатуру с основными действиями после загрузки лекции."""
    buttons = [
        [InlineKeyboardButton(text="📄 Создать конспект", callback_data="summarize_lecture")],
        [InlineKeyboardButton(text="❓ Задать вопросы", callback_data="start_qna_session")]
    ]
    return InlineKeyboardMarkup(inline_keyboard=buttons)