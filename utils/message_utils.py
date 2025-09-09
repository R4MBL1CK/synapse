# utils/message_utils.py
from aiogram import Bot

async def send_long_message(bot: Bot, chat_id: int, text: str):
    """
    Отправляет длинное сообщение, разбивая его на части,
    чтобы обойти лимит Telegram в 4096 символов.
    """
    max_length = 4096
    for i in range(0, len(text), max_length):
        chunk = text[i:i + max_length]
        try:
            # Сначала пытаемся отправить с HTML-разметкой
            await bot.send_message(chat_id, chunk)
        except Exception:
            # Если не получилось, отправляем как обычный текст
            await bot.send_message(chat_id, chunk, parse_mode=None)