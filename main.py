import subprocess, sys
try:
    import yt_dlp
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])

import asyncio
import json
import logging
import os
import re
import time
from datetime import datetime
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart, Command
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    FSInputFile,
    LabeledPrice,
    PreCheckoutQuery,
)
import yt_dlp

# 1. Токен подтягивается из настроек Bothost (переменная BOT_TOKEN)
BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬТЕ_ВАШ_ТОКЕН_СЮДА")

# 2. Канал для обязательной подписки (бот должен быть там администратором)
CHANNEL_USERNAME = "@savevideo_now_2026"
CHANNEL_URL = "https://t.me/savevideo_now_2026"

# 3. Настройки лимита и тарифа на 24 часа за 5 Stars
FREE_LIMIT = 3
VIP_PRICE_STARS = 5          # Цена в Telegram Stars
VIP_DURATION_SEC = 24 * 3600 # 24 часа в секундах
DB_FILE = "users.json"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

URL_PATTERN = re.compile(
    r'https?://(?:www\.)?(?:tiktok\.com|vm\.tiktok\.com|vt\.tiktok\.com|youtube\.com|youtu\.be|instagram\.com)/\S+'
)

def load_db() -> dict:
    if os.path.exists(DB_FILE):
        try:
            with open(DB_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_db(data: dict):
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

users_db = load_db()

def get_user(user_id: int) -> dict:
    uid = str(user_id)
    if uid not in users_db:
        users_db[uid] = {"downloads": 0, "vip_until": 0}
        save_db(users_db)
    return users_db[uid]

def is_vip_active(user_data: dict) -> bool:
    return user_data.get("vip_until", 0) > time.time()

async def check_subscription(user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        return True

def sub_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        
        [InlineKeyboardButton(text="📢 Подписаться на канал", url=CHANNEL_URL)],
        [InlineKeyboardButton(text="✅ Я подписался", callback_data="check_sub")]
    ])

def limit_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text=f"⭐ Безлимит на 24 часа ({VIP_PRICE_STARS} Stars)", callback_data="buy_vip")],
        [InlineKeyboardButton(text="📢 Наш канал", url=CHANNEL_URL)]
    ])
    f"Подключите безлимит на 24 часа всего за {VIP_PRICE_STARS} Stars:",
            reply_markup=limit_keyboard()
        )
        return

    url = match.group(0)
    status_msg = await message.answer("⏳ Скачиваю видео в максимальном качестве, подождите 5–15 секунд...")
    file_path = f"video_{user_id}_{message.message_id}.mp4"

    try:
        loop = asyncio.get_running_loop()
        await loop.run_in_executor(None, download_video_sync, url, file_path)

        if os.path.exists(file_path):
            video = FSInputFile(file_path)
            await message.answer_video(
                video=video,
                caption="✅ Скачано через @savevideo_grabber_2026_bot\n🔥 Поделись ботом с друзьями!"
            )
            if not vip:
                user["downloads"] = user.get("downloads", 0) + 1
                save_db(users_db)
            await status_msg.delete()
        else:
            await status_msg.edit_text("❌ Не удалось скачать видео. Возможно, ролик приватный или весит больше 50 МБ.")
    except Exception as e:
        logging.error(f"Ошибка загрузки: {e}")
        await status_msg.edit_text("❌ Ошибка при скачивании. Проверьте, что ссылка публичная и видео короче 3 минут.")
    finally:
        if os.path.exists(file_path):
            os.remove(file_path)

async def main():
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())
