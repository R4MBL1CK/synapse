# main.py
import asyncio
import logging
from aiogram import Bot, Dispatcher
from aiogram.fsm.storage.memory import MemoryStorage
# ШАГ 1: ДОБАВЛЯЕМ ЭТОТ ИМПОРТ
from aiogram.client.default import DefaultBotProperties

import config
from handlers import common_handlers, document_handlers, action_handlers

async def main():
    # Настраиваем логирование для отладки
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - [%(levelname)s] - %(name)s - %(message)s",
    )
    
    # Используем MemoryStorage, чтобы не требовался Redis.
    # Данные будут храниться в оперативной памяти до перезапуска бота.
    storage = MemoryStorage()
    
    # ШАГ 2: ИЗМЕНЯЕМ СТРОЧКУ НИЖЕ
    #
    # БЫЛО:
    # bot = Bot(token=config.BOT_TOKEN, parse_mode="HTML")
    #
    # СТАЛО:
    bot = Bot(token=config.BOT_TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    
    dp = Dispatcher(storage=storage)

    # Подключаем наши роутеры (обработчики)
    dp.include_router(common_handlers.router)
    dp.include_router(document_handlers.router)
    dp.include_router(action_handlers.router)

    # Удаляем вебхук и запускаем long-polling
    await bot.delete_webhook(drop_pending_updates=True)
    logging.info("🚀 Синапс выходит на связь...")
    await dp.start_polling(bot)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logging.info("🔌 Синапс отключается.")