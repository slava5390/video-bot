import subprocess, sys
try:
    import yt_dlp
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "yt-dlp"])
import asyncio
import logging
import os
import re
from aiogram import Bot, Dispatcher, F, types
from aiogram.filters import CommandStart
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton, FSInputFile
import yt_dlp

# 1. Токен подтянется автоматически из настроек сервера Bothost (переменная BOT_TOKEN)
BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬТЕ_ВАШ_ТОКЕН_СЮДА")

# 2. Канал для обязательной подписки (бот должен быть там администратором)
CHANNEL_USERNAME = "@savevideo_now_2026"
CHANNEL_URL = "https://t.me"

logging.basicConfig(level=logging.INFO)
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

# Временное хранилище лимитов (бесплатно 3 скачивания на пользователя)
user_downloads = {}
FREE_LIMIT = 3

URL_PATTERN = re.compile(r'https?://(?:www\.)?(?:tiktok\.com|vm\.tiktok\.com|vt\.tiktok\.com|youtube\.com|youtu\.be|instagram\.com)/\S+')

async def check_subscription(user_id: int) -> bool:
    try:
        member = await bot.get_chat_member(chat_id=CHANNEL_USERNAME, user_id=user_id)
        return member.status in ("member", "administrator", "creator")
    except Exception:
        # Если канал ещё не создан или бот не добавлен в админы — пропускаем, чтобы бот не сломался
        return True

def sub_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Подписаться на канал", url=CHANNEL_URL)],
        [InlineKeyboardButton(text="✅ Я подписался", callback_data="check_sub")]
    ])

def limit_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="💎 Купить безлимит (99 ₽)", callback_data="buy_vip")],
        [InlineKeyboardButton(text="📺 Спонсорский канал (+3 загрузки)", url=CHANNEL_URL)]
    ])

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    await message.answer(
        "👋 Привет! Я помогу скачать видео без водяных знаков.\n\n"
        "Просто отправь мне ссылку на **TikTok**, **YouTube Shorts** или **Instagram Reels**.\n"
        f"🎁 Бесплатный лимит: **{FREE_LIMIT} видео**.",
        parse_mode="Markdown"
    )
@dp.callback_query(F.data == "check_sub")
async def callback_check_sub(callback: types.CallbackQuery):
    if await check_subscription(callback.from_user.id):
        await callback.message.edit_text("✅ Подписка подтверждена! Теперь отправьте ссылку на видео.")
    else:
        await callback.answer("❌ Вы ещё не подписались на канал!", show_alert=True)

@dp.callback_query(F.data == "buy_vip")
async def callback_buy_vip(callback: types.CallbackQuery):
    await callback.message.answer(
        "💳 Для подключения безлимита напишите администратору или оплатите по реквизитам.\n"
        "*(Здесь подключается ЮKassa / CryptoBot / Telegram Stars)*",
        parse_mode="Markdown"
    )
    await callback.answer()

def download_video_sync(url: str, filename: str) -> str:
    ydl_opts = {
        'format': 'best[ext=mp4][filesize<48M]/best[ext=mp4]/best',
        'outtmpl': filename,
        'quiet': True,
        'no_warnings': True,
        'max_filesize': 50 * 1024 * 1024,  # Ограничение Telegram Bot API — 50 МБ
    }
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        ydl.download([url])
    return filename

@dp.message(F.text)
async def handle_link(message: types.Message):
    match = URL_PATTERN.search(message.text)
    if not match:
        await message.answer("⚠️ Отправьте корректную ссылку на TikTok, YouTube Shorts или Instagram Reels.")
        return

    user_id = message.from_user.id

    # Проверка обязательной подписки
    if not await check_subscription(user_id):
        await message.answer(
            "🔒 Чтобы скачать видео, подпишитесь на наш канал и нажмите кнопку проверки:",
            reply_markup=sub_keyboard()
        )
        return

    # Проверка бесплатного лимита
    count = user_downloads.get(user_id, 0)
    if count >= FREE_LIMIT:
        await message.answer(
            "⛔ Ваши 3 бесплатные загрузки закончились.\n"
            "Оформите безлимит или перейдите к спонсору:",
            reply_markup=limit_keyboard()
        )
        return

    url = match.group(0)
    status_msg = await message.answer("⏳ Скачиваю видео, подождите 5–15 секунд...")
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
            user_downloads[user_id] = count + 1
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
