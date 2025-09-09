# config.py
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
API_KEY = os.getenv("GEMINI_API_KEY")

if not BOT_TOKEN or not API_KEY:
    raise ValueError("Ключи TELEGRAM_BOT_TOKEN и GEMINI_API_KEY должны быть установлены в .env!")

MAX_FILE_SIZE_MB = 20