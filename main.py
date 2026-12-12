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

BOT_TOKEN = os.getenv("BOT_TOKEN", "ВСТАВЬТЕ_ВАШ_ТОКЕН_СЮДА")
CHANNEL_USERNAME = "@savevideo_now_2026"
CHANNEL_URL = "https://t.me/savevideo_now_2026"

FREE_LIMIT = 3
VIP_PRICE_STARS = 5
VIP_DURATION_SEC = 24 * 3600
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

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    get_user(message.from_user.id)
    await message.answer(
        "👋 Привет! Я помогу скачать видео без водяных знаков.\n\n"
        "Просто отправь мне ссылку на **TikTok**, **YouTube Shorts** или **Instagram Reels**.\n"
        f"🎁 Бесплатно доступно: **{FREE_LIMIT} видео**.\n"
        f"⭐ Безлимит на 24 часа — всего **{VIP_PRICE_STARS} Stars** (/status — проверить доступ).",
        parse_mode="Markdown"
    )

@dp.message(Command("status"))
async def cmd_status(message: types.Message):
    user = get_user(message.from_user.id)
    if is_vip_active(user):
        end_time = datetime.fromtimestamp(user["vip_until"]).strftime("%d.%m.%Y в %H:%M")
        await message.answer(f"⭐ У вас активен **VIP-безлимит** до **{end_time}**.", parse_mode="Markdown")
    else:
        left = max(0, FREE_LIMIT - user.get("downloads", 0))
        await message.answer(
            f"📊 Осталось бесплатных скачиваний: **{left} из {FREE_LIMIT}**.\n"
            f"Хотите безлимит на 24 часа за {VIP_PRICE_STARS} Stars?",
            reply_markup=limit_keyboard(),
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
    await callback.message.answer_invoice(
        title="Безлимитное скачивание на 24 часа",
        description="Снимает все ограничения на скачивание видео без водяных знаков ровно на 24 часа.",
        payload="vip_24h",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="VIP на 24 часа", amount=VIP_PRICE_STARS)],
    )
    await callback.answer()
    

@dp.message(CommandStart())
async def cmd_start(message: types.Message):
    get_user(message.from_user.id)
    await message.answer(
        "👋 Привет! Я помогу скачать видео без водяных знаков.\n\n"
        "Просто отправь мне ссылку на **TikTok**, **YouTube Shorts** или **Instagram Reels**.\n"
        f"🎁 Бесплатно доступно: **{FREE_LIMIT} видео**.\n"
        f"⭐ Безлимит на 24 часа — всего **{VIP_PRICE_STARS} Stars** (/status — проверить доступ).",
        parse_mode="Markdown"
    )

@dp.message(Command("status"))
async def cmd_status(message: types.Message):
    user = get_user(message.from_user.id)
    if is_vip_active(user):
        end_time = datetime.fromtimestamp(user["vip_until"]).strftime("%d.%m.%Y в %H:%M")
        await message.answer(f"⭐ У вас активен **VIP-безлимит** до **{end_time}**.", parse_mode="Markdown")
    else:
        left = max(0, FREE_LIMIT - user.get("downloads", 0))
        await message.answer(
            f"📊 Осталось бесплатных скачиваний: **{left} из {FREE_LIMIT}**.\n"
            f"Хотите безлимит на 24 часа за {VIP_PRICE_STARS} Stars?",
            reply_markup=limit_keyboard(),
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
    await callback.message.answer_invoice(
        title="Безлимитное скачивание на 24 часа",
        description="Снимает все ограничения на скачивание видео без водяных знаков ровно на 24 часа.",
        payload="vip_24h",
        provider_token="",
        currency="XTR",
        prices=[LabeledPrice(label="VIP на 24 часа", amount=VIP_PRICE_STARS)],
    )
    await callback.answer()
@dp.pre_checkout_query()
async def process_pre_checkout(pre_checkout_query: PreCheckoutQuery):
    await pre_checkout_query.answer(ok=True)

@dp.message(F.successful_payment)
async def process_successful_payment(message: types.Message):
    user = get_user(message.from_user.id)
    base_time = max(time.time(), user.get("vip_until", 0))
    user["vip_until"] = base_time + VIP_DURATION_SEC
    save_db(users_db)

    end_time = datetime.fromtimestamp(user["vip_until"]).strftime("%d.%m.%Y в %H:%M")
    await message.answer(
        f"🎉 Спасибо за оплату! **Безлимит на 24 часа активирован** (действует до {end_time}).\n"
        "Отправляйте любые ссылки на видео!",
        parse_mode="Markdown"
    )

def download_video_sync(url: str, filename: str) -> str:
    ydl_opts = {
        'format': 'best[ext=mp4][filesize<48M]/best[ext=mp4]/best',
        'outtmpl': filename,
        'quiet': True,
        'no_warnings': True,
        'max_filesize': 50 * 1024 * 1024,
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

    if not await check_subscription(user_id):
        await message.answer(
            "🔒 Чтобы скачать видео, подпишитесь на наш канал и нажмите кнопку проверки:",
            reply_markup=sub_keyboard()
        )
        return

    user = get_user(user_id)
    vip = is_vip_active(user)

    if not vip and user.get("downloads", 0) >= FREE_LIMIT:
        await message.answer(
            f"⛔ Ваши {FREE_LIMIT} бесплатные загрузки закончились.\n"
            f"Подключите безлимит на 24 часа всего за {VIP_PRICE_STARS} Stars:",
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
